"""Nano protocol: 9600 8N1; mode-gated PWM, sign events and STOP latch."""
import time
import logging
LOGGER=logging.getLogger('lane')
from traffic_classes import ITEMS
SIGN_COMMANDS={item['name']:item['serial_command'] for item in ITEMS}
COMMANDS={'F','B','L','R','O','A','D','S','T','X','TR','TY','TG'}

class MotorLink:
    def __init__(self,port=None,baud=9600,status_timeout=1.5,max_pwm=80,transport=None,trace=False):
        if not 0<max_pwm<=80:raise ValueError('Nano camera PWM must be <=80')
        self.simulation=port is None and transport is None
        self.trace=trace
        self.io=transport;self.mode='CAMERA' if self.simulation else 'UNKNOWN'
        self.status_stamp=0.;self.timeout=status_timeout;self.max_pwm=max_pwm
        self.buffer=bytearray();self.error=None;self.last_send=0.;self.generation=0
        self.stop_pending=False;self.stop_started=0.;self.last_sign=None
        self.seen_events=set();self.last_query=0.
        if port is not None:
            import serial
            self.io=serial.Serial(port,baudrate=baud,timeout=0,write_timeout=.1)
    def _write(self,packet):
        if self.simulation:
            if self.trace:LOGGER.info('Gói mô phỏng, không gửi: %r', packet)
            return True
        try:
            data=packet.encode('ascii')
            if self.io.write(data)!=len(data):raise OSError('Partial serial write')
            if self.trace:LOGGER.info('Đã ghi ra cổng Serial: %r', packet)
            return True
        except Exception as exc:
            self.error=str(exc);self.mode='UNKNOWN';self.generation+=1
            return False
    def poll(self,now=None):
        now=time.perf_counter() if now is None else now
        if self.simulation:
            if self.stop_pending and now-self.stop_started>=3:self.stop_pending=False;self.generation+=1
            return
        try:
            self.buffer.extend(self.io.read(min(self.io.in_waiting,4096)))
            if len(self.buffer)>4096:raise ValueError('Serial receive overflow')
            while b'\n' in self.buffer:
                line,_,rest=self.buffer.partition(b'\n');self.buffer=bytearray(rest)
                text=line.rstrip(b'\r').decode('ascii',errors='replace')
                if self.trace and text:
                    LOGGER.info('Nhận từ Nano: %s', text)
                if text.startswith('MODE,'):
                    mode=text[5:]
                    if mode not in ('IDLE','SENSOR','CAMERA'):raise ValueError('Invalid MODE')
                    if mode!=self.mode:
                        self.generation+=1;self.stop_pending=False
                    self.mode=mode;self.status_stamp=now
                elif text.startswith('SIGN,'):
                    if text[5:] not in COMMANDS:raise ValueError('Invalid SIGN')
                    self.last_sign=text[5:];LOGGER.info('Nano xác nhận biển: %s',self.last_sign)
                    if self.last_sign=='T' and not self.stop_pending:self.stop_pending=True;self.stop_started=now;self.generation+=1
                elif text=='STOP,DONE':
                    self.stop_pending=False;self.generation+=1;LOGGER.info('Nano đã dừng đủ 3 giây; cần kích hoạt lại')
                elif text=='STOP,TIMEOUT':
                    self.mode='IDLE';self.stop_pending=False;self.generation+=1;LOGGER.warning('Nano watchdog đã dừng xe')
                elif text:LOGGER.debug('Nano: %s',text)
            if now-self.status_stamp>self.timeout:
                if self.mode!='UNKNOWN':self.generation+=1
                self.mode='UNKNOWN'
            if now-self.last_query>=.5 and not self.error:
                self._write('?\n');self.last_query=now
            if self.stop_pending and now-self.stop_started>4:
                self.emergency_stop();self.error='Không nhận STOP,DONE trong 4 giây'
        except Exception as exc:self.error=str(exc);self.mode='UNKNOWN';self.generation+=1
    @property
    def camera_ready(self):return self.mode=='CAMERA' and not self.error and not self.stop_pending
    def send(self,left,right,force=False):
        if type(left)!=int or type(right)!=int or not (0<=left<=self.max_pwm and 0<=right<=self.max_pwm):raise ValueError('Invalid PWM')
        if not self.camera_ready:return False
        now=time.perf_counter()
        if not force and now-self.last_send<1/30:return False
        if self._write(f'M,{left},{right}\n'):self.last_send=now;return True
        return False
    def sign(self,code,event_id):
        """Caller supplies one stable ID per encounter, not a new ID every frame."""
        if code not in COMMANDS:raise ValueError('Invalid sign command')
        if code=='X':return self.emergency_stop()
        key=(code,str(event_id))
        if key in self.seen_events or not self.camera_ready:return False
        if not self._write(code+'\n'):return False
        self.seen_events.add(key)
        if code in ('S','TR'):self.generation+=1
        if code=='T':self.stop_pending=True;self.stop_started=time.perf_counter();self.generation+=1
        return True
    def emergency_stop(self):
        result=self._write('X\n');self.mode='IDLE' if result else 'UNKNOWN';self.stop_pending=False;self.generation+=1
        return result
    def close(self):
        try:
            if self.mode=='CAMERA':self.emergency_stop()
        finally:
            if self.io:self.io.close()
