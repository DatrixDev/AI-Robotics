"""Run as the normal Pi login user. sudo is used only for system installation."""
import argparse
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)


def interpreter(explicit, candidates, imports):
    path = next((p.absolute() for p in ([Path(explicit).expanduser()] if explicit else candidates)
                 if p.is_file() and os.access(p, os.X_OK)), None)
    if path is None:
        raise SystemExit('Không tìm thấy Python phù hợp, xem --help')
    run(str(path), '-c', imports)
    return path  # Preserve venv path even when bin/python is a symlink.


def quote(value):
    value = str(value)
    if any(c in value for c in '\n\r\x00'):
        raise ValueError('Đường dẫn không hợp lệ')
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%').replace('$', '$$') + '"'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yolo-python')
    parser.add_argument('--voice-python')
    parser.add_argument('--voice-dir', type=Path, default=Path.home()/'py-xiaozhi-ai-iot')
    parser.add_argument('--weights', type=Path, default=ROOT/'models/traffic_signs_9classes.pt')
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    if os.getuid() == 0:
        raise SystemExit('Chạy bằng user Pi thường; bộ cài tự gọi sudo.')
    user = pwd.getpwuid(os.getuid()).pw_name
    voice = args.voice_dir.expanduser().resolve()
    weights = args.weights.expanduser().resolve()
    if not (voice/'main.py').is_file() or not weights.is_file():
        raise SystemExit('Kiểm tra --voice-dir và --weights')
    vehicle = voice/'src/vehicle'
    mcp = [p for p in (voice/'src').rglob('*.py') if 'mcp' in str(p).lower()
           and ('vehicle' in p.read_text(encoding='utf-8',errors='replace').lower())]
    print('src/vehicle:', list(vehicle.glob('*.py')), 'MCP vehicle:', mcp, flush=True)
    candidates = list(vehicle.rglob('*.py')) + mcp
    if not any('voice_command' in p.read_text(encoding='utf-8',errors='replace') for p in candidates):
        print('MCP vehicle chua noi broker. Xem docs/PI_BOOT.md.', flush=True)
    system = Path('/usr/bin/python3')
    run(system, '-c', 'import dbus, gi, serial; from gi.repository import GLib')
    yolo = interpreter(args.yolo_python, [ROOT/'.venv-yolo/bin/python', system],
                       'import cv2, torch, yaml, picamera2; from ultralytics import YOLO')
    voice_py = interpreter(args.voice_python, [voice/'.venv/bin/python'], 'import sys')
    # Verify the selected interpreter can actually deserialize the supplied 9-class model.
    run(yolo, '-c', 'import sys; from pathlib import Path; from realtime_detection import Detector; '
        'from traffic_classes import NAMES; assert set(Detector(Path(sys.argv[1])).names.values())==set(NAMES)',
        weights, cwd=ROOT/'scripts')
    broker = Path('/usr/local/lib/ai-robotics/ble_control.py')
    template = (ROOT/'deploy/systemd/ai-robotics-ble.service').read_text(encoding='utf-8-sig')
    template = template.replace('WorkingDirectory=/opt/AI-Robotics','WorkingDirectory=/')
    template = template.replace('/opt/AI-Robotics/scripts/ble_control.py', str(broker) + (' --live' if args.live else ''))
    units = {'ai-robotics-ble': template}
    for name, cwd, argv in [
        ('traffic',ROOT,[yolo, ROOT/'scripts/traffic_service.py','--weights',weights]),
        ('xiaozhi',voice,[voice_py,voice/'main.py','--mode','cli','--protocol','websocket'])]:
        extra = ''
        if name == 'xiaozhi':
            extra = 'Environment=' + quote('PYTHONPATH='+str(ROOT/'scripts')) + '\n'
        units['ai-robotics-'+name] = f'''[Unit]
Description=AI-Robotics {name}
Wants=ai-robotics-ble.service network-online.target
After=ai-robotics-ble.service network-online.target

[Service]
User={user}
SupplementaryGroups=dialout
WorkingDirectory={str(cwd).replace("%", "%%")}
Environment=PYTHONUNBUFFERED=1
{extra}ExecStart={' '.join(quote(v) for v in argv)}
InaccessiblePaths=-/dev/serial0 -/dev/ttyAMA0 -/dev/ttyS0 -{Path("/dev/serial0").resolve()}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
'''
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, content in units.items():
            path = Path(tmp)/(name+'.service')
            path.write_text(content)
            paths.append(path)
        run('sudo','install','-D','-m','0644', ROOT/'scripts/ble_control.py',broker)
        run('systemd-analyze','verify',*paths)
        run('sudo','install','-d','-m','0700','/etc/ai-robotics')
        run('sudo','sh','-ec','umask 077; test -s /etc/ai-robotics/ble.token || openssl rand -hex 32 > /etc/ai-robotics/ble.token')
        run('sudo','install','-m','0644',*paths,'/etc/systemd/system/')
    run('sudo','systemctl','daemon-reload')
    run('sudo','systemctl','enable','bluetooth.service',*(name+'.service' for name in units))
    run('sudo','systemctl','restart',*(name+'.service' for name in units))


if __name__ == '__main__':
    main()
