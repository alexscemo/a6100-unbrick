"""Read-only fastboot client for the A6100 stage2 loader (BootROM route).

The only way bytes reach the bulk OUT endpoint is `ReadOnlyLink._send`, which accepts three
command shapes and nothing else: `getvar:<name>`, `oem partition`, and
`fetch:<partition>:0x%08x:0x%08x` for a partition and range from the map stage2 reported.
There is deliberately no write verb in this module.
"""
import re
import time

CHUNK = 0x10000          # stage2 `max-fetch-size`
SLOW_CHUNK_S = 0.5       # 64 KiB at 7 MB/s takes ~9 ms; the 1-bit fallback takes ~5 s
SLOW_BOOT_CHUNK_S = 3.0  # boot areas: stage2 re-inits the card after EVERY chunk (fb.c leave_boot_area), unmeasured here
READ_TIMEOUT_MS = 5000

_GETVAR = re.compile(r'getvar:[A-Za-z0-9:_-]+')
_FETCH = re.compile(r'fetch:([A-Za-z0-9]+):0x([0-9a-f]{8}):0x([0-9a-f]{8})')
_MAPLINE = re.compile(r'(nflasha\w*)\s+start=([0-9a-fA-F]+)\s+size=([0-9a-fA-F]+)\s+dev=([0-9a-fA-F]+)')


class ReadOnlyViolation(Exception):
    """A command outside the allowlist was about to be sent. Nothing was sent."""


class FetchError(Exception):
    pass


class SlowBus(FetchError):
    """A chunk took too long: the eMMC bus is probably not in 8-bit/HS mode."""


class Stopped(Exception):
    pass


def parse_map(text):
    """`oem partition` output (raw or fastboot-CLI formatted) -> {name: (start, size, dev)}."""
    parts = {}
    for m in _MAPLINE.finditer(text):
        parts[m.group(1)] = (int(m.group(2), 16), int(m.group(3), 16), int(m.group(4), 16))
    return parts


class UsbLink:
    """Minimal pyusb wrapper for the stage2 bulk pair (OUT 0x01, IN 0x81)."""

    def __init__(self, dev):
        import usb.control
        import usb.util
        self.dev = dev
        if usb.control.get_configuration(dev) == 0:
            dev.set_configuration(1)
        self.intf = dev.get_active_configuration()[(0, 0)]
        usb.util.claim_interface(dev, self.intf)
        find = usb.util.find_descriptor
        self.ep_out = find(self.intf, custom_match=lambda e: e.bEndpointAddress == 0x01)
        self.ep_in = find(self.intf, custom_match=lambda e: e.bEndpointAddress == 0x81)
        if self.ep_out is None or self.ep_in is None:
            raise ValueError('bulk endpoints 01/81 not found')

    def write(self, data):
        if self.ep_out.write(data, timeout=10000) != len(data):
            raise ValueError('short USB write')

    def read_reply(self, timeout=15000):
        infos = []
        for _ in range(1024):
            raw = bytes(self.ep_in.read(64, timeout=timeout))
            if len(raw) < 4:
                raise ValueError('malformed short reply')
            tag, body = raw[:4], raw[4:]
            if tag == b'INFO':
                infos.append(body.decode('ascii', 'replace'))
                continue
            if tag not in (b'OKAY', b'FAIL', b'DATA'):
                raise ValueError(f'unknown tag {tag!r}')
            return tag, body, infos
        raise ValueError('too many INFO replies')

    def read_data(self, size, timeout=READ_TIMEOUT_MS):
        return bytes(self.ep_in.read(size, timeout=timeout))

    def close(self):
        import usb.util
        try:
            usb.util.release_interface(self.dev, self.intf)
        finally:
            usb.util.dispose_resources(self.dev)


class ReadOnlyLink:
    def __init__(self, link):
        self.link = link
        self.parts = None        # set by oem_partition()
        self.audit = []          # every command that reached the wire

    def _send(self, cmd):
        if not (_GETVAR.fullmatch(cmd) or cmd == 'oem partition' or self._fetch_ok(cmd)):
            raise ReadOnlyViolation(f'refused: {cmd!r}')
        self.audit.append(cmd)
        self.link.write(cmd.encode('ascii'))

    def _fetch_ok(self, cmd):
        m = _FETCH.fullmatch(cmd)
        if not m or not self.parts or m.group(1) not in self.parts:
            return False
        off, size = int(m.group(2), 16), int(m.group(3), 16)
        total = self.parts[m.group(1)][1]
        if not 0 < size <= CHUNK or off + size > total:
            return False
        # The bare whole-device node is only for the 64 KiB table region before nflasha1.
        return m.group(1) != 'nflasha' or (off == 0 and size == CHUNK)

    def audit_summary(self):
        kinds = {'getvar': 0, 'oem partition': 0, 'fetch': 0}
        for c in self.audit:
            kinds['oem partition' if c == 'oem partition' else c.split(':')[0]] += 1
        return ', '.join(f'{k} x{v}' for k, v in kinds.items())

    def getvar(self, name):
        self._send(f'getvar:{name}')
        tag, body, infos = self.link.read_reply()
        if tag != b'OKAY':
            raise FetchError(f'getvar {name}: {tag!r} {body!r}')
        return body.decode('ascii', 'replace')

    def oem_partition(self):
        self._send('oem partition')
        tag, body, infos = self.link.read_reply()
        if tag != b'OKAY':
            raise FetchError(f'oem partition: {tag!r} {body!r}')
        text = '\n'.join(infos)
        self.parts = parse_map(text)
        return text, self.parts

    def fetch_chunk(self, name, off, size):
        self._send(f'fetch:{name}:0x{off:08x}:0x{size:08x}')
        t0 = time.monotonic()
        tag, body, _ = self.link.read_reply()
        if tag != b'DATA':
            raise FetchError(f'fetch {name}+{off:#x}: {tag!r} {body!r}')
        if int(body[:8], 16) != size:
            raise FetchError(f'fetch {name}+{off:#x}: announced {body[:8]!r}, wanted {size:#x}')
        got = bytearray()
        while len(got) < size:
            part = self.link.read_data(size - len(got))
            # A FAIL after DATA (e.g. "read failed") arrives as a short packet.
            if len(part) <= 64 and part[:4] == b'FAIL' and len(got) + len(part) < size:
                raise FetchError(f'fetch {name}+{off:#x}: {part!r}')
            got += part
        tag, body, _ = self.link.read_reply()
        if tag != b'OKAY':
            raise FetchError(f'fetch {name}+{off:#x}: end {tag!r} {body!r}')
        if time.monotonic() - t0 > (SLOW_BOOT_CHUNK_S if name.startswith('nflashaB') else SLOW_CHUNK_S):
            raise SlowBus(f'{name}+{off:#x}: {time.monotonic() - t0:.2f} s for {size:#x} bytes, bus not 8-bit/HS')
        return bytes(got)

    def fetch(self, name, off, size, sink, stop=lambda: False):
        """Read [off, off+size) in 64 KiB commands, passing each chunk to sink(bytes)."""
        end = off + size
        while off < end:
            if stop():
                raise Stopped()
            n = min(CHUNK, end - off)
            sink(self.fetch_chunk(name, off, n))
            off += n
