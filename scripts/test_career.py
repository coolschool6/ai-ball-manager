import json
import tempfile
import unittest
from pathlib import Path

from career import Career, evaluate_deal, rank_candidates, trends, match_advice, compare_tactics
from local_model import LocalModel
from assessment_import import attributes, import_assessment


class CareerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.career = Career(self.path / 'memory.sqlite3', 'club')

    def test_pause_persists_and_careers_are_isolated(self):
        self.career.set_state('active', game_date='2026-08-04')
        self.career.set_state('paused', screen='News')
        recovered = Career(self.path / 'memory.sqlite3', 'club')
        self.assertEqual(recovered.state(), {'status': 'paused', 'game_date': '2026-08-04', 'screen': 'News'})
        self.assertEqual(Career(self.path / 'memory.sqlite3', 'other').entities(), [])

    def test_any_team_can_initialize_but_existing_identity_cannot_be_overwritten(self):
        self.career.initialize('Example Athletic', 'save-a', '2031-07-01', 'Mobile')
        self.assertEqual(self.career.state()['club'], 'Example Athletic')
        with self.assertRaisesRegex(ValueError, 'another club/save'):
            self.career.initialize('Different United', 'save-b', '2031-07-01', 'Mobile')
        other = Career(self.path / 'memory.sqlite3', 'different')
        other.initialize('Different United', 'save-b', '2031-07-01', 'Mobile')
        other.record('player', 'Other player', '2031-07-01', 'frame', {})
        self.assertEqual(self.career.entities(), [])

    def test_dated_evidence_and_staleness(self):
        self.career.record('player', 'Example', '2026-08-01', 'frame-1', {'condition': 100})
        rows = self.career.entities('player', '2026-08-10', 2)
        self.assertTrue(rows[0]['stale'])
        self.assertEqual(rows[0]['age_days'], 9)
        with self.assertRaisesRegex(ValueError, 'older'):
            self.career.record('player', 'Example', '2026-07-31', 'old', {'condition': 80})
        with self.assertRaises(ValueError):
            self.career.record('player', 'Other', '2026-08-01', '', {})

    def test_pending_action_survives_restart_and_blocks_replay(self):
        action = self.career.action({'target': 'Pause'})
        self.career.finish_action(action, 'unknown', error='Readback lost')
        recovered = Career(self.path / 'memory.sqlite3', 'club')
        with self.assertRaisesRegex(ValueError, 'Resolve'):
            recovered.action({'target': 'Pause'})
        with self.assertRaisesRegex(ValueError, 'verification'):
            recovered.finish_action(action, 'verified')
        recovered.finish_action(action, 'failed', observation='Still playing', evidence='new-frame')
        self.assertEqual(recovered.pending(), [])

    def test_reviews_deduplicate_but_remain_pending(self):
        snapshot = {'minute': 72, 'phase': 'playing', 'events': [{'id': 'red-1', 'type': 'red_card'}]}
        self.assertEqual(len(self.career.due_reviews('m1', snapshot)), 3)
        self.assertEqual(self.career.due_reviews('m1', snapshot), [])
        self.assertEqual(len(self.career.reviews('m1')), 3)
        self.career.complete_review('m1', 'event-red-1', 'Rebalanced the midfield; verified frame')
        self.assertEqual(len(self.career.reviews('m1')), 2)
        self.assertEqual(len(self.career.due_reviews('m2', snapshot)), 3)

    def test_halftime_and_goal_reviews(self):
        due = self.career.due_reviews('m1', {'minute': 45, 'phase': 'halftime',
                                          'events': [{'id': 'g1', 'type': 'goal'}]})
        self.assertEqual({r['trigger'] for r in due}, {'halftime', 'event-g1'})

    def test_readiness_needs_real_control_evidence(self):
        self.career.capability('match', 'actual full-time screen')
        self.assertIn('substitution', self.career.readiness()['missing'])
        with self.assertRaises(ValueError):
            self.career.capability('substitution', '')

    def test_exports_do_not_invent_missing_analysis(self):
        self.career.set_state('paused', game_date='2026-08-04')
        self.career.record('match', '../../escape', '2026-08-04', 'FT screen',
                           {'status': 'completed', 'opponent': 'Example', 'goals_for': 1, 'goals_against': 1})
        output = self.path / 'reports'
        self.career.export(output)
        files = list(output.glob('MATCH_*.md'))
        self.assertEqual(len(files), 2)  # MATCH_PLANS and the fixture report
        report = next(p for p in files if p.name != 'MATCH_PLANS.md').read_text(encoding='utf-8')
        self.assertIn('Not yet observed/analysed.', report)
        self.assertIn('Unknown', report)
        self.assertEqual(len(list(self.path.glob('escape*'))), 0)

    def test_assessment_import_keeps_unknowns_and_unequal_groups(self):
        self.assertEqual(attributes('Passing/tackling 14. Stamina 15. Technique 12/13/13.'),
                         {'passing': 14, 'tackling': 14, 'stamina': 15})
        path = self.path / 'assessment.md'
        path.write_text('## Midfield\n| Example | 22 | £25K | 2030 | Passing 15, stamina 14. | Rotation |\n', encoding='utf-8')
        result = import_assessment(self.career, path, '2026-08-01')
        self.assertEqual(result['players_imported'], 1)
        player = self.career.entities('player')[0]['body']
        self.assertEqual(player['weekly_wage'], 25000)
        self.assertIsNone(player['natural_positions'])


class FootballLogicTests(unittest.TestCase):
    def finance(self):
        return dict(transfer_budget=30_000_000, wage_headroom=100_000, max_individual_wage=80_000,
                    pending_transfer_commitments=3_000_000, pending_weekly_wages=10_000,
                    transfer_reserve=2_000_000, weekly_wage_reserve=10_000)

    def offer(self):
        return dict(upfront_fee=15_000_000, signing_fee=1_000_000, other_upfront_fees=0,
                    weekly_wage=25_000, contract_weeks=208, future_fixed_fees=2_000_000,
                    maximum_addons=1_000_000, fee_ceiling=20_000_000, wage_ceiling=40_000)

    def test_costs_include_wages_future_fees_and_addons(self):
        result = evaluate_deal(self.finance(), self.offer())
        self.assertTrue(result['within_limits'])
        self.assertEqual(result['total_contract_cost'], 24_200_000)
        self.assertEqual(result['remaining_weekly_wages'], 65_000)

    def test_existing_commitments_and_ceiling_block_overspend(self):
        finance, offer = self.finance(), self.offer()
        finance['pending_transfer_commitments'] = 20_000_000
        offer['weekly_wage'] = 90_000
        result = evaluate_deal(finance, offer)
        self.assertFalse(result['within_limits'])
        self.assertGreaterEqual(len(result['reasons']), 3)

    def test_missing_and_nonfinite_costs_are_not_zero(self):
        offer = self.offer()
        del offer['maximum_addons']
        with self.assertRaises(KeyError):
            evaluate_deal(self.finance(), offer)
        offer = self.offer()
        offer['weekly_wage'] = float('nan')
        with self.assertRaises(ValueError):
            evaluate_deal(self.finance(), offer)

    def test_candidate_with_missing_attributes_is_not_scored(self):
        ranked = rank_candidates([{'name': 'Incomplete', 'attributes': {'passing': 20}},
                                  {'name': 'Known', 'attributes': {'passing': 14, 'tackling': 16}}],
                                 {'passing': 1, 'tackling': 2})
        self.assertEqual(ranked[0]['name'], 'Known')
        self.assertIsNone(ranked[1]['role_score'])

    def test_trends_exclude_pending_and_missing_metrics(self):
        result = trends([{'status': 'completed', 'goals_for': 2, 'xg_for': 0.76},
                         {'status': 'completed', 'goals_for': 1},
                         {'status': 'pending', 'goals_for': 9, 'xg_for': 9}])
        self.assertEqual(result['metrics']['goals_for']['mean'], 1.5)
        self.assertEqual(result['metrics']['xg_for']['sample'], 1)

    def test_match_advice_responds_to_condition_and_game_state(self):
        result = match_advice({'minute': 80, 'goals_for': 1, 'goals_against': 0,
                               'xg_for': 0.5, 'xg_against': 1.0,
                               'players': [{'name': 'Tired', 'condition': 65, 'rating': 6}]})
        self.assertEqual(result['plan_to_review'], 'protect')
        self.assertEqual(len(result['priorities']), 3)

    def test_comparison_keeps_different_tactics_and_sample_sizes(self):
        result = compare_tactics([{'status': 'completed', 'tactic_id': 'main', 'xg_for': 1.2},
                                  {'status': 'completed', 'tactic_id': 'trial', 'xg_for': 0.7},
                                  {'status': 'pending', 'tactic_id': 'main', 'xg_for': 8}])
        self.assertEqual(result['tactics']['main']['metrics']['xg_for']['mean'], 1.2)
        self.assertEqual(result['tactics']['trial']['completed_matches'], 1)


class LocalModelFailures(unittest.TestCase):
    def test_valid_structured_observation_is_preserved(self):
        body = dict(screen='Tactics', club=None, game_date=None, confidence=0.9,
                    facts=[], uncertainties=[], recommendation='Inspect',
                    proposal=dict(action='wait', x=0, y=0, target='None', category='navigation',
                                  reason='Need evidence', expected_result='No input'))
        self.assertEqual(LocalModel.parse_result({'message': {'content': json.dumps(body)}}), body)

    def test_empty_output_gives_actionable_error(self):
        with self.assertRaisesRegex(ValueError, 'No action created'):
            LocalModel.parse_result({'message': {'content': ''}})

    def test_truncation_and_invalid_json_fail_closed(self):
        for payload in ({'message': {'content': '{}'}, 'done_reason': 'length'},
                        {'message': {'content': 'not json'}}, {'error': 'model missing'}):
            with self.assertRaises(ValueError):
                LocalModel.parse_result(payload)


if __name__ == '__main__':
    unittest.main()
