"""Command-line tools for the managing AI; no background click loop or API key."""
import argparse
import json
import os
import sys
from pathlib import Path

from career import Career, evaluate_deal, rank_candidates, trends, match_advice, compare_tactics


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('work/ai-ball'))
    parser.add_argument('--career', help='Unique ID for the observed save; required for career operations')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    init = sub.add_parser('init', help='Initialize isolated memory for the observed team and save')
    init.add_argument('--club', required=True)
    init.add_argument('--save-id', required=True)
    init.add_argument('--date', required=True)
    init.add_argument('--edition', required=True)
    sub.add_parser('start', help='Explicitly enable this career for observed single-step inputs')
    pause = sub.add_parser('pause', help='Persistently stop new manager inputs')
    pause.add_argument('--note', default='User paused')
    record = sub.add_parser('record')
    record.add_argument('file', help='JSON: kind,key,game_date,evidence,body')
    assessment = sub.add_parser('import-assessment')
    assessment.add_argument('file')
    assessment.add_argument('--date', required=True)
    decision = sub.add_parser('decision')
    decision.add_argument('file', help='JSON decision fields')
    listing = sub.add_parser('list')
    listing.add_argument('--kind')
    listing.add_argument('--as-of', required=True)
    listing.add_argument('--stale-days', type=int, default=7)
    reviews = sub.add_parser('reviews')
    reviews.add_argument('match_id')
    reviews.add_argument('file', help='JSON minute,phase,events with stable IDs')
    advice = sub.add_parser('match-advice')
    advice.add_argument('file', help='JSON minute,goals_for,goals_against,players and available xG')
    close = sub.add_parser('review-done')
    close.add_argument('match_id')
    close.add_argument('trigger')
    close.add_argument('--note', required=True)
    deal = sub.add_parser('evaluate-deal')
    deal.add_argument('file', help='JSON finance and offer objects')
    rank = sub.add_parser('rank')
    rank.add_argument('file', help='JSON candidates and role attribute weights')
    sub.add_parser('trends')
    sub.add_parser('compare-tactics')
    export = sub.add_parser('export')
    export.add_argument('directory', type=Path)
    capability = sub.add_parser('capability')
    capability.add_argument('name')
    capability.add_argument('--evidence', required=True)
    sub.add_parser('readiness')
    sub.add_parser('devices')
    sub.add_parser('doctor')
    knowledge = sub.add_parser('knowledge')
    knowledge.add_argument('query')
    knowledge.add_argument('--edition')
    ocr = sub.add_parser('ocr')
    ocr.add_argument('image')
    ocr.add_argument('--output')
    label = sub.add_parser('find-label')
    label.add_argument('file')
    label.add_argument('label')
    label.add_argument('--confidence', type=float, default=0.9)
    metric = sub.add_parser('read-stat')
    metric.add_argument('file')
    metric.add_argument('label')
    compare = sub.add_parser('compare-frames')
    compare.add_argument('first')
    compare.add_argument('second')
    layout = sub.add_parser('layout')
    layout.add_argument('--serial', required=True)
    for name in ('rotation', 'scout-pipeline', 'verify-substitution', 'recover', 'checkpoint'):
        item = sub.add_parser(name)
        item.add_argument('file')
    alerts = sub.add_parser('alerts')
    alerts.add_argument('--as-of', required=True)
    sub.add_parser('set-pieces')
    sub.add_parser('dashboard')
    for operation in ('capture', 'act'):
        command = sub.add_parser(operation)
        command.add_argument('--serial', required=True)
        if operation == 'act':
            command.add_argument('file', help='Observed action request JSON')
    verify = sub.add_parser('verify')
    verify.add_argument('action_id', type=int)
    verify.add_argument('--result', choices=('success', 'failed'), required=True)
    verify.add_argument('--observation', required=True)
    verify.add_argument('--evidence', required=True)
    args = parser.parse_args(argv)
    command = args.command
    if command == 'knowledge':
        from knowledge import search_knowledge
        print(json.dumps(search_knowledge(args.query, args.edition), indent=2, ensure_ascii=False))
        return
    if command in {'doctor', 'ocr', 'find-label', 'read-stat', 'compare-frames', 'layout'}:
        from screen_reader import doctor, ocr_image, find_label, stat_row, changed_screen, read_layout
        if command == 'doctor':
            result = doctor()
        elif command == 'ocr':
            result = ocr_image(args.image)
            if args.output:
                from career import write_atomic
                write_atomic(Path(args.output), json.dumps(result, indent=2, ensure_ascii=False))
        elif command == 'find-label':
            result = find_label(read_json(args.file), args.label, args.confidence)
        elif command == 'read-stat':
            result = stat_row(read_json(args.file), args.label)
        elif command == 'compare-frames':
            result = changed_screen(args.first, args.second)
        else:
            from android import Android
            result = read_layout(Android(os.getenv('FM27_ADB'), os.getenv('FM27_WIFI_DEVICE')), args.serial)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if command == 'devices':
        from android import Android
        print(json.dumps({'devices': Android(os.getenv('FM27_ADB'), os.getenv('FM27_WIFI_DEVICE')).devices()}))
        return
    if not args.career:
        parser.error('--career is required; use a unique ID for the observed save, never a shared default')
    career = Career(args.data / 'career.sqlite3', args.career)
    if command == 'status':
        result = {'state': career.state(), 'pending_actions': career.pending(), 'readiness': career.readiness()}
    elif command == 'init':
        career.initialize(args.club, args.save_id, args.date, args.edition)
        result = career.state()
    elif command in {'start', 'pause'}:
        if command == 'start' and not career.state().get('save_id'):
            raise ValueError('Initialize the observed club/save identity before start')
        career.set_state('active' if command == 'start' else 'paused',
                         note='Explicit start' if command == 'start' else args.note)
        result = career.state()
    elif command == 'record':
        career.record(**read_json(args.file))
        result = {'recorded': True}
    elif command == 'decision':
        career.decision(**read_json(args.file))
        result = {'recorded': True}
    elif command == 'import-assessment':
        from assessment_import import import_assessment
        result = import_assessment(career, args.file, args.date)
    elif command == 'list':
        result = career.entities(args.kind, args.as_of, args.stale_days)
    elif command == 'reviews':
        due = career.due_reviews(args.match_id, read_json(args.file))
        result = {'new_triggers': due, 'pending_reviews': career.reviews(args.match_id),
                  'instruction': 'Combine missed minute checkpoints into one review now; do not make multiple changes blindly.'}
    elif command == 'review-done':
        career.complete_review(args.match_id, args.trigger, args.note)
        result = {'recorded': True}
    elif command == 'match-advice':
        result = match_advice(read_json(args.file))
    elif command == 'evaluate-deal':
        result = evaluate_deal(**read_json(args.file))
    elif command == 'rank':
        data = read_json(args.file)
        result = rank_candidates(data['candidates'], data['weights'])
    elif command == 'trends':
        result = trends([r['body'] for r in career.entities('match')])
    elif command == 'compare-tactics':
        result = compare_tactics([r['body'] for r in career.entities('match')])
    elif command == 'export':
        career.export(args.directory)
        result = {'reports': str(args.directory.resolve())}
    elif command == 'capability':
        career.capability(args.name, args.evidence)
        result = career.readiness()
    elif command == 'readiness':
        result = career.readiness()
    elif command == 'alerts':
        from club_ops import club_alerts
        result = club_alerts(career.entities(as_of=args.as_of), args.as_of)
    elif command == 'rotation':
        from club_ops import rotation_schedule
        result = rotation_schedule(**read_json(args.file))
    elif command == 'scout-pipeline':
        from club_ops import scout_pipeline
        result = scout_pipeline(**read_json(args.file))
    elif command == 'set-pieces':
        from club_ops import set_piece_review
        result = set_piece_review([r['body'] for r in career.entities('match')])
    elif command == 'verify-substitution':
        from club_ops import verify_substitution
        data = read_json(args.file)
        expected = data['expected']
        state = career.state()
        if (expected.get('save_id') != state.get('save_id') or
                expected.get('game_date') != state.get('game_date')):
            raise ValueError('Substitution readback must match the current career save/date checkpoint')
        result = verify_substitution(**data)
        key = str(data['expected'].get('incoming')) + '-for-' + str(data['expected'].get('outgoing'))
        career.record('workflow', key, expected['game_date'], data['readback'].get('evidence') or 'Unconfirmed readback',
                      {'expected': expected, 'readback': data['readback'], 'verified': result['verified']})
    elif command == 'recover':
        from club_ops import recovery_plan
        result = recovery_plan(career.state(), career.pending(), read_json(args.file))
    elif command == 'checkpoint':
        result = career.checkpoint(read_json(args.file))
    elif command == 'dashboard':
        rows = career.entities()
        result = {'state': career.state(), 'counts': {kind: sum(r['kind'] == kind for r in rows)
                  for kind in sorted({r['kind'] for r in rows})}, 'readiness': career.readiness(),
                  'pending_actions': career.pending(), 'trends': trends([r['body'] for r in rows if r['kind'] == 'match'])}
    elif command in {'capture', 'act'}:
        from android import Android
        from match_control import MatchControl
        controller = MatchControl(career, args.data / 'frames', args.serial,
                                  Android(os.getenv('FM27_ADB'), os.getenv('FM27_WIFI_DEVICE')))
        result = controller.capture() if command == 'capture' else controller.act(read_json(args.file))
    elif command == 'verify':
        career.finish_action(args.action_id, 'verified' if args.result == 'success' else 'failed',
                              observation=args.observation, evidence=args.evidence)
        result = {'recorded': True}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(1)
