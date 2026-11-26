import struct
import threading
import time
import unittest
from unittest.mock import patch

from android import Android, DeviceError, PACKAGE


def png(width=1280, height=720, marker=b"a"):
    return (b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
            + struct.pack(">II", width, height) + marker * 17 + b"IEND\x00\x00\x00\x00")


class SimulatedAdb(Android):
    def __init__(self):
        self.wifi_device = None
        self.package = PACKAGE
        self.state = b"device"
        self.image = png()
        self.inputs = []
        self.disconnect_on_input = False
        self.usb_serial = b"test"

    def run(self, *args):
        if args == ("devices", "-l"):
            return b"List of devices attached\ntest " + self.state + b"\n"
        if args == ("-d", "get-serialno"):
            return self.usb_serial
        if args[2:5] == ("shell", "dumpsys", "activity"):
            return f"topResumedActivity=ActivityRecord{{123 u0 {self.package}/.Main}}".encode()
        if args[2:] == ("exec-out", "screencap", "-p"):
            return self.image
        if args[2:4] == ("shell", "input"):
            self.inputs.append(args[4:])
            self.image = png(marker=b"b")
            if self.disconnect_on_input:
                self.state = b"offline"
            return b""
        raise AssertionError(args)


class TestGuardedInput(unittest.TestCase):
    def setUp(self):
        self.adb = SimulatedAdb()
        self.stop = threading.Event()

    def test_capture_dimensions(self):
        frame = self.adb.capture("test")
        self.assertEqual((frame.width, frame.height), (1280, 720))

    def test_wrong_foreground(self):
        self.adb.package = "com.android.settings"
        with self.assertRaisesRegex(DeviceError, "sole resumed"):
            self.adb.capture("test")

    def test_unauthorized(self):
        self.adb.state = b"unauthorized"
        with self.assertRaisesRegex(DeviceError, "unauthorized"):
            self.adb.capture("test")

    def test_configured_wifi_target(self):
        self.adb.wifi_device = "192.168.0.10:43210"
        self.adb.usb_serial = b"other"
        with patch.object(self.adb, "devices", return_value=[(self.adb.wifi_device, "device")]):
            self.adb.ready(self.adb.wifi_device)

    def test_public_wifi_target_rejected(self):
        with self.assertRaisesRegex(DeviceError, "private IPv4"):
            Android("adb", "8.8.8.8:43210")

    def test_wrong_usb_target(self):
        self.adb.usb_serial = b"other"
        with self.assertRaisesRegex(DeviceError, "one authorized USB"):
            self.adb.capture("test")

    def test_invalid_png(self):
        self.adb.image = b"invalid"
        with self.assertRaisesRegex(DeviceError, "invalid PNG"):
            self.adb.capture("test")

    def test_changed_orientation(self):
        frame = self.adb.capture("test")
        self.adb.image = png(720, 1280)
        with self.assertRaisesRegex(DeviceError, "Screen changed"):
            self.adb.approved_input("test", frame, "tap", (50, 50), self.stop)
        self.assertEqual(self.adb.inputs, [])

    def test_expired_frame(self):
        frame = self.adb.capture("test")
        with patch("android.time.monotonic", return_value=time.monotonic() + 91):
            with self.assertRaisesRegex(DeviceError, "expired"):
                self.adb.approved_input("test", frame, "back", (), self.stop)
        self.assertEqual(self.adb.inputs, [])

    def test_stop_prevents_dispatch(self):
        frame = self.adb.capture("test")
        self.stop.set()
        with self.assertRaisesRegex(DeviceError, "stopped"):
            self.adb.approved_input("test", frame, "back", (), self.stop)
        self.assertEqual(self.adb.inputs, [])

    def test_out_of_bounds_rejected(self):
        frame = self.adb.capture("test")
        with self.assertRaisesRegex(DeviceError, "outside"):
            self.adb.approved_input("test", frame, "tap", (1280, 0), self.stop)
        self.assertEqual(self.adb.inputs, [])

    @patch("android.time.sleep")
    def test_single_tap_and_readback(self, _sleep):
        frame = self.adb.capture("test")
        after = self.adb.approved_input("test", frame, "tap", (13, 54), self.stop)
        self.assertNotEqual(frame.digest, after.digest)
        self.assertEqual(self.adb.inputs, [("tap", "13", "54")])

    @patch("android.time.sleep")
    def test_disconnect_after_dispatch_is_unknown(self, _sleep):
        frame = self.adb.capture("test")
        self.adb.disconnect_on_input = True
        with self.assertRaisesRegex(DeviceError, "outcome is unknown"):
            self.adb.approved_input("test", frame, "back", (), self.stop)
        self.assertEqual(self.adb.inputs, [("keyevent", "4")])


if __name__ == "__main__":
    unittest.main()
