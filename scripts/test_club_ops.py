import tempfile
import unittest
from pathlib import Path

from club_ops import (choose_lineup, rotation_schedule, club_alerts, set_piece_review,
                      scout_pipeline, recovery_plan, verify_substitution)
from career import Career
from knowledge import search_knowledge


def player(name, score=15, positions=None, condition=100):
    return {'id': name, 'positions': positions or ['MC'], 'role_scores': {'Playmaker': score},
            'condition': condition, 'observed_date': '2031-08-01', 'available': True, 'eligible': True}


class ClubOperationsTests(unittest.TestCase):
    def test_assignment_is_global_and_never_uses_player_twice(self):
        versatile = player('Versatile', 18, ['MC', 'AMC'])
        specialist = player('Specialist', 16, ['MC'])
        slots = [{'id': 'midfield', 'positions': ['MC'], 'role': 'Playmaker'},
                 {'id': 'number10', 'positions': ['AMC'], 'role': 'Playmaker'}]
        result = choose_lineup([versatile, specialist], slots, '2031-08-01')
        self.assertTrue(result['complete'])
        self.assertEqual({r['slot']: r['player_id'] for r in result['lineup']},
                         {'midfield': 'Specialist', 'number10': 'Versatile'})

    def test_fitness_staleness_and_eligibility_are_not_guessed(self):
        players = [player('Tired', condition=65), player('Unknown')]
        players[1]['eligible'] = None
        result = choose_lineup(players, [{'id': 'mid', 'positions': ['MC'], 'role': 'Playmaker'}], '2031-08-02')
        self.assertFalse(result['complete'])
        self.assertEqual(len(result['excluded']), 2)

    def test_rotation_accounts_for_planned_minutes_without_predicting_recovery(self):
        players = [player('A', 15), player('B', 14.9)]
        slots = [{'id': 'mid', 'positions': ['MC'], 'role': 'Playmaker'}]
        result = rotation_schedule(players, slots, [{'date': '2031-08-02'}, {'date': '2031-08-05'}], '2031-08-01')
        self.assertNotEqual(result['fixtures'][0]['selection']['lineup'][0]['player_id'],
                            result['fixtures'][1]['selection']['lineup'][0]['player_id'])
        self.assertTrue(all(r['provisional'] for r in result['fixtures']))

    def test_contract_deadline_and_pending_permit_alerts(self):
        rows = [{'kind': 'player', 'key': 'A', 'game_date': '2031-07-31',
                 'body': {'contract_expiry': '2031-08-15', 'morale': 'unhappy'}},
                {'kind': 'deadline', 'key': 'Registration', 'game_date': '2031-08-01',
                 'body': {'due_date': '2031-08-02'}},
                {'kind': 'deal', 'key': 'B', 'game_date': '2031-08-01', 'body': {'state': 'permit_pending'}}]
        alerts = club_alerts(rows, '2031-08-01')
        self.assertEqual(alerts[0]['key'], 'Registration')
        self.assertEqual({r['type'] for r in alerts}, {'contract', 'morale', 'stale', 'deadline', 'eligibility'})

    def test_unknown_contract_year_is_not_an_invented_deadline(self):
        rows = [{'kind': 'player', 'key': 'A', 'game_date': '2031-08-01', 'body': {'contract_year': 2031}}]
        self.assertEqual(club_alerts(rows, '2031-08-01'), [])

    def test_scout_pipeline_requires_cost_and_interest_evidence(self):
        result = scout_pipeline([{'name': 'A', 'stage': 'shortlisted'}], '2031-08-01')
        self.assertFalse(result['tasks'][0]['ready_for_cost_review'])
        self.assertIn('asking_price', result['tasks'][0]['missing'])

    def test_set_piece_review_counts_only_labelled_completed_events(self):
        result = set_piece_review([{'status': 'completed', 'set_piece_events': [
            {'phase': 'corner', 'side': 'against', 'goal': True, 'xg': 0.3},
            {'phase': 'open_play', 'side': 'for', 'goal': True}]},
            {'status': 'pending', 'set_piece_events': [{'phase': 'corner', 'side': 'for', 'goal': True}]}])
        self.assertEqual(result['phases']['corner']['goals_against'], 1)
        self.assertEqual(result['phases']['corner']['goals_for'], 0)

    def test_recovery_rejects_wrong_save_pause_and_pending_action(self):
        state = {'status': 'active', 'save_id': 'a', 'club': 'A'}
        self.assertFalse(recovery_plan(state, [], {'save_id': 'b', 'club': 'B'})['input_allowed'])
        self.assertFalse(recovery_plan(dict(state, status='paused'), [], state)['input_allowed'])
        self.assertFalse(recovery_plan(state, [{'id': 1}], state)['input_allowed'])
        self.assertTrue(recovery_plan(state, [], state)['input_allowed'])

    def test_substitution_needs_actual_names_identity_and_applied_evidence(self):
        expected = {'incoming': 'A', 'outgoing': 'B', 'save_id': 's1', 'game_date': '2031-08-01'}
        pending = dict(expected, applied=False, source='active_lineup', evidence='frame')
        self.assertFalse(verify_substitution(expected, pending)['verified'])
        self.assertTrue(verify_substitution(expected, dict(pending, applied=True))['verified'])
        self.assertFalse(verify_substitution(expected, dict(pending, applied=True, incoming='C'))['verified'])

    def test_dashboard_exports_work_for_arbitrary_club(self):
        with tempfile.TemporaryDirectory() as directory:
            career = Career(Path(directory) / 'db.sqlite3', 'any-club')
            career.initialize('Example Athletic', 'unique', '2031-08-01', 'FM27 Mobile')
            career.export(Path(directory) / 'reports')
            text = (Path(directory) / 'reports/SEASON_OVERVIEW.md').read_text(encoding='utf-8')
            self.assertIn('Example Athletic', text)
            self.assertTrue((Path(directory) / 'reports/ALERTS.md').is_file())

    def test_checkpoint_keeps_pause_and_cannot_switch_careers(self):
        with tempfile.TemporaryDirectory() as directory:
            career = Career(Path(directory) / 'db.sqlite3')
            career.initialize('Example', 'save-a', '2031-08-01', 'Mobile')
            state = career.checkpoint({'club': 'Example', 'save_id': 'save-a', 'game_date': '2031-08-02',
                                       'screen': 'Inbox', 'evidence': 'frame', 'status': 'active'})
            self.assertEqual(state['status'], 'paused')
            self.assertEqual(state['game_date'], '2031-08-02')
            with self.assertRaises(ValueError):
                career.checkpoint({'club': 'Other', 'save_id': 'save-b'})

    def test_knowledge_is_version_filtered_and_keeps_sources(self):
        result = search_knowledge('tactics', 'FM27 Mobile')
        self.assertTrue(any('sports-interactive' in s['url'] for s in result['sources']))
        other = search_knowledge('tactics', 'Different Mobile Edition')
        self.assertFalse(any(s['id'] == 'si-mobile-tactics-2027' for s in other['sources']))


if __name__ == '__main__':
    unittest.main()
