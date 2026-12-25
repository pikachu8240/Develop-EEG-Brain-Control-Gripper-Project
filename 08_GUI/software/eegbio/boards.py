"""USB link to the controller board: find the board, ask which program it runs, read its signals and install the program on it.

Text protocol, one line each (115200 baud, the same on every board):
    time_us,counts                              EEG, 250 samples/s, 0.125 mV per count
    #E,envelope_mV,command                      EMG, 50 lines/s, command 0 to 1.2
    #ID,board,case,signal,version,source        answer to "id"; case 0 = both, source SENSOR or TEST
    #S,time,mode,state,confidence,positions,forces,battery      5 lines/s
    # text                                      message for the user
"""
from __future__ import annotations

import contextlib
import os
import re
import threading
import time
from collections import deque
from pathlib import Path

FIRMWARE_DIR = Path(__file__).resolve().parents[1] / "firmware"
BAUD = 115200
VERSION = "2.1"                                                      # version of the board programs in the folder firmware
BOARDS = {
    "esp32": "ESP32",
    "esp32s3": "ESP32-S3",
    "esp32s2": "ESP32-S2",
    "esp32c3": "ESP32-C3",
    "esp8266": "ESP8266 (NodeMCU, D1 mini)",
    "uno": "Arduino Uno",
    "nano": "Arduino Nano",
    "mega": "Arduino Mega 2560",
    "leonardo": "Arduino Leonardo, Micro",
    "pico": "Raspberry Pi Pico",
    "pico2": "Raspberry Pi Pico 2",
    "other": "Other board",
}
ID_NAMES = {"ESP32": "ESP32", "ESP32S3": "ESP32-S3", "ESP32S2": "ESP32-S2", "ESP32C3": "ESP32-C3", "ESP8266": "ESP8266", "ATMEGA328P": "Arduino Uno / Nano", "MEGA2560": "Arduino Mega 2560",
            "ATMEGA32U4": "Arduino Leonardo / Micro", "RP2040": "Raspberry Pi Pico", "RP2350": "Raspberry Pi Pico 2", "OTHER": "Other board"}
KIND_OF_ID = {"ESP32": "esp32", "ESP32S3": "esp32s3", "ESP32S2": "esp32s2", "ESP32C3": "esp32c3", "ESP8266": "esp8266", "MEGA2560": "mega", "ATMEGA328P": "uno", "ATMEGA32U4": "leonardo",
              "RP2040": "pico", "RP2350": "pico2"}
FIRMWARE_OF = {k: "uno" if k == "nano" else k for k in BOARDS if k != "other"}      # the Uno and the Nano have the same chip
CASE_BOARDS = ("esp32", "uno", "nano", "mega")                       # have a program with motor control for every case; the others only send the signals
ESP_CHIPS = {"esp32": ("esp32", 0x1000), "esp32s2": ("esp32s2", 0x1000), "esp32s3": ("esp32s3", 0x0), "esp32c3": ("esp32c3", 0x0), "esp8266": ("esp8266", None)}     # name for esptool, address of the bootloader
# USB chips of the boards. The CP2102, the CH340 and the FTDI chip are used on several boards: the first entry is only the first guess.
USB_IDS = {
    (0x2341, 0x0043): ("uno",), (0x2341, 0x0001): ("uno",), (0x2341, 0x0243): ("uno",), (0x2A03, 0x0043): ("uno",),
    (0x2341, 0x0010): ("mega",), (0x2341, 0x0042): ("mega",), (0x2341, 0x0242): ("mega",), (0x2A03, 0x0042): ("mega",), (0x2A03, 0x0010): ("mega",),
    (0x2341, 0x8036): ("leonardo",), (0x2341, 0x0036): ("leonardo",), (0x2A03, 0x8036): ("leonardo",), (0x2341, 0x8037): ("leonardo",), (0x2341, 0x0037): ("leonardo",),
    (0x2A03, 0x8037): ("leonardo",), (0x1B4F, 0x9205): ("leonardo",), (0x1B4F, 0x9206): ("leonardo",),
    (0x2E8A, 0x000A): ("pico",), (0x2E8A, 0xF00A): ("pico",), (0x2E8A, 0x0005): ("pico",), (0x2E8A, 0x000F): ("pico2",), (0x2E8A, 0xF00F): ("pico2",),
    (0x10C4, 0xEA60): ("esp32", "esp8266", "mega"), (0x1A86, 0x55D4): ("esp32", "esp32s3"), (0x1A86, 0x55D3): ("esp32s3", "esp32"), (0x303A, 0x1001): ("esp32s3", "esp32c3"), (0x303A, 0x0002): ("esp32s2",),
    (0x1A86, 0x7523): ("nano", "uno", "mega", "esp32", "esp8266"), (0x1A86, 0x5523): ("nano", "uno", "mega", "esp32", "esp8266"), (0x0403, 0x6001): ("nano", "mega", "esp32"),
}
OTHER_VENDORS = {0x2341, 0x2A03, 0x2E8A, 0x0483, 0x16C0, 0x239A, 0x303A, 0x1B4F}    # Arduino, Raspberry Pi, ST, Teensy, Adafruit, Espressif, SparkFun


def program_of(board: str, case: int, signal: str) -> str:
    """Name of the program in the folder firmware: with motors for one case, or the program that only sends the signals."""
    return f"Case{case}_{signal}" if board in CASE_BOARDS and signal in ("EEG", "EMG") else "Any"


class BoardError(Exception):
    pass


# ----------------------------------------------------------------------------- find the board
def find_boards() -> list:
    """[(port, text, guesses)] of the connected USB boards, best match first."""
    from serial.tools import list_ports
    found = []
    for p in list_ports.comports():
        if p.vid is None:                                            # no USB device: Bluetooth or a port of the mainboard
            continue
        guess = USB_IDS.get((p.vid, p.pid)) or (("other",) if p.vid in OTHER_VENDORS else ())
        found.append((not guess, p.device, p.description or p.device, guess))
    found.sort(key=lambda q: q[:2])
    out = [(dev, text, guess) for _, dev, text, guess in found]
    for item in filter(None, os.environ.get("EEG_EXTRA_PORT", "").split(",")):          # ports that the system does not list, "port" or "port=uno"
        dev, _, kind = item.partition("=")
        if os.path.exists(dev):
            out.append((dev, dev, (kind,) if kind else ()))
    return out + [(d, f"{BOARDS[kind]} (USB drive)", (kind,)) for d, kind in find_drives()]


def find_drives() -> list:
    """[(drive, board)]: a Raspberry Pi Pico that waits for a program shows itself as a USB drive with the file INFO_UF2.TXT."""
    if os.name == "nt":
        import ctypes
        bits = ctypes.windll.kernel32.GetLogicalDrives()
        drives = [f"{chr(65 + i)}:\\" for i in range(26) if bits >> i & 1]
        drives = [d for d in drives if ctypes.windll.kernel32.GetDriveTypeW(d) == 2]          # 2 = removable
    else:
        drives = [str(d) for d in Path("/media").glob("*/*")] + list(filter(None, os.environ.get("EEG_EXTRA_DRIVE", "").split(",")))
    out = []
    for d in drives:
        with contextlib.suppress(OSError):
            info = (Path(d) / "INFO_UF2.TXT").read_text(errors="ignore")
            out.append((d, "pico2" if "RP2350" in info else "pico"))
    return out


def is_drive(port) -> bool:
    return bool(port) and (Path(port) / "INFO_UF2.TXT").exists()


# ----------------------------------------------------------------------------- read the board
class BoardLink(threading.Thread):
    """Reads the lines of the board. EEG values go to `eeg` in volts at the rate used by the classifier: mean of 5 samples (removes 50 Hz),
    every 7th value. EMG commands go to `emg` as (time_s, mV, command)."""

    FS_EEG, MEAN, EVERY = 250.0, 5, 7
    FS = FS_EEG / EVERY

    def __init__(self, port: str, eeg: deque | None = None, emg: deque | None = None, baud: int = BAUD) -> None:
        super().__init__(daemon=True)
        self.port, self.baud = port, baud
        self.eeg = eeg if eeg is not None else deque(maxlen=20000)
        self.emg = emg if emg is not None else deque(maxlen=20000)
        self.stop_ev = threading.Event()
        self.error = ""
        self.identity: dict = {}
        self.status: dict = {}
        self.messages: deque = deque(maxlen=200)
        self.out: deque = deque()
        self.lines = 0                                               # valid lines so far
        self.t_line = 0.0                                            # time of the last valid line
        self.t_open = 0.0
        self._last: deque = deque(maxlen=self.MEAN)
        self._n = 0

    def send(self, line: str) -> None:
        self.out.append(line)

    def parse(self, line: str) -> None:
        m = re.fullmatch(r"\d+,\s*(-?\d+)", line)
        if m:
            self._last.append(int(m.group(1)) * 0.125e-3)            # ADS1115, gain 1: 0.125 mV per count
            self._n += 1
            if self._n % self.EVERY == 0:
                self.eeg.append(sum(self._last) / len(self._last))
        elif line.startswith("#E,"):
            m = re.fullmatch(r"#E,(-?[\d.]+),(-?[\d.]+)", line)
            if not m:
                return
            self.emg.append((time.monotonic(), float(m.group(1)), float(m.group(2))))
        elif line.startswith("#ID,"):
            c = line.split(",")
            if len(c) != 6 or c[3] not in ("EEG", "EMG", "BOTH") or not c[2].isdigit():
                return
            self.identity = {"board": c[1], "case": int(c[2]), "signal": c[3], "version": c[4], "test": c[5] == "TEST"}
        elif line.startswith("#S,"):
            c = line.split(",")
            n = (len(c) - 6) // 2                                    # number of actuators, 0 = the board only sends signals
            if n < 0 or len(c) != 6 + 2 * n:
                return
            try:
                self.status = {"t": float(c[1]), "mode": c[2], "state": int(c[3]), "conf": float(c[4]), "pos": [float(v) for v in c[5:5 + n]],
                               "force": [float(v) for v in c[5 + n:5 + 2 * n]], "battery": float(c[-1])}
            except ValueError:
                return
        elif line.startswith("#"):
            self.messages.append(line[1:].strip())
        else:
            m = re.search(r"Voltage:\s*([+-]?\d*\.?\d+)", line, re.I)    # text format of older recordings
            if not m:
                return
            self.eeg.append(float(m.group(1)))
        self.lines += 1
        self.t_line = time.monotonic()

    def run(self) -> None:
        try:
            import serial
            ser = serial.Serial(self.port, self.baud, timeout=0.05)
        except Exception as exc:  # noqa: BLE001
            self.error = str(exc)
            return
        try:
            with ser:
                self.t_open = time.monotonic()
                ask, buf = self.t_open + 1.2, b""                        # a board that is starting now is not disturbed
                while not self.stop_ev.is_set():
                    now = time.monotonic()
                    if not self.identity and now >= ask and now < self.t_open + 12:      # an Arduino restarts when the port opens: ask again
                        ask = now + 1.5
                        ser.write(b"id\n")
                    while self.out:
                        ser.write((self.out.popleft() + "\n").encode())
                    buf += ser.read(ser.in_waiting or 1)
                    *lines, buf = buf.split(b"\n")
                    for q in lines:
                        self.parse(q.decode(errors="ignore").strip())
        except Exception as exc:  # noqa: BLE001
            self.error = str(exc)

    def close(self) -> None:
        self.stop_ev.set()
        if self.is_alive():
            self.join(1.0)


# ----------------------------------------------------------------------------- install the program: Arduino
def read_hex(path) -> bytes:
    """Intel HEX file -> flash image."""
    data, base = bytearray(), 0
    for line in Path(path).read_text().split():
        b = bytes.fromhex(line[1:])
        if sum(b) & 0xFF:
            raise BoardError(f"damaged file {Path(path).name}")
        n, addr, kind = b[0], b[1] << 8 | b[2], b[3]
        if kind == 0:
            a = base + addr
            if len(data) < a + n:
                data.extend(b"\xff" * (a + n - len(data)))
            data[a:a + n] = b[4:4 + n]
        elif kind == 2:
            base = (b[4] << 8 | b[5]) << 4
        elif kind == 4:
            base = (b[4] << 8 | b[5]) << 16
    return bytes(data)


def _restart(ser) -> None:
    """The DTR line is wired to RESET on every Arduino with a USB chip."""
    with contextlib.suppress(OSError):
        ser.dtr = ser.rts = False
        time.sleep(0.25)
        ser.dtr = ser.rts = True
    time.sleep(0.05)
    ser.reset_input_buffer()


class _Stk500v1:
    """Bootloader of the Uno and the Nano (ATmega328P)."""

    PAGE, SIGNATURE = 128, b"\x1e\x95\x0f"

    def __init__(self, ser):
        self.ser = ser

    def cmd(self, body: bytes, n: int = 0) -> bytes:
        self.ser.write(body + b"\x20")
        r = self.ser.read(n + 2)
        if len(r) != n + 2 or r[0] != 0x14 or r[-1] != 0x10:
            raise BoardError("no answer from the bootloader")
        return r[1:-1]

    def connect(self) -> None:
        self.ser.timeout = 0.2
        for _ in range(8):
            self.ser.reset_input_buffer()
            with contextlib.suppress(BoardError):
                self.cmd(b"\x30")
                self.ser.timeout = 1.0
                time.sleep(0.05)
                self.ser.reset_input_buffer()
                return
        raise BoardError("no bootloader found")

    def signature(self) -> bytes:
        return self.cmd(b"\x75", 3)

    def _address(self, a: int) -> None:
        self.cmd(b"\x55" + (a // 2).to_bytes(2, "little"))

    def write(self, a: int, page: bytes) -> None:
        self._address(a)
        self.cmd(b"\x64" + len(page).to_bytes(2, "big") + b"F" + page)

    def read(self, a: int, n: int) -> bytes:
        self._address(a)
        return self.cmd(b"\x74" + n.to_bytes(2, "big") + b"F", n)

    def leave(self) -> None:
        with contextlib.suppress(BoardError):
            self.cmd(b"\x51")


class _Stk500v2:
    """Bootloader of the Mega 2560."""

    PAGE, SIGNATURE = 256, b"\x1e\x98\x01"

    def __init__(self, ser):
        self.ser, self.seq = ser, 0

    def cmd(self, body: bytes) -> bytes:
        self.seq = (self.seq + 1) & 0xFF
        m = bytes((0x1B, self.seq)) + len(body).to_bytes(2, "big") + b"\x0e" + body
        c = 0
        for x in m:
            c ^= x
        self.ser.write(m + bytes((c,)))
        h = self.ser.read(5)
        if len(h) != 5 or h[0] != 0x1B or h[1] != self.seq or h[4] != 0x0E:
            raise BoardError("no answer from the bootloader")
        n = h[2] << 8 | h[3]
        r = self.ser.read(n + 1)
        if len(r) != n + 1 or r[0] != body[0] or r[1] != 0:
            raise BoardError("the bootloader refused a command")
        return r[2:-1]

    def connect(self) -> None:
        self.ser.timeout = 0.25
        for _ in range(8):
            self.ser.reset_input_buffer()
            with contextlib.suppress(BoardError):
                self.cmd(b"\x01")
                self.ser.timeout = 1.5
                return
        raise BoardError("no bootloader found")

    def signature(self) -> bytes:
        return bytes(self.cmd(bytes((0x1B, 4, 0x30, 0, i, 0)))[0] for i in range(3))

    def _address(self, a: int) -> None:
        self.cmd(b"\x06" + (a // 2 | 0x80000000).to_bytes(4, "big"))

    def write(self, a: int, page: bytes) -> None:
        self._address(a)
        self.cmd(b"\x13" + len(page).to_bytes(2, "big") + b"\xc1\x0a\x40\x4c\x20\x00\x00" + page)

    def read(self, a: int, n: int) -> bytes:
        self._address(a)
        return self.cmd(b"\x14" + n.to_bytes(2, "big") + b"\x20")[:n]

    def leave(self) -> None:
        with contextlib.suppress(BoardError):
            self.cmd(b"\x11\x01\x01")


class _Avr109:
    """Bootloader of the Leonardo and the Micro (ATmega32U4)."""

    PAGE, SIGNATURE = 128, b"\x1e\x95\x87"

    def __init__(self, ser):
        self.ser = ser

    def cmd(self, body: bytes, n: int = 1, ok: bytes | None = None) -> bytes:
        self.ser.write(body)
        r = self.ser.read(n)
        if len(r) != n or (ok is not None and r != ok):
            raise BoardError("no answer from the bootloader")
        return r

    def connect(self) -> None:
        self.ser.timeout = 1.0
        self.cmd(b"S", 7, b"CATERIN")
        self.cmd(b"P", ok=b"\r")

    def signature(self) -> bytes:
        return self.cmd(b"s", 3)[::-1]

    def _address(self, a: int) -> None:
        self.cmd(b"A" + (a // 2).to_bytes(2, "big"), ok=b"\r")

    def write(self, a: int, page: bytes) -> None:
        self._address(a)
        self.cmd(b"B" + len(page).to_bytes(2, "big") + b"F" + page, ok=b"\r")

    def read(self, a: int, n: int) -> bytes:
        self._address(a)
        return self.cmd(b"g" + n.to_bytes(2, "big") + b"F", n)

    def leave(self) -> None:
        with contextlib.suppress(BoardError):
            self.cmd(b"L")
            self.cmd(b"E")


def touch_1200(port: str) -> None:
    """Opening the port with 1200 baud asks a Leonardo, a Micro or a Pico to start its bootloader."""
    import serial
    with contextlib.suppress(OSError):
        with serial.Serial(port, 1200) as ser:
            ser.dtr = False


def _install_leonardo(port: str, image: bytes, progress) -> None:
    import serial
    before = {p for p, _, _ in find_boards()}
    touch_1200(port)
    gone, end, boot = False, time.monotonic() + 10, None
    while boot is None and time.monotonic() < end:                   # the bootloader comes back as a new port, or as the same one
        time.sleep(0.15)
        now = {p for p, _, _ in find_boards()}
        gone = gone or port not in now
        boot = next(iter(now - before), None) or (port if port in now and (gone or time.monotonic() > end - 7) else None)
    if boot is None:
        raise BoardError(f"the bootloader of the board did not appear. Press the RESET button twice and install again ({port})")
    time.sleep(0.3)
    with serial.Serial(boot, 57600, timeout=1.0) as ser:
        b = _Avr109(ser)
        b.connect()
        if b.signature() != b.SIGNATURE:
            raise BoardError("another chip")
        _write_pages(b, image, progress)


def _install_uf2(port: str, board: str, file: Path, progress) -> None:
    """Raspberry Pi Pico: the program is copied to its USB drive, then the board starts by itself."""
    drive = port if is_drive(port) else None
    if drive is None:
        touch_1200(port)
        end = time.monotonic() + 8
        while drive is None and time.monotonic() < end:
            time.sleep(0.2)
            drive = next((d for d, kind in find_drives() if kind == board), None)
    if drive is None:
        raise BoardError("the Pico did not open its USB drive. Hold the BOOTSEL button, plug in the cable, then install again")
    data = file.read_bytes()
    with open(Path(drive) / file.name, "wb") as f:
        for i in range(0, len(data), 16384):
            f.write(data[i:i + 16384])
            progress(min(1.0, (i + 16384) / len(data)))
        with contextlib.suppress(OSError):                           # the board restarts as soon as the last block has arrived
            f.flush()
            os.fsync(f.fileno())


AVR_LOADERS = {"uno": ((_Stk500v1, 115200),), "nano": ((_Stk500v1, 115200), (_Stk500v1, 57600)), "mega": ((_Stk500v2, 115200),)}


@contextlib.contextmanager
def _bootloader(port: str, board: str):
    """Restart the board and connect to its bootloader. A Nano can have a new (115200) or an old (57600) one."""
    import serial
    for loader, baud in AVR_LOADERS[board]:
        with serial.Serial(port, baud, timeout=0.3) as ser:
            for _ in range(2):
                _restart(ser)
                b = loader(ser)
                with contextlib.suppress(BoardError):
                    b.connect()
                    if b.signature() != b.SIGNATURE:
                        raise BoardError("another chip")
                    yield b
                    return
    raise BoardError(f"no {BOARDS[board]} answered on {port}. Check the board type, the cable, and that no other program uses the port")


def _install_avr(port: str, board: str, image: bytes, progress) -> None:
    with _bootloader(port, board) as b:
        _write_pages(b, image, progress)


def _write_pages(b, image: bytes, progress) -> None:
    pages = [(a, image[a:a + b.PAGE].ljust(b.PAGE, b"\xff")) for a in range(0, len(image), b.PAGE)]
    for i, (a, page) in enumerate(pages):
        b.write(a, page)
        progress(0.7 * (i + 1) / len(pages))
    for i, (a, page) in enumerate(pages):
        if b.read(a, b.PAGE) != page:
            raise BoardError("the program on the board is not the same as the file. Install it again")
        progress(0.7 + 0.3 * (i + 1) / len(pages))
    b.leave()


# ----------------------------------------------------------------------------- install the program: ESP32
class _Output:
    """Takes the text of esptool and passes the percentage on."""

    encoding = "utf-8"

    def __init__(self, progress):
        self.progress, self.text = progress, ""

    def write(self, s: str) -> int:
        self.text += s
        m = re.findall(r"\((\d+) ?%\)", s)
        if m:
            self.progress(int(m[-1]) / 100)
        return len(s)

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False


def _esptool(port: str, args: list, progress, baud: int = 460800, before: str = "default_reset", chip: str = "esp32") -> str:
    import esptool
    out = _Output(progress)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            esptool.main(["--chip", chip, "--port", port, "--baud", str(baud), "--before", before, "--after", "hard_reset", *args])
    except (Exception, SystemExit) as exc:  # noqa: BLE001
        raise BoardError(f"{exc}" if str(exc) not in ("", "1", "2") else out.text[-300:]) from exc
    return out.text


def _install_esp32(port: str, name: str, progress, before: str = "default_reset", board: str = "esp32") -> None:
    d, (chip, boot) = FIRMWARE_DIR / board, ESP_CHIPS[board]
    files = [("0x0", f"{name}.bin")] if boot is None else [(hex(boot), "bootloader.bin"), ("0x8000", "partitions.bin"), ("0xe000", "boot_app0.bin"), ("0x10000", f"{name}.bin")]
    args = ["write_flash", "--flash_mode", "dio", "--flash_freq", "40m", "--flash_size", "keep" if boot is not None else "detect", *(q for a, f in files for q in (a, str(d / f)))]
    try:
        _esptool(port, args, progress, before=before, chip=chip)
    except BoardError as first:                                      # some cables and USB chips do not work at the high speed
        try:
            _esptool(port, args, progress, BAUD, before, chip)
        except BoardError:
            raise BoardError(f"no {BOARDS[board]} answered on {port}: {first}. Hold the BOOT button of the board while the installation starts") from first


# ----------------------------------------------------------------------------- for the application
def _esp_chip(port: str) -> str | None:
    """Family of an Espressif chip, asked from its bootloader."""
    with contextlib.suppress(BoardError, OSError):
        m = re.search(r"Chip is (ESP[\w-]+)", _esptool(port, ["chip_id"], lambda x: None, BAUD, chip="auto"))
        name = m[1].upper() if m else ""
        return next((k for k in ("esp32s3", "esp32s2", "esp32c3", "esp8266") if name.replace("-", "").startswith(k.upper())), "esp32" if name.startswith(("ESP32-D", "ESP32-U", "ESP32-P", "ESP32-S0")) or name == "ESP32" else None)
    return None


def detect(port: str, guesses=()) -> str | None:
    """Ask the bootloaders which board this is. The program on the board restarts, it is not changed."""
    if len(guesses) == 1 and guesses[0] in ("pico", "pico2", "leonardo"):
        return guesses[0]
    tried = False
    for board in dict.fromkeys((*guesses, "nano", "mega", "esp32")):
        with contextlib.suppress(BoardError, OSError):
            if board in AVR_LOADERS:
                with _bootloader(port, board) as b:
                    old = board == "nano" and b.ser.baudrate == 57600
                    b.leave()
                return "nano" if old else "uno" if board == "nano" and "uno" in guesses else board
            if board in ESP_CHIPS and not tried:
                tried = True
                found = _esp_chip(port)
                if found:
                    return found
    return None


def install(port: str, board: str, case: int, signal: str, progress=lambda x: None) -> None:
    """Write the program of (case, signal) to the board and check it. Raises BoardError with a text for the user."""
    if board not in FIRMWARE_OF:
        raise BoardError("this board gets its program from the Arduino IDE: open Codes/Other_Boards/Any_Board_Signals")
    name, folder = program_of(board, case, signal), FIRMWARE_DIR / FIRMWARE_OF[board]
    try:
        if board in ESP_CHIPS:
            _install_esp32(port, name, progress, board=board)
        elif board in ("pico", "pico2"):
            _install_uf2(port, board, folder / f"{name}.uf2", progress)
        elif board == "leonardo":
            _install_leonardo(port, read_hex(folder / f"{name}.hex"), progress)
        else:
            _install_avr(port, board, read_hex(folder / f"{name}.hex"), progress)
    except OSError as exc:                                           # serial.SerialException is an OSError
        raise BoardError(str(exc)) from exc
