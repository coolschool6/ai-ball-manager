"""Screenshot-guided, single-step match controls with explicit outcome receipts."""
import hashlib
import json
import time
from pathlib import Path

from android import Android, DeviceError, Frame
from career import write_atomic


class CareerStop:
    def __init__(self, career):
        self.career = career

    def is_set(self):
        return self.career.state()['status'] != 'active'


class MatchControl:
    def __init__(self, career, directory, serial, android=None):
        self.career = career
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        if not serial:
            raise ValueError('Select an explicit device serial')
        self.serial = serial
        self.android = android or Android()
        self.stop = CareerStop(career)

    def save_frame(self, frame):
        path = self.directory / (frame.digest + '.png')
        path.write_bytes(frame.png)
        metadata = {'path': str(path.resolve()), 'sha256': frame.digest,
                    'width': frame.width, 'height': frame.height,
                    'observed': frame.observed, 'serial': self.serial}
        write_atomic(self.directory / 'latest-frame.json', json.dumps(metadata, indent=2))
        return metadata

    def capture(self):
        # Read-only capture is useful even when input is paused.
        return self.save_frame(self.android.capture(self.serial))

    def load_frame(self, expected_hash):
        data = json.loads((self.directory / 'latest-frame.json').read_text(encoding='utf-8'))
        if data['serial'] != self.serial or data['sha256'] != expected_hash:
            raise DeviceError('Frame/device selection changed. Recapture.')
        png = Path(data['path']).read_bytes()
        if hashlib.sha256(png).hexdigest() != expected_hash:
            raise DeviceError('Saved frame was changed. Recapture.')
        if not 0 <= time.monotonic() - data['observed'] <= 10:
            raise DeviceError('Frame is expired. Recapture.')
        return Frame(png, data['width'], data['height'], data['observed'])

    def act(self, request):
        """Call after visually reading a fresh frame. Never guesses button coordinates."""
        if self.stop.is_set():
            raise DeviceError('Career is paused. Explicitly start/resume before inputs.')
        operation = request['operation']
        if operation not in {'pause', 'resume', 'navigate', 'substitution', 'tactic_change'}:
            raise ValueError('Unsupported match operation')
        if not request.get('target') or not request.get('expected_result'):
            raise ValueError('Target label and expected result are required')
        frame = self.load_frame(request['frame_hash'])
        action_id = self.career.action(dict(request, serial=self.serial, before=frame.digest))
        try:
            after = self.android.observed_input(
                self.serial, frame, request['action'], tuple(request.get('coordinates', [])), self.stop,
                tuple(request['target_region']), request['anchors'], request.get('duration_ms', 350))
            metadata = self.save_frame(after)
        except Exception as exc:
            self.career.finish_action(action_id, 'unknown', error=str(exc))
            # No automatic retry: the input may have reached the game.
            raise DeviceError(f'Action {action_id}: inspect outcome before any retry. {exc}') from exc
        self.career.finish_action(action_id, 'unverified', after=metadata)
        return {'action_id': action_id, 'status': 'awaiting_visual_verification', 'frame': metadata,
                'expected_result': request['expected_result']}

    def verify(self, action_id, succeeded, observation, evidence):
        if not observation.strip() or not evidence.strip():
            raise ValueError('Readback observation and evidence are required')
        self.career.finish_action(action_id, 'verified' if succeeded else 'failed',
                                  observation=observation, evidence=evidence)
        return {'action_id': action_id, 'status': 'verified' if succeeded else 'failed'}
