"""Local client of ble_control. Never opens the UART."""
import json
import socket
import time


class BrokerLink:
    def __init__(self, path, source='CAMERA'):
        self.path = path
        self.source = source
        self.mode = 'UNKNOWN'
        self.simulation = True
        self.error = None
        self.generation = 0
        self.epoch = None
        self.last_send = 0.0
        self.last_poll = 0.0
        self.last_sign = None
        self.seen_events = set()

    def request(self, request):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(0.15)
            client.connect(self.path)
            client.sendall((json.dumps(request) + '\n').encode())
            data = bytearray()
            while b'\n' not in data:
                part = client.recv(1024)
                if not part or len(data) > 4096:
                    raise OSError('Phản hồi đầu mối UART không hợp lệ')
                data.extend(part)
        response = json.loads(data)
        if not response.get('ok'):
            raise ValueError(response.get('error', 'Từ chối lệnh'))
        return response

    def poll(self, now=None):
        now = time.perf_counter() if now is None else now
        if now - self.last_poll < 0.1:
            return
        self.last_poll = now
        try:
            response = self.request({'action': 'status'})
            if response['epoch'] != self.epoch:
                self.generation += 1
                self.epoch = response['epoch']
                self.seen_events.clear()
            self.simulation = response['simulation']
            self.mode = response['mode']
            self.error = None
        except (OSError, ValueError) as exc:
            self.mode = 'UNKNOWN'
            self.error = str(exc)
            self.generation += 1

    @property
    def camera_ready(self):
        return self.mode == self.source and self.error is None

    def send(self, left, right, force=False):
        if type(left) is not int or type(right) is not int or not (0 <= left <= 80 and 0 <= right <= 80):
            raise ValueError('PWM phải trong 0..80')
        now = time.perf_counter()
        if not self.camera_ready or (not force and now - self.last_send < 1 / 30):
            return False
        try:
            self.request(dict(source=self.source, epoch=self.epoch, command=f'M,{left},{right}'))
            self.last_send = now
            return True
        except (OSError, ValueError) as exc:
            self.error = str(exc)
            self.mode = 'UNKNOWN'
            self.generation += 1
            return False

    def emergency_stop(self):
        try:
            self.request({'command': 'X'})
            return True
        except (OSError, ValueError):
            return False
        finally:
            self.mode = 'IDLE'
            self.generation += 1

    def close(self):
        if self.camera_ready:
            self.emergency_stop()

def voice_command(command):
    """Call synchronously from the Xiaozhi MCP vehicle tool at execution time."""
    if command not in {'F', 'B', 'L', 'R', 'O', 'T'}:
        raise ValueError('Lệnh XiaoZhi không hợp lệ')
    link = BrokerLink('/run/ai-robotics/control.sock', 'XIAOZHI')
    status = link.request({'action': 'status'})
    if status['mode'] != 'XIAOZHI':
        raise ValueError('Chọn mode 3 trên iPhone trước')
    return link.request(dict(source='XIAOZHI', epoch=status['epoch'], command=command))
