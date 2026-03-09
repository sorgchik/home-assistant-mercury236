import logging
import socket
import struct
import time
from typing import Dict, ByteString


_LOGGER = logging.getLogger(__name__)

# CRC-16 для протокола Меркурий (по документу merkuriy-sistema-komand)
_CRC16_HI = bytes([
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40, 0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
    0x00, 0xC1, 0x81, 0x40, 0x01, 0xC0, 0x80, 0x41, 0x01, 0xC0, 0x80, 0x41, 0x00, 0xC1, 0x81, 0x40,
])
_CRC16_LO = bytes([
    0x00, 0xC0, 0xC1, 0x01, 0xC3, 0x03, 0x02, 0xC2, 0xC6, 0x06, 0x07, 0xC7, 0x05, 0xC5, 0xC4, 0x04,
    0xCC, 0x0C, 0x0D, 0xCD, 0x0F, 0xCF, 0xCE, 0x0E, 0x0A, 0xCA, 0xCB, 0x0B, 0xC9, 0x09, 0x08, 0xC8,
    0xD8, 0x18, 0x19, 0xD9, 0x1B, 0xDB, 0xDA, 0x1A, 0x1E, 0xDE, 0xDF, 0x1F, 0xDD, 0x1D, 0x1C, 0xDC,
    0x14, 0xD4, 0xD5, 0x15, 0xD7, 0x17, 0x16, 0xD6, 0xD2, 0x12, 0x13, 0xD3, 0x11, 0xD1, 0xD0, 0x10,
    0xF0, 0x30, 0x31, 0xF1, 0x33, 0xF3, 0xF2, 0x32, 0x36, 0xF6, 0xF7, 0x37, 0xF5, 0x35, 0x34, 0xF4,
    0x3C, 0xFC, 0xFD, 0x3D, 0xFF, 0x3F, 0x3E, 0xFE, 0xFA, 0x3A, 0x3B, 0xFB, 0x39, 0xF9, 0xF8, 0x38,
    0x28, 0xE8, 0xE9, 0x29, 0xEB, 0x2B, 0x2A, 0xEA, 0xEE, 0x2E, 0x2F, 0xEF, 0x2D, 0xED, 0xEC, 0x2C,
    0xE4, 0x24, 0x25, 0xE5, 0x27, 0xE7, 0xE6, 0x26, 0x22, 0xE2, 0xE3, 0x23, 0xE1, 0x21, 0x20, 0xE0,
    0xA0, 0x60, 0x61, 0xA1, 0x63, 0xA3, 0xA2, 0x62, 0x66, 0xA6, 0xA7, 0x67, 0xA5, 0x65, 0x64, 0xA4,
    0x6C, 0xAC, 0xAD, 0x6D, 0xAF, 0x6F, 0x6E, 0xAE, 0xAA, 0x6A, 0x6B, 0xAB, 0x69, 0xA9, 0xA8, 0x68,
    0x78, 0xB8, 0xB9, 0x79, 0xBB, 0x7B, 0x7A, 0xBA, 0xBE, 0x7E, 0x7F, 0xBF, 0x7D, 0xBD, 0xBC, 0x7C,
    0xB4, 0x74, 0x75, 0xB5, 0x77, 0xB7, 0xB6, 0x76, 0x72, 0xB2, 0xB3, 0x73, 0xB1, 0x71, 0x70, 0xB0,
    0x50, 0x90, 0x91, 0x51, 0x93, 0x53, 0x52, 0x92, 0x96, 0x56, 0x57, 0x97, 0x55, 0x95, 0x94, 0x54,
    0x9C, 0x5C, 0x5D, 0x9D, 0x5F, 0x9F, 0x9E, 0x5E, 0x5A, 0x9A, 0x9B, 0x5B, 0x99, 0x59, 0x58, 0x98,
    0x88, 0x48, 0x49, 0x89, 0x4B, 0x8B, 0x8A, 0x4A, 0x4E, 0x8E, 0x8F, 0x4F, 0x8D, 0x4D, 0x4C, 0x8C,
    0x44, 0x84, 0x85, 0x45, 0x87, 0x47, 0x46, 0x86, 0x82, 0x42, 0x43, 0x83, 0x41, 0x81, 0x80, 0x40,
])


def _crc16_mercury(data: ByteString) -> int:
    """CRC-16 по документу Меркурий."""
    crc = 0xFFFF
    for b in data:
        lo = crc & 0xFF
        hi = (crc >> 8) & 0xFF
        i = hi ^ (b & 0xFF)
        hi = lo ^ _CRC16_HI[i]
        lo = _CRC16_LO[i]
        crc = (hi << 8) | lo
    return crc


def _build_energy_05_cmd(addr: int, array: int, month: int, tariff: int) -> bytearray:
    """
    Команда 05h: чтение A+, A-, R+, R- по массивам регистров учтенной энергии.

    array: номер массива (0h — от сброса, 1h — за текущий год, ...).
    month: младший полубайт байта массива; для массива 0h (от сброса) не используется и может быть 0.
    tariff: 0 — сумма тарифов, 1 — тариф 1, 2 — тариф 2, 3 — тариф 3, 4 — тариф 4.
    """
    third = ((array & 0x0F) << 4) | (month & 0x0F)
    body = bytes([addr & 0xFF, 0x05, third, tariff & 0xFF])
    crc = _crc16_mercury(body)
    return bytearray(body + bytes([crc >> 8, crc & 0xFF]))


class Mercury236:
    """
    Mercury 236 driver for Home Assistant
    TCP via Ethernet–RS485 (Elfin)
    RS-485: 9600,8,2,None
    """

    def __init__(self, host: str, port: int = 8899, timeout: float = 1.0):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock: socket.socket | None = None

        self._energy_act = 0.0
        self._energy_react = 0.0
        # По тарифам (день/ночь) – заполняются при разборе соответствующих ответов счётчика
        self._energy_day = 0.0
        self._energy_night = 0.0

        self._pwr_aL1 = 0.0
        self._pwr_aL2 = 0.0
        self._pwr_aL3 = 0.0

        self._voltageL1 = 0.0
        self._voltageL2 = 0.0
        self._voltageL3 = 0.0

        self._currentL1 = 0.0
        self._currentL2 = 0.0
        self._currentL3 = 0.0

        self._cosf = 0.0

        self._addr = 0x00  # сетевой адрес счётчика (0 по умолчанию)
        self.req: Dict[str, ByteString] = {
            "ID": bytearray(b"\x00\x08\x05\xb6\x03"),
            "Admin": bytearray(b"\x00\x01\x02\x02\x02\x02\x02\x02\x02\xb0\x07"),
            "Energy": bytearray(b"\x00\x05\x00\x00\x10%"),
            "VoltageL1": bytearray(b"\x00\x08\x11\x11M\xba"),
            "VoltageL2": bytearray(b"\x00\x08\x11\x12\r\xbb"),
            "VoltageL3": bytearray(b"\x00\x08\x11\x13\xcc{"),
            "PowerActiveL1": bytearray(b"\x00\x08\x11\x01Lv"),
            "PowerActiveL2": bytearray(b"\x00\x08\x11\x02\x0cw"),
            "PowerActiveL3": bytearray(b"\x00\x08\x11\x03\xcd\xb7"),
            "CurrentL1": bytearray(b"\x00\x08\x11!M\xae"),
            "CurrentL2": bytearray(b'\x00\x08\x11"\r\xaf'),
            "CurrentL3": bytearray(b"\x00\x08\x11#\xcco"),
            "CosF": bytearray(b"\x00\x08\x160\x8f\x92"),
        }

    # ---------------- connection ----------------

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect((self.host, self.port))

    def close(self):
        if self.sock:
            self.sock.close()
            self.sock = None

    # ---------------- low-level ----------------

    def _send(self, cmd: ByteString) -> bytearray:
        if not self.sock:
            self.connect()
        self.sock.sendall(cmd)
        time.sleep(0.1)
        return bytearray(self.sock.recv(4096))

    # ---------------- update ----------------
    def update(self):
        """
        Poll all required values from the meter.
        Call this from Home Assistant update cycle.
        """
        try:
            for param, cmd in self.req.items():
                payload = self._send(cmd)
                if not payload:
                    continue

                if param == "Energy" and len(payload) >= 13:
                    a = payload[1:5]
                    a[0], a[1], a[2], a[3] = a[1], a[0], a[3], a[2]
                    self._energy_act = struct.unpack(">I", a)[0] / 1000

                    r = payload[9:13]
                    r[0], r[1], r[2], r[3] = r[1], r[0], r[3], r[2]
                    self._energy_react = struct.unpack(">I", r)[0]

                elif "Voltage" in param:
                    val = struct.unpack("<h", payload[2:4])[0] / 100
                    if param == "VoltageL1":
                        self._voltageL1 = val
                    elif param == "VoltageL2":
                        self._voltageL2 = val
                    elif param == "VoltageL3":
                        self._voltageL3 = val

                elif "Current" in param:
                    val = struct.unpack("<h", payload[2:4])[0] / 1000
                    if param == "CurrentL1":
                        self._currentL1 = val
                    elif param == "CurrentL2":
                        self._currentL2 = val
                    elif param == "CurrentL3":
                        self._currentL3 = val

                elif "PowerActive" in param:
                    raw = struct.unpack("<h", payload[2:4])[0]
                    value = raw / 100
                    if param == "PowerActiveL1":
                        self._pwr_aL1 = value
                    elif param == "PowerActiveL2":
                        self._pwr_aL2 = value
                    elif param == "PowerActiveL3":
                        self._pwr_aL3 = value

                elif param == "CosF":
                    b = payload[1:4]
                    self._cosf = (((b[0] & 0x3F) << 16) | (b[2] << 8) | b[1]) / 1000

            # Энергия по тарифам через 05h: массив 0h «от сброса», тарифы 1 и 2.
            # Ошибки при этих дополнительных запросах не должны ломать подключение.
            try:
                for tariff_num in (1, 2):
                    cmd = _build_energy_05_cmd(self._addr, array=0x0, month=0x0, tariff=tariff_num)
                    _LOGGER.debug("Mercury 236: send 05h for tariff %s, cmd=%s", tariff_num, cmd.hex(" "))
                    payload = self._send(cmd)
                    if not payload:
                        _LOGGER.debug("Mercury 236: empty 05h response for tariff %s", tariff_num)
                        continue
                    _LOGGER.debug("Mercury 236: 05h response for tariff %s: %s", tariff_num, payload.hex(" "))

                    # Формат как у общей энергии: используем те же смещения, что и для "Energy".
                    if len(payload) < 5:
                        continue
                    a = bytearray(payload[1:5])
                    a[0], a[1], a[2], a[3] = a[1], a[0], a[3], a[2]
                    val = struct.unpack(">I", a)[0] / 1000.0

                    if tariff_num == 1:
                        self._energy_day = val
                    else:
                        self._energy_night = val
            except Exception as err:
                # Если счётчик отвечает ошибкой/таймаутом по 05h для тарифов,
                # просто логируем и продолжаем работу.
                _LOGGER.debug("Mercury 236: 05h tariff read failed: %s", err)

        finally:
            self.close()

    # ---------------- properties (normalized) ----------------

    @property
    def energy_active(self) -> float:
        return self._energy_act

    @property
    def energy_reactive(self) -> float:
        return self._energy_react

    @property
    def energy_day(self) -> float:
        """Активная энергия по дневному тарифу."""
        return self._energy_day

    @property
    def energy_night(self) -> float:
        """Активная энергия по ночному тарифу."""
        return self._energy_night

    @property
    def voltage_l1(self) -> float:
        return self._voltageL1

    @property
    def voltage_l2(self) -> float:
        return self._voltageL2

    @property
    def voltage_l3(self) -> float:
        return self._voltageL3

    @property
    def current_l1(self) -> float:
        return self._currentL1

    @property
    def current_l2(self) -> float:
        return self._currentL2

    @property
    def current_l3(self) -> float:
        return self._currentL3

    @property
    def power_active_l1(self) -> float:
        return abs(self._pwr_aL1)

    @property
    def power_active_l2(self) -> float:
        return abs(self._pwr_aL2)

    @property
    def power_active_l3(self) -> float:
        return abs(self._pwr_aL3)

    @property
    def power_active_total(self) -> float:
        return (
            abs(self._pwr_aL1)
            + abs(self._pwr_aL2)
            + abs(self._pwr_aL3)
        )

    @property
    def cos_phi(self) -> float:
        return self._cosf
