import io
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw
from android import Frame, DeviceError
from career import Career
from match_control import MatchControl
from test_android import SimulatedAdb


def screenshot(clock=False, target=False, anchor=False):
    image = Image.new('RGB', (400, 240), '#101010')
    draw = ImageDraw.Draw(image)
    draw.rectangle((300, 0, 399, 39), fill='blue' if not target else 'red')
    draw.rectangle((10, 0, 79, 39), fill='green' if not anchor else 'red')
    if clock:
        draw.rectangle((100, 0, 150, 39), fill='white')
    stream = io.BytesIO()
    image.save(stream, format='PNG')
    return stream.getvalue()


class MatchGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.career = Career(Path(self.temp.name) / 'db.sqlite3')
        self.adb = SimulatedAdb()
        self.adb.image = screenshot()
        self.control = MatchControl(self.career, Path(self.temp.name) / 'frames', 'test', self.adb)
        self.stop = threading.Event()

    def request(self, frame):
        return dict(operation='pause', action='tap', frame_hash=frame['sha256'],
                    coordinates=[340, 20], target='Pause', expected_result='Play button and frozen clock',
                    target_region=[300, 0, 400, 40], anchors=[[10, 0, 80, 40]])

    @patch('android.time.sleep')
    def test_clock_changes_are_allowed_and_receipt_needs_verification(self, _sleep):
        self.career.set_state('active')
        before = self.control.capture()
        self.adb.image = screenshot(clock=True)
        result = self.control.act(self.request(before))
        self.assertEqual(result['status'], 'awaiting_visual_verification')
        self.assertEqual(len(self.adb.inputs), 1)
        self.assertEqual(self.career.pending()[0]['state'], 'unverified')
        self.control.verify(result['action_id'], True, 'Play button visible; clock frozen', 'frame-after')
        self.assertEqual(self.career.pending(), [])

    def test_target_change_blocks_dispatch(self):
        self.career.set_state('active')
        before = self.control.capture()
        self.adb.image = screenshot(target=True)
        with self.assertRaisesRegex(DeviceError, 'Target'):
            self.control.act(self.request(before))
        self.assertEqual(self.adb.inputs, [])

    def test_anchor_change_blocks_dispatch(self):
        self.career.set_state('active')
        before = self.control.capture()
        self.adb.image = screenshot(anchor=True)
        with self.assertRaisesRegex(DeviceError, 'anchor'):
            self.control.act(self.request(before))
        self.assertEqual(self.adb.inputs, [])

    def test_paused_career_cannot_dispatch(self):
        before = self.control.capture()
        with self.assertRaisesRegex(DeviceError, 'paused'):
            self.control.act(self.request(before))
        self.assertEqual(self.adb.inputs, [])

    def test_expired_frame_and_wrong_serial_block_input(self):
        self.career.set_state('active')
        before = self.control.capture()
        with patch('match_control.time.monotonic', return_value=time.monotonic() + 11):
            with self.assertRaisesRegex(DeviceError, 'expired'):
                self.control.act(self.request(before))
        self.control.serial = 'wrong'
        with self.assertRaisesRegex(DeviceError, 'device'):
            self.control.act(self.request(before))
        self.assertEqual(self.adb.inputs, [])

    def test_independent_anchor_required(self):
        frame = self.adb.capture('test')
        with self.assertRaisesRegex(DeviceError, 'independent'):
            self.adb.observed_input('test', frame, 'tap', (340, 20), self.stop,
                                    (300, 0, 400, 40), [(300, 0, 400, 40)])
        self.assertEqual(self.adb.inputs, [])

    @patch('android.time.sleep')
    def test_disconnect_after_dispatch_is_unknown_and_not_replayed(self, _sleep):
        self.career.set_state('active')
        before = self.control.capture()
        self.adb.disconnect_on_input = True
        with self.assertRaisesRegex(DeviceError, 'outcome'):
            self.control.act(self.request(before))
        self.assertEqual(self.career.pending()[0]['state'], 'unknown')
        self.assertEqual(len(self.adb.inputs), 1)


if __name__ == '__main__':
    unittest.main()
