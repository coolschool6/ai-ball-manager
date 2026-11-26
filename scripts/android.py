"""USB transport and supervised FM27 Mobile input."""
import hashlib
import functools
import ipaddress
import os
import re
import shutil
import struct
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

PACKAGE = "com.netflix.NGP.FootballManagerMobile"
RESUMED = re.compile(r"\b(?:mResumedActivity|topResumedActivity)\s*[:=].*?\bu\d+\s+([\w.]+)/")


class DeviceError(RuntimeError):
    pass


def exclusive_input(function):
    """Serialize all console/runner inputs across Windows processes."""
    @functools.wraps(function)
    def locked(*args, **kwargs):
        if os.name == 'nt':
            import msvcrt
        else:
            import fcntl
        directory = Path(os.getenv("LOCALAPPDATA", str(Path(__file__).parent))) / "FM27MobileManager"
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "device-input.lock").open("a+b") as handle:
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            try:
                if os.name == 'nt':
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise DeviceError("Another controller is using the phone. Wait and recapture.") from exc
            try:
                return function(*args, **kwargs)
            finally:
                handle.seek(0)
                if os.name == 'nt':
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    return locked


@dataclass(frozen=True)
class Frame:
    png: bytes
    width: int
    height: int
    observed: float

    @property
    def digest(self):
        return hashlib.sha256(self.png).hexdigest()


class Android:
    def __init__(self, adb=None, wifi_device=None):
        self.wifi_device = wifi_device
        if wifi_device:
            host, _, port = wifi_device.rpartition(":")
            if (not port.isdecimal() or not 1 <= int(port) <= 65535
                    or not any(self.in_subnet(host, subnet) for subnet in
                               ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))):
                raise DeviceError("FM27_WIFI_DEVICE must be a private IPv4 address and port.")
        bundled = Path(__file__).resolve().parents[2] / "work/platform-tools/adb.exe"
        self.adb = adb or shutil.which("adb") or (str(bundled) if bundled.is_file() else None)
        if not self.adb:
            raise DeviceError("ADB unavailable. Set FM27_ADB to the full path to adb.exe.")

    @staticmethod
    def in_subnet(host, subnet):
        try:
            return ipaddress.IPv4Address(host) in ipaddress.IPv4Network(subnet)
        except ValueError:
            return False

    def run(self, *args):
        try:
            result = subprocess.run(
                [self.adb, *args], capture_output=True, timeout=8, check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired as exc:
            raise DeviceError("ADB timed out. Input outcome may be unknown.") from exc
        except subprocess.CalledProcessError as exc:
            raise DeviceError(exc.stderr.decode(errors="replace").strip() or "ADB command failed") from exc
        except OSError as exc:
            raise DeviceError(str(exc)) from exc
        return result.stdout

    def devices(self):
        rows = self.run("devices", "-l").decode(errors="replace").splitlines()
        return [tuple(row.split(maxsplit=2)) for row in rows if len(row.split()) >= 2
                and not row.startswith(("List of devices", "*"))]

    def ready(self, serial):
        matches = [row for row in self.devices() if row[0] == serial]
        if not matches or matches[0][1] != "device":
            raise DeviceError("Selected device is unavailable or unauthorized.")
        if serial == self.wifi_device:
            return
        if self.run("-d", "get-serialno").decode(errors="replace").strip() != serial:
            raise DeviceError("Connect exactly one authorized USB device and select it.")

    def shell(self, serial, *args):
        return self.run("-s", serial, "shell", *args).decode(errors="replace")

    def foreground(self, serial):
        text = self.shell(serial, "dumpsys", "activity", "activities")
        packages = set(RESUMED.findall(text))
        return packages.pop() if len(packages) == 1 else None

    def require_game(self, serial):
        self.ready(serial)
        if self.foreground(serial) != PACKAGE:
            raise DeviceError("The Netflix FM Mobile package is not the sole resumed application.")

    def inspect(self, serial):
        self.ready(serial)
        model = self.shell(serial, "getprop", "ro.product.model").strip()
        release = self.shell(serial, "getprop", "ro.build.version.release").strip()
        display = self.shell(serial, "wm", "size").strip()
        installed = self.shell(serial, "pm", "path", PACKAGE).strip().startswith("package:")
        version = self.shell(serial, "dumpsys", "package", PACKAGE) if installed else ""
        match = re.search(r"\bversionName=(\S+)", version)
        return {
            "model": model, "android": release, "display": display,
            "installed": installed, "version": match[1] if match else None,
            "foreground": self.foreground(serial) == PACKAGE,
        }

    def capture(self, serial):
        self.require_game(serial)
        png = self.run("-s", serial, "exec-out", "screencap", "-p")
        if self.foreground(serial) != PACKAGE:
            raise DeviceError("Foreground changed during capture. Frame discarded.")
        if (len(png) < 45 or png[:8] != b"\x89PNG\r\n\x1a\n"
                or png[12:16] != b"IHDR" or png[-8:-4] != b"IEND"):
            raise DeviceError("ADB returned an incomplete or invalid PNG.")
        width, height = struct.unpack(">II", png[16:24])
        if not (0 < width <= 8192 and 0 < height <= 8192):
            raise DeviceError("Screenshot dimensions are unsupported.")
        return Frame(png, width, height, time.monotonic())

    @staticmethod
    def same_static_screen(first, second):
        """Allow small animated indicators while still rejecting UI transitions."""
        if (first.width, first.height) != (second.width, second.height):
            return False
        try:
            from io import BytesIO
            import numpy as np
            from PIL import Image
            a = np.asarray(Image.open(BytesIO(first.png)).convert("RGB"), dtype=np.int16)
            b = np.asarray(Image.open(BytesIO(second.png)).convert("RGB"), dtype=np.int16)
        except Exception:
            return first.digest == second.digest
        delta = np.abs(a - b)
        changed = np.any(delta > 32, axis=2)
        return (float(changed.mean()) <= 0.0015
                and float(delta.mean()) <= 1.0)

    @exclusive_input
    def approved_input(self, serial, frame, action, coordinates, stopped):
        if action not in {"tap", "swipe", "back"}:
            raise DeviceError("Unsupported action.")
        required = {"tap": 2, "swipe": 4, "back": 0}[action]
        if len(coordinates) != required or any(
            type(value) is not int or not 0 <= value < (frame.width, frame.height)[index % 2]
            for index, value in enumerate(coordinates)
        ):
            raise DeviceError("Input is outside the approved screenshot.")
        if stopped.is_set() or time.monotonic() - frame.observed > 90:
            raise DeviceError("Approval stopped or screenshot expired.")
        current = self.capture(serial)
        if not self.same_static_screen(frame, current):
            raise DeviceError("Screen changed. Capture it again before approving.")
        args = ["keyevent", "4"] if action == "back" else [action, *map(str, coordinates)]
        if action == "swipe":
            args.append("350")
        try:
            if stopped.is_set():
                raise DeviceError("Emergency stop is active.")
            self.shell(serial, "input", *args)
            time.sleep(0.4)
            return self.capture(serial)
        except DeviceError as exc:
            raise DeviceError(f"Input or readback outcome is unknown. Reobserve before retrying. {exc}") from exc

    @exclusive_input
    def approved_text_input(self, serial, frame, value, stopped):
        """Enter a short, reviewed UI label after confirming the visible dialog."""
        if (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9 ._-]{1,60}", value)
                or stopped.is_set() or time.monotonic() - frame.observed > 90):
            raise DeviceError("Text is unsupported, too long, or the approval has stopped/expired.")
        current = self.capture(serial)
        if not self.same_static_screen(frame, current):
            raise DeviceError("Screen changed. Capture it again before approving text entry.")
        try:
            if stopped.is_set():
                raise DeviceError("Emergency stop is active.")
            self.shell(serial, "input", "text", value.replace(" ", "%s"))
            time.sleep(0.3)
            return self.capture(serial)
        except DeviceError as exc:
            raise DeviceError(f"Text input or readback outcome is unknown. Reobserve before retrying. {exc}") from exc

    @staticmethod
    def same_regions(first, second, regions):
        """Compare observed target/anchors while allowing a live clock elsewhere."""
        if (first.width, first.height) != (second.width, second.height):
            return False
        from io import BytesIO
        from PIL import Image, ImageChops
        a = Image.open(BytesIO(first.png)).convert('RGB')
        b = Image.open(BytesIO(second.png)).convert('RGB')
        for region in regions:
            difference = ImageChops.difference(a.crop(region), b.crop(region))
            pixels = list(difference.get_flattened_data() if hasattr(difference, 'get_flattened_data')
                          else difference.getdata())
            changed = sum(max(pixel) > 24 for pixel in pixels)
            mean = sum(sum(pixel) for pixel in pixels) / (len(pixels) * 3)
            if changed / len(pixels) > 0.005 or mean > 1:
                return False
        return True

    @exclusive_input
    def observed_input(self, serial, frame, action, coordinates, stopped,
                       target_region, anchors, duration_ms=350):
        """One bounded input with fresh target + independent anchor verification.

        The caller must observe the returned frame; dispatch is never success proof.
        Existing supervised controls retain their whole-screen guard.
        """
        if action not in {'tap', 'swipe', 'back'}:
            raise DeviceError('Unsupported action.')
        count = {'tap': 2, 'swipe': 4, 'back': 0}[action]
        if len(coordinates) != count or any(type(v) is not int or
                not 0 <= v < (frame.width, frame.height)[i % 2]
                for i, v in enumerate(coordinates)):
            raise DeviceError('Input is outside the observed screenshot.')
        if type(duration_ms) is not int or not 100 <= duration_ms <= 2000:
            raise DeviceError('Swipe duration must be 100–2000ms.')
        if not anchors:
            raise DeviceError('An independent stable anchor is required.')
        regions = [tuple(target_region), *(tuple(r) for r in anchors)]
        for x1, y1, x2, y2 in regions:
            if (any(type(v) is not int for v in (x1, y1, x2, y2)) or
                    not 0 <= x1 < x2 <= frame.width or
                    not 0 <= y1 < y2 <= frame.height or
                    x2 - x1 < 16 or y2 - y1 < 16):
                raise DeviceError('Invalid or undersized observation region.')
        tx1, ty1, tx2, ty2 = regions[0]
        if action != 'back' and not (tx1 <= coordinates[0] < tx2 and
                                            ty1 <= coordinates[1] < ty2):
            raise DeviceError('Input start must be inside the observed target.')
        # One anchor must be spatially independent of the target.
        if not any(x2 <= tx1 or x1 >= tx2 or y2 <= ty1 or y1 >= ty2
                   for x1, y1, x2, y2 in regions[1:]):
            raise DeviceError('Anchor must be independent of the target.')
        if stopped.is_set() or time.monotonic() - frame.observed > 10:
            raise DeviceError('Stopped or live frame expired. Recapture.')
        current = self.capture(serial)
        if not self.same_regions(frame, current, regions):
            raise DeviceError('Target, anchor or orientation changed. Recapture.')
        if stopped.is_set():
            raise DeviceError('Emergency stop is active.')
        args = ['keyevent', '4'] if action == 'back' else [action, *map(str, coordinates)]
        if action == 'swipe':
            args.append(str(duration_ms))
        try:
            self.shell(serial, 'input', *args)
            time.sleep(0.15)
            return self.capture(serial)
        except DeviceError as exc:
            raise DeviceError(f'Input outcome unknown; inspect before retrying. {exc}') from exc

