"""General-club planning and alerts using observed data, without phone side effects."""
from datetime import date
from career import number


def day(value):
    return date.fromisoformat(value)


def choose_lineup(players, slots, as_of, minimum_condition=85, planned_load=None):
    """Maximum-score assignment over slots; a player can fill at most one slot.

    Role scores and positions are supplied from observed profiles; unknown fitness
    or eligibility and known high medical risk exclude players. No recovery model.
    """
    today = day(as_of)
    number(minimum_condition, 'minimum_condition', 100)
    if not 1 <= len(slots) <= 15 or len({s['id'] for s in slots}) != len(slots):
        raise ValueError('Provide 1–15 uniquely named formation slots')
    if len({p['id'] for p in players}) != len(players):
        raise ValueError('Player IDs must be unique')
    for slot in slots:
        if not isinstance(slot.get('positions'), list) or not slot['positions'] or not slot.get('role'):
            raise ValueError('Each slot needs observed acceptable positions and a role')
    if any(not isinstance(p.get('positions', []), list) for p in players):
        raise ValueError('Player positions must be a list of observed position labels')
    planned_load = planned_load or {}
    candidates, excluded = [], []
    for player in players:
        reasons = []
        if not player.get('observed_date') or day(player['observed_date']) != today:
            reasons.append('Refresh today’s condition/availability')
        if player.get('available') is not True or player.get('eligible') is not True:
            reasons.append('Availability/eligibility is false or unknown')
        if player.get('injured') or player.get('suspended') or player.get('physio_risk') in {'high', 'unfit'}:
            reasons.append('Injured, suspended or high medical risk')
        condition = player.get('condition')
        if condition is None or number(condition, 'condition', 100) < minimum_condition:
            reasons.append('Fitness below threshold or unknown')
        if reasons:
            excluded.append({'id': player['id'], 'reasons': reasons})
            continue
        scores = {}
        for index, slot in enumerate(slots):
            if set(player.get('positions', [])) & set(slot['positions']):
                raw = player.get('role_scores', {}).get(slot['role'])
                if raw is not None:
                    score = number(raw, 'role_score', 20)
                    load = number(player.get('minutes_last_7_days', 0), 'minutes_last_7_days')
                    projected = number(planned_load.get(player['id'], 0), 'planned_minutes')
                    scores[index] = score - (100 - condition) / 20 - (load + projected) / 180
        if scores:
            candidates.append((player, scores))
    # A bit represents a filled formation slot. DP considers each player only once.
    best = {0: (0.0, [])}
    for player, scores in candidates:
        updated = dict(best)
        for mask, (total, choices) in best.items():
            for index, score in scores.items():
                if mask & (1 << index):
                    continue
                new_mask = mask | (1 << index)
                if new_mask not in updated or total + score > updated[new_mask][0]:
                    updated[new_mask] = (total + score, choices + [{'slot': slots[index]['id'],
                                         'player_id': player['id'], 'score': round(score, 3)}])
        best = updated
    target = (1 << len(slots)) - 1
    mask = target if target in best else max(best, key=lambda m: (m.bit_count(), best[m][0]))
    return {'complete': mask == target, 'lineup': best[mask][1], 'excluded': excluded,
            'unfilled': [s['id'] for i, s in enumerate(slots) if not mask & (1 << i)],
            'warning': 'Planning recommendation only. Recheck roles, medical advice, bench and competition rules in game.'}


def rotation_schedule(players, slots, fixtures, as_of, minimum_condition=85):
    day(as_of)
    planned, output = {}, []
    for fixture in sorted(fixtures, key=lambda f: day(f['date'])):
        if day(fixture['date']) < day(as_of):
            raise ValueError('Cannot plan fixtures before the observed date')
        lineup = choose_lineup(players, slots, as_of, minimum_condition, planned)
        minutes = number(fixture.get('planned_starter_minutes', 60), 'planned_starter_minutes', 120)
        for entry in lineup['lineup']:
            planned[entry['player_id']] = planned.get(entry['player_id'], 0) + minutes
        output.append({'fixture': fixture, 'selection': lineup, 'provisional': True})
    return {'fixtures': output, 'planned_minutes': planned,
            'warning': 'No future fitness/injury/recovery prediction. Replan from a fresh snapshot before every kickoff; prioritize important fixtures explicitly.'}


def club_alerts(entities, as_of, contract_horizon=180):
    today = day(as_of)
    alerts = []
    for row in entities:
        body, key, kind = row['body'], row['key'], row['kind']
        age = (today - day(row['game_date'])).days
        if kind in {'player', 'finance'} and age != 0:
            alerts.append({'priority': 2, 'key': key, 'type': 'stale', 'reason': 'Refresh before selection or financial commitment'})
        if kind == 'player':
            expiry = body.get('contract_expiry')
            if expiry:
                remaining = (day(expiry) - today).days
                if remaining <= contract_horizon:
                    alerts.append({'priority': 1, 'key': key, 'type': 'contract', 'days_remaining': remaining})
            if body.get('morale') in {'poor', 'very poor', 'unhappy'} or body.get('wants_to_leave'):
                alerts.append({'priority': 1, 'key': key, 'type': 'morale', 'reason': 'Inspect dynamics and player conversation'})
        if kind in {'deadline', 'promise'} and body.get('status') not in {'completed', 'cancelled'}:
            if not body.get('due_date'):
                alerts.append({'priority': 1, 'key': key, 'type': 'unknown_deadline', 'reason': 'Read the actual deadline'})
            else:
                remaining = (day(body['due_date']) - today).days
                if remaining <= 14:
                    alerts.append({'priority': 0 if remaining <= 3 else 1,
                                   'key': key, 'type': kind, 'days_remaining': remaining,
                                   'reason': body.get('description', 'Review deadline in game')})
        if kind == 'deal' and body.get('state') in {'permit_pending', 'registration_pending'}:
            alerts.append({'priority': 1, 'key': key, 'type': 'eligibility', 'reason': 'Do not select until eligibility is verified'})
    return sorted(alerts, key=lambda a: (a['priority'], a.get('days_remaining', 99999), a['key']))


def set_piece_review(matches):
    output = {phase: {'goals_for': 0, 'goals_against': 0, 'xg_for': [], 'xg_against': [], 'events': 0}
              for phase in ('corner', 'free_kick', 'penalty')}
    for match in matches:
        if match.get('status') != 'completed':
            continue
        for event in match.get('set_piece_events', []):
            phase, side = event.get('phase'), event.get('side')
            if phase not in output or side not in {'for', 'against'}:
                continue
            output[phase]['events'] += 1
            if event.get('goal') is True:
                output[phase]['goals_' + side] += 1
            if event.get('xg') is not None:
                output[phase]['xg_' + side].append(number(event['xg'], 'event xG', 1))
    return {'phases': output, 'warning': 'Only explicitly classified events count. No events recorded does not prove zero set-piece threat; inspect takers, aerial matchups, marking and second balls.'}


def scout_pipeline(candidates, as_of):
    today = day(as_of)
    allowed = {'discovered', 'scouted', 'shortlisted', 'contacted', 'negotiating', 'signed', 'rejected'}
    tasks = []
    for player in candidates:
        state = player.get('stage', 'discovered')
        if state not in allowed:
            raise ValueError('Unknown scouting stage')
        if state in {'signed', 'rejected'}:
            continue
        gaps = [name for name in ('role_fit', 'asking_price', 'wage_expectation', 'interest', 'evidence')
                if player.get(name) is None or player.get(name) == '']
        stale = not player.get('observed_date') or (today - day(player['observed_date'])).days not in range(0, 8)
        no_interest = player.get('interest') is False or player.get('interest') == 'not interested'
        tasks.append({'name': player['name'], 'stage': state, 'missing': gaps, 'refresh': stale,
                      'no_interest': no_interest, 'ready_for_cost_review': not gaps and not stale and not no_interest,
                      'priority': player.get('need_priority'), 'next': 'Refresh missing evidence' if gaps or stale else 'Evaluate total costs, alternatives and ceiling'})
    return {'tasks': tasks, 'note': 'No bids are submitted; current save evidence outranks real-world databases.'}


def recovery_plan(state, pending, observed):
    identity_matches = (state.get('save_id') and state.get('save_id') == observed.get('save_id')
                        and state.get('club') == observed.get('club'))
    if not identity_matches:
        return {'input_allowed': False, 'reason': 'Save identity mismatch or unknown; identify selected career first.'}
    if state.get('status') != 'active':
        return {'input_allowed': False, 'reason': 'Career remains paused/blocked; explicit resume required.'}
    if pending:
        return {'input_allowed': False, 'reason': 'Inspect and resolve pending/unknown action; do not replay.', 'pending': pending}
    return {'input_allowed': True, 'next': 'Recheck foreground, orientation, date and screen; capture fresh frame before a guarded input.',
            'warning': 'Identity match alone never authorizes an input or bypasses the frame guard.'}


def verify_substitution(expected, readback):
    required = ('incoming', 'outgoing', 'save_id', 'game_date')
    if not all(expected.get(k) for k in required) or expected['incoming'] == expected['outgoing']:
        raise ValueError('Distinct players and save/date identity are required')
    day(expected['game_date'])
    mismatches = [k for k in required if expected[k] != readback.get(k)]
    valid_source = readback.get('source') in {'match_event', 'active_lineup', 'player_minutes'}
    accepted = not mismatches and valid_source and readback.get('applied') is True and bool(readback.get('evidence'))
    return {'verified': accepted, 'mismatches': mismatches,
            'instruction': 'Read the actual names/event/lineup from game evidence; pending selection is not a completed substitution.'}
