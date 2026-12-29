"""In-app WinUSB driver package for the camera's stage1/stage2 fastboot device (USB 18D1:4EE0).

Why: Windows has no driver for this ID (Windows Update finds none), so libusb cannot open the device.
What `install` does (needs administrator; the app asks for it with one UAC prompt):
  1. writes a minimal INF that points 18D1:4EE0 at the inbox winusb.sys (no driver binary is added),
  2. builds a catalog for it with PowerShell's New-FileCatalog and signs it with a throw-away self-signed
     certificate (the same approach as Zadig/libwdi),
  3. puts the certificate's PUBLIC part into LocalMachine Root and TrustedPublisher so Windows accepts the
     package, then deletes the private key, so nobody can sign anything else with it,
  4. stages the package with `pnputil /add-driver /install`. Windows binds it whenever the camera arrives.
`uninstall` removes the package and both certificate entries. Nothing here touches the camera.

CLI (used by the app, also fine by hand):
    py usbdriver.py install-elevated | uninstall-elevated   asks for UAC, prints the helper's output
    py usbdriver.py install | uninstall --log FILE          the admin-side work itself
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HWID = r'USB\VID_18D1&PID_4EE0'
INF_NAME = 'a6100_winusb.inf'
MARKER = 'A6100-fwdump-winusb'                    # unique Provider string: finds our oemNN.inf again
CERT_SUBJECT = 'CN=A6100 fwdump WinUSB package (self-signed)'
USB_DEVICE_CLASS = '{88bae032-5a81-49f0-bc3d-a4ff138216d6}'      # the "USBDevice" class on this Windows (read from the registry)
INTERFACE_GUID = '{e703ae89-f853-4f34-9dc8-786822b7bdb6}'


def inf_text():
    return f"""[Version]
Signature = "$Windows NT$"
Class = USBDevice
ClassGUID = {USB_DEVICE_CLASS}
Provider = %Provider%
CatalogFile = {Path(INF_NAME).with_suffix('.cat').name}
DriverVer = 11/20/2026,1.0.0.0

[Manufacturer]
%Provider% = Models, NTamd64

[Models.NTamd64]
%DeviceName% = USB_Install, {HWID}

[USB_Install]
Include = winusb.inf
Needs = WINUSB.NT

[USB_Install.Services]
Include = winusb.inf
Needs = WINUSB.NT.Services

[USB_Install.HW]
AddReg = Dev_AddReg

[Dev_AddReg]
HKR,,DeviceInterfaceGUIDs,0x10000,"{INTERFACE_GUID}"

[Strings]
Provider = "{MARKER}"
DeviceName = "ZV-E10 / A6100 fastboot (WinUSB)"
"""


INSTALL_PS1 = r"""param([string]$Dir, [string]$Inf, [string]$Subject)
$ErrorActionPreference = 'Stop'
$infPath = Join-Path $Dir $Inf
$cat = Join-Path $Dir ([IO.Path]::ChangeExtension($Inf, 'cat'))
$pub = Join-Path $Dir 'publisher.cer'
$cert = New-SelfSignedCertificate -Subject $Subject -Type CodeSigningCert -CertStoreLocation Cert:\CurrentUser\My -NotAfter (Get-Date).AddYears(5)
$thumb = $cert.Thumbprint
$stores = 'Root', 'TrustedPublisher'
try {
    New-FileCatalog -Path $infPath -CatalogFilePath $cat -CatalogVersion 2.0 | Out-Null
    Set-AuthenticodeSignature -FilePath $cat -Certificate $cert | Out-Null
    Export-Certificate -Cert $cert -FilePath $pub | Out-Null
} finally {
    Remove-Item "Cert:\CurrentUser\My\$thumb" -Force      # deletes the private key as well
}
foreach ($s in $stores) { Import-Certificate -FilePath $pub -CertStoreLocation "Cert:\LocalMachine\$s" | Out-Null }
pnputil /add-driver $infPath /install
$rc = $LASTEXITCODE
if ($rc -ne 0 -and $rc -ne 3010) {
    foreach ($s in $stores) { Remove-Item "Cert:\LocalMachine\$s\$thumb" -Force -ErrorAction SilentlyContinue }
    throw "pnputil failed with exit code $rc"
}
"installed"
"""

UNINSTALL_PS1 = r"""param([string]$Marker, [string]$Subject)
$ErrorActionPreference = 'Stop'
$found = 0
foreach ($f in Get-ChildItem (Join-Path $env:windir 'INF') -Filter 'oem*.inf') {
    if ((Get-Content $f.FullName -Raw -ErrorAction SilentlyContinue) -match [regex]::Escape($Marker)) {
        pnputil /delete-driver $f.Name /uninstall /force
        $found++
    }
}
foreach ($s in 'Root', 'TrustedPublisher') {
    Get-ChildItem "Cert:\LocalMachine\$s" | Where-Object { $_.Subject -eq $Subject } | Remove-Item -Force
}
"removed $found package(s) and the certificate entries"
"""


def is_staged():
    """True when our package is in the Windows driver store (readable without administrator rights)."""
    repo = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'DriverStore' / 'FileRepository'
    return any(repo.glob(Path(INF_NAME).stem + '.inf_*')) if repo.exists() else False


def _run_ps1(script, args, log):
    work = Path(tempfile.mkdtemp(prefix='a6100-winusb-'))
    try:
        ps1 = work / 'step.ps1'
        ps1.write_text(script, encoding='utf-8-sig')           # BOM: Windows PowerShell 5.1 reads it as UTF-8
        cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ps1), *args(work)]
        out = subprocess.run(cmd, capture_output=True, text=True)
        log.write_text(out.stdout + out.stderr, encoding='utf-8')
        return out.returncode
    finally:
        shutil.rmtree(work, ignore_errors=True)


def install(log):
    def args(work):
        (work / INF_NAME).write_text(inf_text(), encoding='ascii', newline='\r\n')
        return ['-Dir', str(work), '-Inf', INF_NAME, '-Subject', CERT_SUBJECT]
    return _run_ps1(INSTALL_PS1, args, log)


def uninstall(log):
    return _run_ps1(UNINSTALL_PS1, lambda work: ['-Marker', MARKER, '-Subject', CERT_SUBJECT], log)


def elevated(action):
    """Re-launch this script as administrator (one UAC prompt), wait, print its output, return its exit code."""
    log = Path(tempfile.gettempdir()) / f'a6100-winusb-{action}.log'
    log.unlink(missing_ok=True)
    quoted = f'"{Path(__file__).resolve()}" {action} --log "{log}"'
    ps = ("try { $p = Start-Process -FilePath '%s' -ArgumentList '%s' -Verb RunAs -Wait -PassThru -WindowStyle Hidden; "
          "exit $p.ExitCode } catch { Write-Output ('Not elevated: ' + $_.Exception.Message); exit 1 }"
          % (sys.executable.replace("'", "''"), quoted.replace("'", "''")))
    rc = subprocess.run(['powershell', '-NoProfile', '-Command', ps]).returncode
    if log.exists():
        print(log.read_text(encoding='utf-8', errors='replace').strip())
    return rc


def main(argv):
    action = argv[1] if len(argv) > 1 else ''
    if action in ('install-elevated', 'uninstall-elevated'):
        return elevated(action.split('-')[0])
    if action in ('install', 'uninstall') and '--log' in argv:
        return {'install': install, 'uninstall': uninstall}[action](Path(argv[argv.index('--log') + 1]))
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
