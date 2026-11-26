"""Dated career evidence, match reviews, finances and Markdown reports.

This module does not invent observations or operate the phone. The manager supplies
screen evidence; recommendations remain separate from verified game outcomes.
"""
import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path


KINDS = {'player', 'tactic', 'finance', 'deal', 'fixture', 'match', 'plan',
         'deadline', 'promise', 'scout', 'workflow', 'source'}


def now():
    return datetime.now(timezone.utc).isoformat()


def iso_day(value):
    return date.fromisoformat(value)


def number(value, name, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f'{name} must be a finite nonnegative number')
    if maximum is not None and value > maximum:
        raise ValueError(f'{name} exceeds {maximum}')
    return value


class Career:
    def __init__(self, path, career='default'):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.career = career
        with self.db() as db:
            db.executescript('''
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS career_state (
                  career TEXT PRIMARY KEY, status TEXT NOT NULL, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS entities (
                  career TEXT NOT NULL, kind TEXT NOT NULL, key TEXT NOT NULL,
                  game_date TEXT NOT NULL, observed_at TEXT NOT NULL,
                  evidence TEXT NOT NULL, body TEXT NOT NULL,
                  PRIMARY KEY(career,kind,key));
                CREATE TABLE IF NOT EXISTS journal (
                  id INTEGER PRIMARY KEY, career TEXT NOT NULL, time TEXT NOT NULL,
                  game_date TEXT NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS actions (
                  id INTEGER PRIMARY KEY, career TEXT NOT NULL, time TEXT NOT NULL,
                  state TEXT NOT NULL, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS reviews (
                  career TEXT NOT NULL, match_id TEXT NOT NULL, trigger TEXT NOT NULL,
                  body TEXT NOT NULL, PRIMARY KEY(career,match_id,trigger));
                CREATE TABLE IF NOT EXISTS capabilities (
                  career TEXT NOT NULL, name TEXT NOT NULL, evidence TEXT NOT NULL,
                  verified_at TEXT NOT NULL, PRIMARY KEY(career,name));
            ''')
            db.execute('INSERT OR IGNORE INTO career_state VALUES (?,?,?)',
                       (career, 'paused', '{}'))

    @contextmanager
    def db(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def state(self):
        with self.db() as db:
            row = db.execute('SELECT * FROM career_state WHERE career=?', (self.career,)).fetchone()
        return {'status': row['status'], **json.loads(row['body'])}

    def set_state(self, status, **body):
        if status not in {'active', 'paused', 'blocked'}:
            raise ValueError('Invalid career status')
        current = self.state()
        current.pop('status')
        current.update(body)
        with self.db() as db:
            db.execute('UPDATE career_state SET status=?,body=? WHERE career=?',
                       (status, json.dumps(current), self.career))

    def initialize(self, club, save_id, game_date, edition):
        iso_day(game_date)
        if not all(isinstance(v, str) and v.strip() for v in (club, save_id, edition)):
            raise ValueError('Observe the club, save identity and edition first')
        state = self.state()
        if state.get('save_id') and (state['save_id'] != save_id or state.get('club') != club):
            raise ValueError('Career ID already belongs to another club/save; choose a new isolated ID')
        self.set_state('paused', club=club, save_id=save_id, game_date=game_date, edition=edition)

    def checkpoint(self, observed):
        state = self.state()
        if not state.get('save_id') or observed.get('save_id') != state['save_id'] or observed.get('club') != state.get('club'):
            raise ValueError('Checkpoint must match the initialized club/save')
        if not observed.get('evidence') or not observed.get('screen'):
            raise ValueError('Checkpoint needs current screen and observation evidence')
        iso_day(observed['game_date'])
        allowed = {'game_date', 'screen', 'evidence', 'next_action', 'objectives', 'club', 'save_id'}
        self.set_state(state['status'], **{k: v for k, v in observed.items() if k in allowed})
        return self.state()

    def record(self, kind, key, game_date, evidence, body):
        if kind not in KINDS or not key or not isinstance(body, dict) or not evidence.strip():
            raise ValueError('Provide a supported kind, key, evidence and object body')
        iso_day(game_date)
        json.dumps(body, allow_nan=False)
        with self.db() as db:
            old = db.execute('SELECT game_date FROM entities WHERE career=? AND kind=? AND key=?',
                             (self.career, kind, key)).fetchone()
            if old and old['game_date'] > game_date:
                raise ValueError('An older observation cannot replace current evidence')
            db.execute('INSERT OR REPLACE INTO entities VALUES (?,?,?,?,?,?,?)',
                       (self.career, kind, key, game_date, now(), evidence, json.dumps(body)))
            db.execute('INSERT INTO journal(career,time,game_date,category,body) VALUES(?,?,?,?,?)',
                       (self.career, now(), game_date, kind,
                        json.dumps({'key': key, 'evidence': evidence, 'data': body})))

    def entities(self, kind=None, as_of=None, stale_days=7):
        if as_of:
            iso_day(as_of)
        with self.db() as db:
            query = 'SELECT * FROM entities WHERE career=?'
            params = [self.career]
            if kind:
                query += ' AND kind=?'
                params.append(kind)
            rows = db.execute(query + ' ORDER BY kind,key', params).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item['body'] = json.loads(item['body'])
            age = (iso_day(as_of) - iso_day(item['game_date'])).days if as_of else None
            item['age_days'] = age
            item['stale'] = age is None or age < 0 or age > stale_days
            results.append(item)
        return results

    def decision(self, game_date, decision, reason, expected, risk, evidence, outcome='planned'):
        iso_day(game_date)
        if not all((decision, reason, expected, evidence)):
            raise ValueError('Decision needs reason, expected result and evidence')
        body = dict(decision=decision, reason=reason, expected=expected,
                    risk=risk, evidence=evidence, outcome=outcome)
        with self.db() as db:
            db.execute('INSERT INTO journal(career,time,game_date,category,body) VALUES(?,?,?,?,?)',
                       (self.career, now(), game_date, 'decision', json.dumps(body)))

    def action(self, body):
        """Persist before dispatch; a later agent must inspect pending outcomes."""
        with self.db() as db:
            if db.execute("SELECT 1 FROM actions WHERE career=? AND state IN ('dispatching','unverified','unknown')",
                          (self.career,)).fetchone():
                raise ValueError('Resolve the pending action before another input')
            row = db.execute('INSERT INTO actions(career,time,state,body) VALUES(?,?,?,?)',
                             (self.career, now(), 'dispatching', json.dumps(body)))
            return row.lastrowid

    def finish_action(self, action_id, state, **body):
        if state not in {'unverified', 'unknown', 'verified', 'failed'}:
            raise ValueError('Invalid action result')
        with self.db() as db:
            row = db.execute('SELECT * FROM actions WHERE career=? AND id=?',
                             (self.career, action_id)).fetchone()
            if not row:
                raise ValueError('Unknown action')
            if row['state'] in {'verified', 'failed'}:
                raise ValueError('Action already resolved')
            data = json.loads(row['body'])
            data.update(body)
            if state in {'verified', 'failed'} and not all(data.get(k) for k in ('observation', 'evidence')):
                raise ValueError('Outcome verification needs observed result and evidence')
            db.execute('UPDATE actions SET state=?,body=? WHERE id=?',
                       (state, json.dumps(data), action_id))

    def pending(self):
        with self.db() as db:
            return [dict(r) | {'body': json.loads(r['body'])} for r in db.execute(
                "SELECT * FROM actions WHERE career=? AND state IN ('dispatching','unknown','unverified')",
                (self.career,))]

    def due_reviews(self, match_id, snapshot):
        """Emit and persist once per threshold/event; works when minutes skip ahead."""
        minute = number(snapshot['minute'], 'minute', 150)
        if snapshot.get('phase') not in {'prematch', 'playing', 'halftime', 'fulltime'}:
            raise ValueError('Use prematch, playing, halftime or fulltime phase')
        triggers = []
        if snapshot.get('phase') == 'halftime':
            triggers.append(('halftime', 'Review chances, condition, cards, ineffective roles; confirm substitutions.'))
        elif snapshot.get('phase') == 'fulltime':
            triggers.append(('fulltime', 'Read final events, minutes, stats and write the match report.'))
        elif snapshot.get('phase') == 'playing':
            for threshold in (60, 70, 80):
                if minute >= threshold:
                    triggers.append((f'minute-{threshold}', 'Review fatigue, score, chance quality and game plan.'))
        for event in snapshot.get('events', []):
            if event.get('type') in {'injury', 'red_card', 'goal', 'opponent_change'}:
                if not event.get('id'):
                    raise ValueError('Event IDs are required to deduplicate reviews')
                triggers.append(('event-' + str(event['id']), 'Immediate review: ' + event['type']))
        output = []
        with self.db() as db:
            for trigger, reason in triggers:
                body = {'trigger': trigger, 'reason': reason, 'snapshot': snapshot, 'status': 'pending'}
                cursor = db.execute('INSERT OR IGNORE INTO reviews VALUES(?,?,?,?)',
                                    (self.career, match_id, trigger, json.dumps(body)))
                if cursor.rowcount:
                    output.append(body)
            # If observation skipped several thresholds, only one review is needed now.
        return output

    def capability(self, name, evidence):
        allowed = {'navigation', 'pause', 'resume', 'substitution', 'tactic_change',
                   'match', 'several_fixtures', 'transfer_window', 'season'}
        if name not in allowed or not evidence.strip():
            raise ValueError('Capability needs a supported name and real-device evidence')
        with self.db() as db:
            db.execute('INSERT OR REPLACE INTO capabilities VALUES(?,?,?,?)',
                       (self.career, name, evidence, now()))

    def reviews(self, match_id):
        with self.db() as db:
            return [json.loads(r['body']) for r in db.execute(
                'SELECT body FROM reviews WHERE career=? AND match_id=?', (self.career, match_id))
                if json.loads(r['body']).get('status') == 'pending']

    def complete_review(self, match_id, trigger, note):
        if not note.strip():
            raise ValueError('Review completion needs the actual decision or reason to retain the plan')
        with self.db() as db:
            row = db.execute('SELECT body FROM reviews WHERE career=? AND match_id=? AND trigger=?',
                             (self.career, match_id, trigger)).fetchone()
            if not row:
                raise ValueError('Unknown review')
            body = json.loads(row['body'])
            body.update(status='completed', note=note)
            db.execute('UPDATE reviews SET body=? WHERE career=? AND match_id=? AND trigger=?',
                       (json.dumps(body), self.career, match_id, trigger))

    def readiness(self):
        stages = [({'navigation', 'pause', 'resume', 'substitution', 'tactic_change', 'match'}, 'several_fixtures'),
                  ({'several_fixtures'}, 'transfer_window'), ({'transfer_window'}, 'season')]
        with self.db() as db:
            verified = {r['name'] for r in db.execute('SELECT name FROM capabilities WHERE career=?', (self.career,))}
        for needed, next_stage in stages:
            missing = needed - verified
            if missing:
                return {'next_stage': next_stage, 'missing': sorted(missing), 'verified': sorted(verified)}
        return {'next_stage': 'season', 'missing': [], 'verified': sorted(verified),
                'season_demonstrated': 'season' in verified}

    def export(self, directory):
        """Generate reports from verified input data; no model call per tap."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        current = self.state()
        rows = self.entities(as_of=current.get('game_date'))
        state_text = '# AI BALL career state\n\n' + json_block(current)
        state_text += '\n\n## Pending action receipts\n\n' + json_block(self.pending())
        state_text += '\n\n## Demonstrated capabilities\n\n' + json_block(self.readiness())
        write_atomic(directory / 'CAREER_STATE.md', state_text)
        with self.db() as db:
            decisions = [json.loads(r['body']) | {'game_date': r['game_date']} for r in db.execute(
                "SELECT * FROM journal WHERE career=? AND category='decision' ORDER BY id", (self.career,))]
            actions = [dict(r) | {'body': json.loads(r['body'])} for r in db.execute(
                'SELECT * FROM actions WHERE career=? ORDER BY id', (self.career,))]
        write_atomic(directory / 'DECISION_LOG.md', '# AI BALL decision log\n\n' +
                     '\n\n'.join(json_block(r) for r in decisions))
        write_atomic(directory / 'ACTION_LOG.md', '# AI BALL observed action receipts\n\n' +
                     '\n\n'.join(json_block(r) for r in actions))
        files = {'player': 'SQUAD_DATA', 'tactic': 'PRO_AI_BALL_TACTICS', 'plan': 'MATCH_PLANS',
                 'deal': 'TRANSFERS', 'finance': 'FINANCES', 'fixture': 'FIXTURES'}
        for kind, name in files.items():
            content = f'# AI BALL {name.replace("_", " ")}\n\n'
            for row in rows:
                if row['kind'] == kind:
                    content += f'## {row["key"]}\n\nObserved {row["game_date"]}; stale: {row["stale"]}. '
                    content += f'Evidence: {row["evidence"]}\n\n{json_block(row["body"])}\n\n'
            write_atomic(directory / f'{name}.md', content)
        matches = [r for r in rows if r['kind'] == 'match']
        for row in matches:
            write_atomic(directory / f'MATCH_{slug(row["key"])}.md', match_report(row))
        write_atomic(directory / 'PERFORMANCE_TRENDS.md', '# AI BALL performance trends\n\n' +
                     json_block(trends([r['body'] for r in matches])))
        from club_ops import club_alerts, set_piece_review
        alerts = club_alerts(rows, current['game_date']) if current.get('game_date') else []
        write_atomic(directory / 'ALERTS.md', '# AI BALL contracts, eligibility and deadlines\n\n' + json_block(alerts))
        write_atomic(directory / 'SET_PIECES.md', '# AI BALL set-piece evidence\n\n' +
                     json_block(set_piece_review([r['body'] for r in matches])))
        dashboard = '# AI BALL season overview\n\n'
        dashboard += f'Club: {current.get("club", "Unknown")} · Date: {current.get("game_date", "Unknown")} · Status: {current["status"]}\n\n'
        dashboard += f'Player records: {sum(r["kind"] == "player" for r in rows)} · Completed matches: {sum(r["body"].get("status") == "completed" for r in matches)} · Alerts: {len(alerts)}\n\n'
        dashboard += '## Board/season objectives\n\n' + json_block(current.get('objectives', 'Not yet observed'))
        dashboard += '\n\n## Recorded results\n\n' + json_block(
            [{'date': r['game_date'], 'opponent': r['body'].get('opponent'),
              'goals_for': r['body'].get('goals_for'), 'goals_against': r['body'].get('goals_against')}
             for r in matches if r['body'].get('status') == 'completed']) + '\n\n'
        dashboard += '## Next fixtures\n\n' + json_block([r['body'] for r in rows if r['kind'] == 'fixture'
            and (not r['body'].get('date') or not current.get('game_date') or r['body']['date'] >= current['game_date'])])
        dashboard += '\n\n## Financial evidence (check observation dates)\n\n' + json_block(
            [{'observed': r['game_date'], 'data': r['body']} for r in rows if r['kind'] == 'finance'])
        dashboard += '\n\n[Alerts](ALERTS.md) · [Match plans](MATCH_PLANS.md) · [Trends](PERFORMANCE_TRENDS.md) · [Set pieces](SET_PIECES.md) · [Actions](ACTION_LOG.md)\n'
        write_atomic(directory / 'SEASON_OVERVIEW.md', dashboard)


def slug(value):
    return ''.join(c if c.isalnum() or c in '-_' else '_' for c in value)[:100] or 'match'


def json_block(value):
    return '```json\n' + json.dumps(value, indent=2, ensure_ascii=False) + '\n```'


def write_atomic(path, content):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(content, encoding='utf-8')
    temporary.replace(path)


def evaluate_deal(finance, offer):
    """All monetary amounts are pounds; never infer a slider conversion rate."""
    required_finance = ('transfer_budget', 'wage_headroom', 'max_individual_wage',
                        'pending_transfer_commitments', 'pending_weekly_wages',
                        'transfer_reserve', 'weekly_wage_reserve')
    required_offer = ('upfront_fee', 'signing_fee', 'other_upfront_fees', 'weekly_wage',
                      'contract_weeks', 'future_fixed_fees', 'maximum_addons',
                      'fee_ceiling', 'wage_ceiling')
    for key in required_finance:
        number(finance[key], key)
    for key in required_offer:
        number(offer[key], key)
    if offer['contract_weeks'] <= 0:
        raise ValueError('Contract duration must be positive')
    cash = offer['upfront_fee'] + offer['signing_fee'] + offer['other_upfront_fees']
    fee_risk = cash + offer['future_fixed_fees'] + offer['maximum_addons']
    remaining_transfer = finance['transfer_budget'] - finance['pending_transfer_commitments'] - cash
    remaining_wages = finance['wage_headroom'] - finance['pending_weekly_wages'] - offer['weekly_wage']
    reasons = []
    if remaining_transfer < finance['transfer_reserve']:
        reasons.append('Insufficient transfer room after commitments/reserve')
    if remaining_wages < finance['weekly_wage_reserve']:
        reasons.append('Insufficient weekly wage room after commitments/reserve')
    if offer['weekly_wage'] > min(finance['max_individual_wage'], offer['wage_ceiling']):
        reasons.append('Individual or negotiating wage ceiling exceeded')
    if fee_risk > offer['fee_ceiling']:
        reasons.append('Total potential fees exceed negotiating ceiling')
    return {'within_limits': not reasons, 'reasons': reasons,
            'cash_required': cash, 'total_potential_fees': fee_risk,
            'total_contract_cost': fee_risk + offer['weekly_wage'] * offer['contract_weeks'],
            'remaining_transfer': remaining_transfer, 'remaining_weekly_wages': remaining_wages,
            'note': 'Recheck dated game finances, signing fee accounting, clauses and eligibility before commitment.'}


def rank_candidates(candidates, weights):
    """Attribute suitability is a score, not a scout verdict or market price."""
    if not weights or sum(number(v, 'weight') for v in weights.values()) <= 0:
        raise ValueError('Provide positive role weights')
    results = []
    for candidate in candidates:
        attrs = candidate['attributes']
        missing = [name for name in weights if name not in attrs]
        score = None
        if not missing:
            score = sum(number(attrs[k], k, 20) * w for k, w in weights.items()) / sum(weights.values())
        results.append({'name': candidate['name'], 'role_score': score,
                        'missing_attributes': missing, 'financials': candidate.get('financials'),
                        'availability': candidate.get('availability', 'unknown'),
                        'evidence': candidate.get('evidence', 'missing')})
    return sorted(results, key=lambda r: (r['role_score'] is not None, r['role_score'] or 0), reverse=True)


def trends(matches):
    completed = [m for m in matches if m.get('status') == 'completed']
    result = {'completed_matches': len(completed), 'metrics': {},
              'warning': 'Small samples and different opponents do not establish tactical causation.'}
    for key in ('goals_for', 'goals_against', 'xg_for', 'xg_against', 'clear_chances_for', 'clear_chances_against'):
        values = [number(m[key], key) for m in completed if m.get(key) is not None]
        result['metrics'][key] = {'sample': len(values), 'mean': sum(values) / len(values) if values else None}
    return result


def compare_tactics(matches):
    groups = {}
    for match in matches:
        tactic_id = match.get('tactic_id')
        if tactic_id:
            groups.setdefault(tactic_id, []).append(match)
    return {'tactics': {key: trends(value) for key, value in groups.items()},
            'warning': 'Descriptive comparison only; opponents, lineup, venue and fitness may differ. Change few variables and collect more fixtures.'}


def match_report(row):
    match = row['body']
    text = f'# AI BALL match report — {match.get("opponent", row["key"])}\n\n'
    text += f'Observed {row["game_date"]}. Evidence: {row["evidence"]}\n\n'
    text += '| Measure | Our team | Opponent |\n|---|---:|---:|\n'
    for label, left, right in [('Goals', 'goals_for', 'goals_against'), ('xG', 'xg_for', 'xg_against'),
                               ('Shots', 'shots_for', 'shots_against'), ('On target', 'on_target_for', 'on_target_against'),
                               ('Clear chances', 'clear_chances_for', 'clear_chances_against')]:
        text += f'| {label} | {match.get(left, "Unknown")} | {match.get(right, "Unknown")} |\n'
    for title, key in [('Performance analysis', 'analysis'), ('Tactic and selection', 'tactic'),
                       ('Events', 'events'), ('Manager decisions', 'decisions'), ('Player analysis', 'players'),
                       ('Next match changes', 'next_changes')]:
        text += f'\n## {title}\n\n{json_block(match[key]) if key in match else "Not yet observed/analysed."}\n'
    return text


def match_advice(snapshot):
    """Evidence-driven prompts, not automatic tactical commands or player swaps."""
    minute = number(snapshot['minute'], 'minute', 150)
    goals_for = number(snapshot['goals_for'], 'goals_for')
    goals_against = number(snapshot['goals_against'], 'goals_against')
    advice = []
    for player in snapshot.get('players', []):
        if player.get('injured'):
            advice.append({'priority': 0, 'player': player['name'], 'reason': 'Injury: assess immediate replacement.'})
        if player.get('red_card'):
            advice.append({'priority': 0, 'player': player['name'], 'reason': 'Red card: rebalance remaining players; no replacement for dismissed player.'})
        condition = player.get('condition')
        if condition is not None and number(condition, 'condition', 100) <= 70:
            advice.append({'priority': 1, 'player': player['name'], 'reason': 'Condition at or below 70%; inspect workload and available bench.'})
        if minute >= 45 and player.get('rating') is not None and number(player['rating'], 'rating', 10) < 6.5:
            advice.append({'priority': 2, 'player': player['name'], 'reason': 'Low rating: check role, events and alternatives before changing.'})
    plan = 'main'
    if minute >= 60 and goals_for < goals_against:
        plan = 'chase'
    elif minute >= 75 and goals_for > goals_against:
        plan = 'protect'
    if minute >= 45 and snapshot.get('xg_for') is not None and snapshot.get('xg_against') is not None:
        if number(snapshot['xg_against'], 'xg_against') > number(snapshot['xg_for'], 'xg_for'):
            advice.append({'priority': 1, 'reason': 'Opponent has higher xG: examine chance quality and transition/set-piece protection.'})
    return {'plan_to_review': plan, 'priorities': sorted(advice, key=lambda r: r['priority']),
            'instruction': 'Inspect current game and verified saved plan; these are review prompts, not commands. Confirm substitutions before resuming.'}
