import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'fwdump'))

import fbread  # noqa: E402
import session  # noqa: E402

MAP_TEXT = """\
nflashaB0 start=00000000 size=00400000 dev=00000001
nflasha1 start=00010000 size=007f0000 dev=00000000
nflasha2 start=00800000 size=01400000 dev=00000000
nflasha start=00000000 size=50a00000 dev=00000000
"""


class FakeStage2:
    """Stands in for UsbLink: serves getvar / oem partition / fetch from generated data."""

    def __init__(self, fail_at=None, short=False, slow=False, map_text=MAP_TEXT):
        self.sent, self.queue = [], []
        self.fail_at, self.short, self.slow, self.map_text = fail_at, short, slow, map_text

    def write(self, payload):
        cmd = payload.decode()
        self.sent.append(cmd)
        if cmd == 'oem partition':
            self.queue = [('reply', b'INFO' + line.encode()) for line in self.map_text.splitlines()]
            self.queue.append(('reply', b'OKAY'))
        elif cmd.startswith('getvar:partition-size:'):
            size = fbread.parse_map(self.map_text)[cmd.split(':')[2]][1]
            self.queue = [('reply', b'OKAY' + b'0x%08x' % size)]
        elif cmd.startswith('getvar:'):
            self.queue = [('reply', b'OKAY' + b'ZVE10-stage2')]
        elif cmd.startswith('fetch:'):
            _, name, off, size = cmd.split(':')
            off, size = int(off, 16), int(size, 16)
            self.queue = [('reply', b'DATA%08x' % size)]
            if self.fail_at == off:
                self.queue.append(('data', b'FAILread failed'))
                return
            blob = bytes((off + i) & 0xFF for i in range(size))
            step = 4096 if self.short else size
            self.queue += [('data', blob[i:i + step]) for i in range(0, size, step)]
            self.queue.append(('reply', b'OKAY'))

    def read_reply(self, timeout=0):
        kind, raw = self.queue.pop(0)
        assert kind == 'reply'
        infos = []
        while raw[:4] == b'INFO':
            infos.append(raw[4:].decode())
            kind, raw = self.queue.pop(0)
        return raw[:4], raw[4:], infos

    def read_data(self, size, timeout=0):
        kind, raw = self.queue.pop(0)
        assert kind == 'data'
        if self.slow:       # inside the timed window of fetch_chunk
            time.sleep(fbread.SLOW_CHUNK_S + 0.1)
        return raw


def link(**kw):
    fake = FakeStage2(**kw)
    ro = fbread.ReadOnlyLink(fake)
    ro.oem_partition()
    return fake, ro


def test_map_parsed():
    _, ro = link()
    assert ro.parts['nflasha1'] == (0x10000, 0x7f0000, 0)


@pytest.mark.parametrize('cmd', [
    'flash:nflasha15', 'erase:nflasha15', 'download:00001000', 'oem call', 'reboot',
    'fetch:nflasha99:0x00000000:0x00001000',            # not in map
    'fetch:nflasha1:0x007f0000:0x00000001',             # past the end
    'fetch:nflasha1:0x00000000:0x00020000',             # bigger than a chunk
    'fetch:nflasha:0x00010000:0x00010000',              # whole-device node beyond the table region
    'getvar:x; flash:y', 'oem partition ',
])
def test_forbidden_commands_never_reach_the_wire(cmd):
    fake, ro = link()
    before = list(fake.sent)
    with pytest.raises(fbread.ReadOnlyViolation):
        ro._send(cmd)
    assert fake.sent == before


def test_fetch_chunked_with_short_reads():
    fake, ro = link(short=True)
    out = bytearray()
    ro.fetch('nflasha2', 0, 0x30000 + 512, out.extend)
    assert len(out) == 0x30200 and out[0x10001] == 0x01
    assert all(c.startswith('fetch:nflasha2:0x') for c in fake.sent[1:])
    assert ro.audit_summary() == 'getvar x0, oem partition x1, fetch x4'


def test_fail_mid_fetch_is_an_error():
    _, ro = link(fail_at=0x10000)
    with pytest.raises(fbread.FetchError):
        ro.fetch('nflasha2', 0, 0x20000, lambda b: None)


def test_slow_chunk_aborts():
    _, ro = link(slow=True)
    with pytest.raises(fbread.SlowBus):
        ro.fetch('nflasha1', 0, 0x1000, lambda b: None)


def test_stop_between_chunks():
    _, ro = link()
    n = []
    with pytest.raises(fbread.Stopped):
        ro.fetch('nflasha2', 0, 0x30000, n.append, stop=lambda: len(n) == 1)
    assert len(n) == 1


def test_map_comparison_and_contiguity():
    a = fbread.parse_map(MAP_TEXT)
    assert session.same_map(a, dict(a)) == []
    b = dict(a)
    b['nflasha2'] = (0x800000, 0x1400001, 0)
    assert session.same_map(a, b) and session.same_map(a, {}) != []
    assert session.contiguous(a)
    a['nflasha2'] = (0x900000, 0x1400000, 0)
    assert not session.contiguous(a)


def test_planner_budget():
    assert session.fits(70, 300e6, 7.2e6) is True       # ~52 s + margin
    assert session.fits(70, 1.3e9, 7.2e6) is False      # a whole dump pass does not fit one window


def test_pairing_is_per_epoch(tmp_path):
    m = session.Manifest(tmp_path / 'manifest.json')
    m.add_pass('nflasha1', 1, 1, 10, 'aa', 'm1', 1)
    assert m.status('nflasha1') == 'PENDING'
    m.add_pass('nflasha1', 2, 2, 10, 'aa', 'm1', 1)     # different epoch: not a pair
    assert m.status('nflasha1') == 'PENDING'
    assert m.next_work(['nflasha1'], 2) == [('nflasha1', 2)]
    m.add_pass('nflasha1', 2, 2, 10, 'aa', 'm1', 1)
    assert m.status('nflasha1') == 'VERIFIED'
    m.add_pass('nflasha2', 1, 1, 10, 'aa', 'm', 1)
    m.add_pass('nflasha2', 1, 1, 10, 'bb', 'm', 1)
    assert m.status('nflasha2') == 'FLAKY'
    assert session.Manifest(tmp_path / 'manifest.json').status('nflasha1') == 'VERIFIED'


def test_dump_dir_guard(tmp_path):
    with pytest.raises(ValueError):
        session.guard_dump_dir(ROOT / 'restore' / 'x', ROOT)
    assert session.guard_dump_dir(tmp_path, ROOT)


def test_sources_have_no_write_verbs():
    files = list((ROOT / 'tools' / 'fwdump').glob('*.py'))
    assert files and session.check_sources(files) == []


def test_getvar_accepts_mixed_case_partition_names():
    fake, ro = link()
    ro._send('getvar:partition-size:nflashaB0')          # was refused: uppercase B
    assert fake.sent[-1] == 'getvar:partition-size:nflashaB0'


def test_boot_areas_are_scheduled_last(tmp_path):
    m = session.Manifest(tmp_path / 'm.json')
    names = ['nflashaB0', 'nflasha1', 'nflasha2']
    m.add_pass('nflasha1', 1, 1, 1, 'a', 'a', 1)
    work = m.next_work(names, 1)
    assert work[-1] == ('nflashaB0', 1) and ('nflasha1', 2) in work[:-1]


def test_vendored_stage_binaries_match_pins():
    import hashlib
    import app
    for name, pin in app.PINNED.items():
        assert hashlib.sha256((app.VENDOR / 'prebuilt' / name).read_bytes()).hexdigest() == pin


# ---- review fixes: STOP, FLAKY resolution, pump resilience, fetch_one, resume ----------------

def _runner(tmp_path):
    import queue as q
    import app
    r = app.Runner(q.Queue(), None, {'booted': False, 'boot': False, 'probe': False})
    r.dump_dir, r.session_no, r.epoch = tmp_path, 1, 1
    r.manifest = session.Manifest(tmp_path / 'manifest.json')
    return r, app


def test_wait_returns_click_timeout_none_and_stop_aborts(tmp_path):
    r, app = _runner(tmp_path)
    import threading
    threading.Timer(0.3, r.clicks.put, ['ready']).start()   # wait() drops clicks queued before it starts
    assert r.wait(['ready'], timeout=3) == 'ready'
    assert r.wait(['ready'], timeout=0.3) is None            # timeout is not a click
    r.stop_ev.set()
    with pytest.raises(app.Abort):                            # STOP must never fall through to the next step
        r.wait(['ready'])


def test_flaky_partition_gets_a_third_read_and_resolves(tmp_path):
    m = session.Manifest(tmp_path / 'm.json')
    m.add_pass('p', 1, 1, 1, 'a', 'm', 1)
    m.add_pass('p', 1, 1, 1, 'b', 'm', 1)
    assert m.status('p') == 'FLAKY' and m.next_work(['p'], 1) == [('p', 3)]
    m.add_pass('p', 1, 1, 1, 'a', 'm', 1)                     # third read matches the first
    assert m.status('p') == 'VERIFIED' and m.settled('p') and m.next_work(['p'], 1) == []


def test_three_different_reads_are_unstable_and_settled(tmp_path):
    m = session.Manifest(tmp_path / 'm.json')
    for h in 'abc':
        m.add_pass('p', 1, 1, 1, h, 'm', 1)
    assert m.status('p') == 'UNSTABLE' and m.settled('p') and m.next_work(['p'], 1) == []


def test_resume_state_survives_reload(tmp_path):
    m = session.Manifest(tmp_path / 'm.json')
    m.data['sessions'].append({'session': 2})
    m.add_pass('p', 3, 1, 1, 'a', 'm', 1)
    assert session.Manifest(tmp_path / 'm.json').last_session() == 3


def test_fetch_one_two_passes_verify_and_keep_one_readonly_image(tmp_path):
    r, app = _runner(tmp_path)
    _, ro = link()
    for pass_no in (1, 2):
        assert r.fetch_one(ro, app.HEAD, 'nflasha', 0x10000, pass_no)
    assert r.manifest.status(app.HEAD) == 'VERIFIED'
    assert sorted(p.name for p in tmp_path.glob('nflasha_head*')) == ['nflasha_head.img']
    assert (tmp_path / 'nflasha_head.img').stat().st_size == 0x10000


def test_failed_fetch_aborts_the_session(tmp_path):
    r, app = _runner(tmp_path)
    _, ro = link(fail_at=0)
    with pytest.raises(app.Abort):
        r.fetch_one(ro, app.HEAD, 'nflasha', 0x10000, 1)


def test_pump_survives_a_failing_handler():
    import argparse
    import app
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('no display')
    try:
        a = app.App(root, argparse.Namespace(dumps='x', resume=None), startup_check=False)
        a.q.put(('rows', [('p', 1)]))
        a.q.put(('progress', 'p', 3, 0.5))                    # third bar must exist now
        a.q.put(('nope',))                                    # unknown message kind
        a.pump()
        a.q.put(('log', 'still alive'))
        a.pump()
        assert 'still alive' in a.log.get('1.0', 'end') and 'nope' in a.log.get('1.0', 'end')
    finally:
        root.destroy()


# ---- second review round -------------------------------------------------------------------

def test_late_battery_pull_starts_a_new_epoch(tmp_path):
    import threading
    import time
    r, _ = _runner(tmp_path)
    r.t0 = time.monotonic() - 300                              # stage1 reset clock (~240 s) already passed
    threading.Timer(0.3, r.clicks.put, ['battery_pulled']).start()
    r.end_prompt()
    assert r.epoch == 2


def test_stop_message_tells_operator_about_the_battery(tmp_path):
    r, app = _runner(tmp_path)
    r.stop_ev.set()
    with pytest.raises(app.Abort, match='Pull the battery'):
        r.wait(['ready'])


def test_foreign_json_manifest_and_epoch_persisted_per_pass(tmp_path):
    (tmp_path / 'm.json').write_text('{"hello": 1}')
    m = session.Manifest(tmp_path / 'm.json')
    assert m.last_session() == 0
    m.add_pass('p', 1, 4, 1, 'a', 'm', 1)
    assert session.Manifest(tmp_path / 'm.json').data['epoch'] == 4


# ---- third review round ---------------------------------------------------------------------

def test_fetch_one_survives_a_zero_length_timer_reading(tmp_path, monkeypatch):
    r, app = _runner(tmp_path)
    _, ro = link()
    monkeypatch.setattr(app.time, 'monotonic', lambda: 100.0)   # coarse timer: start == end
    assert r.fetch_one(ro, app.HEAD, 'nflasha', 0x10000, 1) > 0


def test_nearest_existing_parent(tmp_path):
    assert session.nearest_existing(tmp_path / 'a' / 'b') == tmp_path.resolve()


def test_requirements_are_pinned():
    lines = (ROOT / 'tools' / 'fwdump' / 'requirements.txt').read_text().split()
    assert lines and all('==' in line for line in lines)


# ---- advisor round: read_phase end to end, boot-area check, libusb env ------------------------

SMALL_MAP = """\
nflashaB0 start=00000000 size=00020000 dev=00000001
nflasha1 start=00010000 size=00020000 dev=00000000
nflasha2 start=00030000 size=00020000 dev=00000000
nflasha start=00000000 size=00050000 dev=00000000
"""


def _phase_runner(tmp_path, boot=False):
    import time
    r, app = _runner(tmp_path)
    r.opts['boot'] = boot
    r.ref_map = fbread.parse_map(SMALL_MAP)
    r.t0 = time.monotonic()
    r.audit = []
    return r, app, fbread.ReadOnlyLink(FakeStage2(map_text=SMALL_MAP))


def test_read_phase_end_to_end_two_sessions_verify_everything(tmp_path):
    pytest.importorskip('usb.core')                           # read_phase imports pyusb for its error type
    r, app, ro = _phase_runner(tmp_path)
    assert r.read_phase(ro) == 'complete'                     # first pass of everything
    names = r.fetch_names()
    assert names == [app.HEAD, 'nflasha1', 'nflasha2']
    assert [r.manifest.status(n) for n in names] == ['PENDING'] * 3
    assert r.read_phase(ro) == 'complete'                     # second pass, same epoch
    assert [r.manifest.status(n) for n in names] == ['VERIFIED'] * 3
    r.write_outputs('complete')
    sums = (tmp_path / 'SHA256SUMS').read_text().splitlines()
    assert sorted(line.split('*')[1] for line in sums) == sorted(f'{n}.img' for n in names)
    assert all(c.split(':')[0] in ('getvar', 'oem partition', 'fetch') for c in ro.audit)


def test_boot_area_read_checks_the_user_area_head(tmp_path):
    pytest.importorskip('usb.core')
    import hashlib
    r, app, ro = _phase_runner(tmp_path, boot=True)
    ro.oem_partition()
    head = bytes(i & 0xFF for i in range(0x10000))            # what the fake serves for nflasha at offset 0
    r.manifest.add_pass(app.HEAD, 1, 1, 0x10000, hashlib.sha256(head).hexdigest(), 'm', 1)
    r.fetch_one(ro, 'nflashaB0', 'nflashaB0', 0x20000, 1)     # head matches: no abort
    r.manifest.passes(app.HEAD)[-1]['sha256'] = 'deadbeef'    # simulate a card stuck on the boot area
    with pytest.raises(app.Abort, match='user-area head changed'):
        r.fetch_one(ro, 'nflashaB0', 'nflashaB0', 0x20000, 2)


def test_child_env_puts_libusb_first_on_path():
    pytest.importorskip('libusb_package')
    import app
    env = app.Runner.child_env()
    assert env and env['PATH'].split(';' if ';' in env['PATH'] else ':')[0].lower().endswith('libusb_package')


# ---- driver / pip buttons -------------------------------------------------------------------

def _tk_app():
    import argparse
    import tkinter as tk
    import app
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('no display')
    return root, app.App(root, argparse.Namespace(dumps='x', resume=None), startup_check=False), app


def _pump_until(root, a, cond, seconds=10):
    import time
    end = time.time() + seconds
    while not cond() and time.time() < end:
        root.update()
        a.pump()
        time.sleep(0.05)


def test_run_tool_streams_output_and_reenables_the_button():
    root, a, app = _tk_app()
    try:
        a.run_tool(a.install_btn, 'echo', [sys.executable, '-c', 'print("hello from tool")'], 'all good')
        assert str(a.install_btn['state']) == 'disabled'
        _pump_until(root, a, lambda: str(a.install_btn['state']) == 'normal')
        assert 'hello from tool' in a.log.get('1.0', 'end') and a.banner.cget('text') == 'all good'
    finally:
        root.destroy()


def test_driver_state_parses_powershell_output():
    import app

    class Out:
        def __init__(self, stdout):
            self.stdout = stdout

    assert app.driver_state(lambda *a, **k: Out('PRESENT:WINUSB\r\n')) == (True, 'WINUSB')
    assert app.driver_state(lambda *a, **k: Out('PRESENT:\r\n')) == (True, None)     # present, no driver service
    assert app.driver_state(lambda *a, **k: Out('')) == (False, None)                  # not plugged in

    def boom(*a, **k):
        raise OSError('no powershell')
    assert app.driver_state(boom) == (False, None)


def test_driver_problem_only_when_present_with_an_unusable_driver():
    import app
    assert app.driver_problem(False, None) is None                 # absent: keep waiting for the cable
    assert app.driver_problem(True, 'WinUSB') is None
    assert app.driver_problem(True, 'libusbK') is None
    msg = app.driver_problem(True, 'usbccgp')
    assert 'usbccgp' in msg and 'Install USB driver' in msg
    assert 'none' in app.driver_problem(True, None)


# ---- startup requirements check -------------------------------------------------------------

def test_missing_requirements_lists_only_what_is_not_installed(tmp_path):
    import importlib.metadata as md
    import app
    req = tmp_path / 'requirements.txt'
    req.write_text('pyserial==3.5\npyusb==1.3.1\n# comment\nlibusb-package==1.0.30.1\n')

    def fake_version(name):
        if name == 'pyusb':
            raise md.PackageNotFoundError(name)
        return '0'
    assert app.missing_requirements(req, fake_version) == ['pyusb']
    assert app.missing_requirements(req, lambda name: '9.9') == []                # any version counts


def test_startup_check_is_silent_when_installed_and_prompts_when_missing(monkeypatch):
    root, a, app = _tk_app()
    try:
        asked = []
        monkeypatch.setattr(app.messagebox, 'askyesno', lambda *x, **k: asked.append(x) or False)
        monkeypatch.setattr(app, 'missing_requirements', lambda req: [])
        a.check_requirements()
        assert asked == []                                                         # nothing to do, no prompt
        monkeypatch.setattr(app, 'missing_requirements', lambda req: ['pyusb'])
        a.check_requirements()
        assert len(asked) == 1 and 'pyusb' in asked[0][1]
        assert 'Install requirements' in a.banner.cget('text')                     # declined: told what to press
        installs = []
        monkeypatch.setattr(app.messagebox, 'askyesno', lambda *x, **k: True)
        monkeypatch.setattr(a, 'install_requirements', lambda: installs.append(1))
        a.check_requirements()
        assert installs == [1]                                                     # accepted: installs
    finally:
        root.destroy()


# ---- driver pause and app.log ---------------------------------------------------------------

def test_pause_for_driver_waits_for_the_button_and_gives_up_when_the_clock_is_out(tmp_path):
    import threading
    import time
    r, app = _runner(tmp_path)
    r.t0 = time.monotonic() - 30                                   # plenty of stage1 time left
    threading.Timer(0.3, r.clicks.put, ['driver_done']).start()
    r.pause_for_driver('no driver')                                # returns after the click
    r.t0 = time.monotonic() - 230                                  # < 20 s left: no point waiting
    with pytest.raises(app.Abort, match='clock has run out'):
        r.pause_for_driver('no driver')


def test_app_log_keeps_what_was_logged_before_and_after_the_file_opens(tmp_path):
    r, app = _runner(tmp_path)
    r.log('before the dump folder exists')
    r.open_logfile(tmp_path / 'app.log')
    r.banner('STOPPED: something')
    r.state('FETCH')
    r.logfile.close()
    text = (tmp_path / 'app.log').read_text()
    assert 'before the dump folder exists' in text and '[banner] STOPPED: something' in text and '[state] FETCH' in text


# ---- in-app USB driver and the T0 clock -----------------------------------------------------

def test_inf_targets_only_the_fastboot_id_with_the_inbox_winusb():
    import usbdriver
    inf = usbdriver.inf_text()
    assert r'USB\VID_18D1&PID_4EE0' in inf and inf.count(r'USB\VID_') == 1          # exactly one hardware id
    assert 'Include = winusb.inf' in inf and 'Needs = WINUSB.NT' in inf
    assert usbdriver.USB_DEVICE_CLASS in inf and 'CatalogFile = a6100_winusb.cat' in inf
    assert 'AddService' not in inf and '.sys' not in inf                               # no driver binary of ours


def test_install_script_drops_the_private_key_before_trusting_the_cert_and_parses():
    import subprocess
    import usbdriver
    ps = usbdriver.INSTALL_PS1
    assert ps.index(r'Remove-Item "Cert:\CurrentUser\My') < ps.index('Import-Certificate')
    check = ("$e=$null; [void][System.Management.Automation.Language.Parser]::ParseInput($env:PS_TEXT,[ref]$null,[ref]$e); "
             "exit $e.Count")
    import os
    for script in (usbdriver.INSTALL_PS1, usbdriver.UNINSTALL_PS1):
        try:
            rc = subprocess.run(['powershell', '-NoProfile', '-Command', check], env=dict(os.environ, PS_TEXT=script)).returncode
        except OSError:
            pytest.skip('no powershell')
        assert rc == 0                                                                  # no PowerShell syntax errors


def test_is_staged_looks_in_the_driver_store(tmp_path, monkeypatch):
    import usbdriver
    monkeypatch.setenv('SystemRoot', str(tmp_path))
    assert usbdriver.is_staged() is False
    (tmp_path / 'System32' / 'DriverStore' / 'FileRepository' / 'a6100_winusb.inf_amd64_abc').mkdir(parents=True)
    assert usbdriver.is_staged() is True


def test_finishing_a_session_stops_the_t0_clock():
    import time
    root, a, app = _tk_app()
    try:
        a.q.put(('t0', time.monotonic() - 50))
        a.pump()
        assert a.t0 is not None
        a.q.put(('finished',))
        a.pump()
        assert a.t0 is None and 'stopped' in a.clock.cget('text') and a.budget['value'] == 0
    finally:
        root.destroy()


def test_driver_prompt_only_when_the_package_is_missing(monkeypatch):
    root, a, app = _tk_app()
    try:
        asked, installs = [], []
        monkeypatch.setattr(app.messagebox, 'askyesno', lambda *x, **k: asked.append(x) or True)
        monkeypatch.setattr(a, 'install_usb_driver', lambda: installs.append(1))
        monkeypatch.setattr(app.usbdriver, 'is_staged', lambda: True)
        a.check_driver()
        assert asked == [] and installs == []
        monkeypatch.setattr(app.usbdriver, 'is_staged', lambda: False)
        a.check_driver()
        assert len(asked) == 1 and installs == [1]
    finally:
        root.destroy()


# ---- boot-area safety review fixes ----------------------------------------------------------

def test_boot_area_chunks_get_a_longer_slow_limit():
    _, ro = link(slow=True)                                   # every read takes SLOW_CHUNK_S + 0.1 s
    assert len(ro.fetch_chunk('nflashaB0', 0, 0x1000)) == 0x1000         # re-init cost allowed on boot areas
    with pytest.raises(fbread.SlowBus):
        ro.fetch_chunk('nflasha1', 0, 0x1000)                 # user area keeps the strict limit


def test_user_area_recheck_turns_a_fetch_error_into_an_abort(tmp_path):
    r, app = _runner(tmp_path)
    r.manifest.add_pass(app.HEAD, 1, 1, 0x10000, 'abc', 'm', 1)

    class Broken:
        def fetch_chunk(self, *a):
            raise fbread.FetchError('FAIL emmc')
    with pytest.raises(app.Abort, match='could not re-read'):
        r.check_user_area(Broken())


def test_first_session_saves_the_map_and_a_resumed_run_must_match_it(tmp_path):
    pytest.importorskip('usb.core')
    r, app, ro = _phase_runner(tmp_path)
    r.args = SimpleNamespace(reference_map=None, resume=None)
    r.ref_map = r.load_reference()
    assert r.ref_map is None and r.fetch_names() == [app.HEAD]
    assert r.read_phase(ro) == 'complete'                     # no reference: the first map becomes it
    r.args.resume = str(tmp_path)
    assert r.load_reference() == fbread.parse_map(SMALL_MAP)
    r.ref_map = dict(r.load_reference(), nflasha2=(0x30000, 0x10000, 0))
    with pytest.raises(app.Abort, match='differs'):
        r.read_phase(ro)


def test_an_empty_partition_map_is_refused(tmp_path):
    pytest.importorskip('usb.core')
    r, app, _ = _phase_runner(tmp_path)
    r.ref_map = None
    with pytest.raises(app.Abort, match='no usable'):
        r.read_phase(fbread.ReadOnlyLink(FakeStage2(map_text='')))
