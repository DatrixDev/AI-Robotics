"""BLE mode selection and the sole UART owner. Simulation is the default."""
import argparse
import json
import logging
import os
from pathlib import Path
import secrets
import socket
import time

LOG = logging.getLogger('ble')
MODES = {'1': 'SENSOR', '2': 'CAMERA', '3': 'XIAOZHI'}
SERVICE_UUID = '12345678-1234-5678-1234-56789abcdef0'
CHAR_UUID = '12345678-1234-5678-1234-56789abcdef1'


class Control:
    def __init__(self, serial=None, timeout=0.25, status_timeout=1.5):
        self.serial = serial
        self.timeout = timeout
        self.status_timeout = status_timeout
        self.mode = 'IDLE'
        self.confirmed = 'UNKNOWN'
        self.epoch = secrets.token_hex(16)
        self.last_control = 0.0
        self.status_at = 0.0
        self.pending_at = 0.0
        self.selected_at = 0.0
        self.last_query = 0.0
        self.buffer = bytearray()

    def write(self, command):
        packet = (command + '\n').encode('ascii')
        if self.serial is None:
            LOG.info('Mô phỏng UART %r', packet)
        else:
            if self.serial.write(packet) != len(packet):
                raise OSError('Ghi UART chưa đủ dữ liệu')
            LOG.info('Đã ghi UART %r; đang chờ phản hồi Nano', packet)

    def stop(self):
        self.mode = 'IDLE'
        self.epoch = secrets.token_hex(16)
        self.last_control = 0.0
        self.pending_at = 0.0
        self.write('X')
        LOG.warning('Dừng và khóa lệnh motor; cần chọn lại chế độ')

    def select(self, command):
        if command == 'T':
            self.stop()
            return
        if command not in MODES:
            raise ValueError('Chỉ nhận 1, 2, 3 hoặc T')
        self.stop()
        self.mode = MODES[command]
        self.pending_at = time.monotonic()
        self.selected_at = self.pending_at
        self.confirmed = 'UNKNOWN'
        self.write('MODE,' + self.mode)
        LOG.info('Yêu cầu chế độ %s; chưa xác nhận thực thi', self.mode)

    def status(self):
        return dict(mode=self.mode, nano=self.confirmed, epoch=self.epoch,
                    simulation=self.serial is None)

    def control(self, request):
        if request.get('command') == 'X':
            self.stop()
            return
        if (self.mode not in ('SENSOR', 'CAMERA', 'XIAOZHI')
                or request.get('source') != self.mode
                or request.get('epoch') != self.epoch):
            raise ValueError('Nguồn hoặc phiên điều khiển không hợp lệ')
        now = time.monotonic()
        if self.serial is not None and (self.confirmed != self.mode
                or now - self.status_at > self.status_timeout):
            raise ValueError('Nano chưa xác nhận chế độ hoặc trạng thái quá hạn')
        command = request.get('command', '')
        if command == 'HEARTBEAT' and self.mode == 'SENSOR':
            self.write('HB')
            self.last_control = now
            return
        if command.startswith('M,'):
            parts = command.split(',')
            if (self.mode != 'CAMERA' or len(parts) != 3
                    or any(not value.isascii() or not value.isdecimal() for value in parts[1:])
                    or any(not 0 <= int(value) <= 80 for value in parts[1:])):
                raise ValueError('PWM camera phải trong 0..80')
        elif command not in {'F', 'B', 'L', 'R', 'O', 'A', 'D', 'S', 'T', 'TR', 'TY', 'TG'}:
            raise ValueError('Lệnh điều khiển không hợp lệ')
        if self.mode == 'SENSOR' and command in {'B', 'O'}:
            raise ValueError('Lệnh không dành cho dò cảm biến')
        if command in {'S', 'TR'}:
            self.stop()
            return
        self.write(command)
        self.last_control = now

    def tick(self):
        now = time.monotonic()
        if self.serial is not None:
            self.buffer.extend(self.serial.read(min(self.serial.in_waiting, 1024)))
            if len(self.buffer) > 2048:
                raise ValueError('Phản hồi UART quá dài')
            while b'\n' in self.buffer:
                line, _, rest = self.buffer.partition(b'\n')
                self.buffer = bytearray(rest)
                text = line.rstrip(b'\r').decode('ascii', errors='replace')
                LOG.info('Nano phản hồi %s', text)
                if text.startswith('MODE,') and text[5:] in {'IDLE', *MODES.values()}:
                    self.confirmed = text[5:]
                    self.status_at = now
                    if self.confirmed == self.mode:
                        self.pending_at = 0.0
                    elif not self.pending_at and self.mode != 'IDLE':
                        self.stop()
                elif text == 'STOP,TIMEOUT':
                    self.stop()
            if now - self.last_query >= 0.5:
                self.write('?')
                self.last_query = now
        if self.mode != 'IDLE':
            expired = (self.last_control or self.selected_at)
            if ((expired and now - expired > (self.timeout if self.last_control else 2.0))
                    or (self.serial is not None and not self.pending_at
                        and now - self.status_at > self.status_timeout)):
                self.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Bật UART thật')
    parser.add_argument('--port', default='/dev/serial0')
    parser.add_argument('--socket', default='/run/ai-robotics/control.sock')
    parser.add_argument('--adapter', default='hci0')
    parser.add_argument('--token-file', default='/etc/ai-robotics/ble.token')
    parser.add_argument('--pairing-window', type=int, default=0)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    token_path = Path(args.token_file)
    if token_path.stat().st_mode & 0o077:
        raise ValueError('File token cần quyền 600')
    token = token_path.read_text().strip()
    if len(token) < 32:
        raise ValueError('Token cần ít nhất 32 ký tự')
    import fcntl
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib
    lock = open('/run/lock/ai-robotics-control.lock', 'a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    uart = None
    if args.live:
        import serial
        uart = serial.Serial(args.port, 9600, timeout=0, write_timeout=0.1, exclusive=True)
        time.sleep(2)
    control = Control(uart)
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    root = '/org/airobotics'
    service_path = root + '/service0'
    char_path = service_path + '/char0'
    authenticated = set()
    pairing_until = time.monotonic() + max(0, args.pairing_window)
    adapter_path = '/org/bluez/' + args.adapter
    adapter = dbus.Interface(bus.get_object('org.bluez', adapter_path), 'org.freedesktop.DBus.Properties')
    adapter.Set('org.bluez.Adapter1', 'Powered', dbus.Boolean(True))
    adapter.Set('org.bluez.Adapter1', 'Pairable', dbus.Boolean(args.pairing_window > 0))

    class Export(dbus.service.Object):
        interface = ''
        props = {}

        @dbus.service.method('org.freedesktop.DBus.Properties', in_signature='s', out_signature='a{sv}')
        def GetAll(self, interface):
            return self.props if interface == self.interface else {}

    class Service(Export):
        interface = 'org.bluez.GattService1'
        props = {'UUID': SERVICE_UUID, 'Primary': dbus.Boolean(True)}

    class Characteristic(Export):
        interface = 'org.bluez.GattCharacteristic1'
        props = {'UUID': CHAR_UUID, 'Service': dbus.ObjectPath(service_path),
                 'Flags': dbus.Array(['write', 'encrypt-write'], signature='s')}

        @dbus.service.method('org.bluez.GattCharacteristic1', in_signature='aya{sv}', out_signature='')
        def WriteValue(self, value, options):
            device = str(options.get('device', ''))
            if not device or int(options.get('offset', 0)) or options.get('prepare-authorize', False):
                raise dbus.exceptions.DBusException('Gói BLE không hợp lệ', name='org.bluez.Error.NotPermitted')
            try:
                text = bytes(value).decode('utf-8').strip()
                if len(value) > 160:
                    raise ValueError('Gói BLE quá dài')
                properties = dbus.Interface(bus.get_object('org.bluez', device), 'org.freedesktop.DBus.Properties')
                if not properties.Get('org.bluez.Device1', 'Paired'):
                    raise ValueError('Thiết bị chưa ghép đôi')
                if text.startswith('AUTH '):
                    if not secrets.compare_digest(text[5:], token):
                        raise ValueError('Sai thông tin xác thực')
                    authenticated.add(device)
                    LOG.info('Đã cho phép thiết bị BLE trong kết nối hiện tại')
                    return
                if device not in authenticated:
                    raise ValueError('Cần AUTH trước khi điều khiển')
                LOG.info('Nhận BLE %r', text)
                control.select(text)
            except (ValueError, OSError) as exc:
                if isinstance(exc, OSError):
                    control.mode = 'IDLE'
                    loop.quit()
                LOG.warning('Từ chối BLE: %s', exc)
                raise dbus.exceptions.DBusException(str(exc), name='org.bluez.Error.NotPermitted')

    class Application(dbus.service.Object):
        @dbus.service.method('org.freedesktop.DBus.ObjectManager', out_signature='a{oa{sa{sv}}}')
        def GetManagedObjects(self):
            return {service_path: {service.interface: service.props}, char_path: {characteristic.interface: characteristic.props}}

    class Advertisement(Export):
        interface = 'org.bluez.LEAdvertisement1'
        props = {'Type': 'peripheral', 'ServiceUUIDs': dbus.Array([SERVICE_UUID], signature='s'), 'LocalName': 'AI-Robotics'}

        @dbus.service.method('org.bluez.LEAdvertisement1', in_signature='', out_signature='')
        def Release(self):
            control.stop()
            loop.quit()

    class Agent(dbus.service.Object):
        @dbus.service.method('org.bluez.Agent1', in_signature='o', out_signature='')
        def RequestAuthorization(self, device):
            if time.monotonic() > pairing_until:
                raise dbus.exceptions.DBusException('Hết thời gian ghép đôi', name='org.bluez.Error.Rejected')

        @dbus.service.method('org.bluez.Agent1', in_signature='os', out_signature='')
        def AuthorizeService(self, device, uuid):
            self.RequestAuthorization(device)

        @dbus.service.method('org.bluez.Agent1', in_signature='', out_signature='')
        def Cancel(self):
            pass

        @dbus.service.method('org.bluez.Agent1', in_signature='', out_signature='')
        def Release(self):
            pass

    service = Service(bus, service_path)
    characteristic = Characteristic(bus, char_path)
    application = Application(bus, root)
    advertisement = Advertisement(bus, '/org/airobotics_advertisement')
    agent = Agent(bus, '/org/airobotics_agent')
    manager = dbus.Interface(bus.get_object('org.bluez', '/org/bluez'), 'org.bluez.AgentManager1')
    manager.RegisterAgent(agent.object_path, 'NoInputNoOutput')
    manager.RequestDefaultAgent(agent.object_path)
    gatt = dbus.Interface(bus.get_object('org.bluez', adapter_path), 'org.bluez.GattManager1')
    advertising = dbus.Interface(bus.get_object('org.bluez', adapter_path), 'org.bluez.LEAdvertisingManager1')
    # Asynchronous registration lets BlueZ inspect our exported objects on this same GLib loop.
    def registration_error(error):
        LOG.error('Đăng ký BlueZ thất bại: %s', error)
        loop.quit()
    gatt.RegisterApplication(root, {}, reply_handler=lambda: LOG.info('GATT đã đăng ký'), error_handler=registration_error)
    advertising.RegisterAdvertisement(advertisement.object_path, {}, reply_handler=lambda: LOG.info('Đang quảng bá AI-Robotics'), error_handler=registration_error)

    def device_changed(interface, changed, invalidated, path=None):
        if interface == 'org.bluez.Device1' and 'Connected' in changed and not changed['Connected']:
            if path in authenticated:
                authenticated.discard(path)
                control.stop()
    bus.add_signal_receiver(device_changed, dbus_interface='org.freedesktop.DBus.Properties', signal_name='PropertiesChanged', path_keyword='path')
    path = Path(args.socket)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(path))
    path.chmod(0o660)
    server.listen(4)
    server.setblocking(False)

    def local_request(source, condition):
        client, _ = server.accept()
        try:
            client.settimeout(0.05)
            data = bytearray()
            while b'\n' not in data and len(data) <= 512:
                part = client.recv(513 - len(data))
                if not part:
                    break
                data.extend(part)
            if not data.endswith(b'\n') or len(data) > 512:
                raise ValueError('Cần một JSON kết thúc newline, tối đa 512 byte')
            request = json.loads(data)
            if request.get('action') != 'status':
                control.control(request)
            response = dict(ok=True, **control.status())
        except (ValueError, OSError) as exc:
            response = dict(ok=False, error=str(exc))
            if isinstance(exc, OSError) and not isinstance(exc, TimeoutError):
                control.stop()
        try:
            client.sendall((json.dumps(response) + '\n').encode())
        except OSError:
            pass
        client.close()
        return True

    def tick():
        try:
            if not bus.get_is_connected():
                raise OSError('M?t k?t n?i BlueZ D-Bus')
            control.tick()
            if time.monotonic() > pairing_until:
                adapter.Set('org.bluez.Adapter1', 'Pairable', dbus.Boolean(False))
        except Exception:
            LOG.exception('Lỗi điều khiển; đóng dịch vụ để watchdog Nano dừng')
            loop.quit()
            return False
        return True
    import signal
    loop = GLib.MainLoop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, lambda: (loop.quit(), False)[1])
    GLib.io_add_watch(server.fileno(), GLib.IO_IN, local_request)
    GLib.timeout_add(50, tick)
    try:
        control.stop()
        loop.run()
    finally:
        try:
            control.stop()
        finally:
            server.close()
            path.unlink(missing_ok=True)
            if uart:
                uart.close()
            lock.close()


if __name__ == '__main__':
    main()
