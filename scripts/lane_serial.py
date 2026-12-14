"""Bounded serial mode gate. No automatic reconnect or automatic re-arm."""
import time

class MotorLink:
    def __init__(self,port=None,baud=115200,status_timeout=.5,max_pwm=100,transport=None):
        self.simulation=port is None and transport is None
        self.io=transport;self.mode='CAMERA' if self.simulation else 'UNKNOWN'
        self.status_stamp=0.;self.timeout=status_timeout;self.max_pwm=max_pwm
        self.buffer=bytearray();self.error=None;self.last_send=0.;self.generation=0
        if port is not None:
            import serial
            self.io=serial.Serial(port,baudrate=baud,timeout=0,write_timeout=.1)
    def poll(self,now=None):
        now=time.perf_counter() if now is None else now
        if self.simulation:return
        try:
            incoming=self.io.read(min(self.io.in_waiting,4096))
            self.buffer.extend(incoming)
            if len(self.buffer)>4096:raise ValueError('Serial receive overflow')
            while b'\n' in self.buffer:
                line,_,rest=self.buffer.partition(b'\n');self.buffer=bytearray(rest)
                text=line.rstrip(b'\r')
                if text not in (b'MODE,SENSOR',b'MODE,CAMERA'):
                    if text:raise ValueError('Invalid serial status')
                    continue
                mode=text.decode().split(',')[1]
                if mode!=self.mode:self.generation+=1
                self.mode=mode;self.status_stamp=now
            if now-self.status_stamp>self.timeout:
                if self.mode!='UNKNOWN':self.generation+=1
                self.mode='UNKNOWN'
        except Exception as exc:self.error=str(exc);self.mode='UNKNOWN';self.generation+=1
    @property
    def camera_ready(self):return self.mode=='CAMERA' and not self.error
    def send(self,left,right,force=False):
        if type(left)!=int or type(right)!=int or not (0<=left<=self.max_pwm and 0<=right<=self.max_pwm):raise ValueError('Invalid PWM')
        if self.simulation:return True
        if not self.camera_ready:return False
        now=time.perf_counter()
        if not force and now-self.last_send<.05:return False
        try:
            packet=f'M,{left},{right}\n'.encode('ascii')
            if self.io.write(packet)!=len(packet):raise OSError('Partial serial write')
            self.last_send=now;return True
        except Exception as exc:self.error=str(exc);self.mode='UNKNOWN';self.generation+=1;return False
    def close(self):
        if self.io:
            try:self.send(0,0,True)
            finally:self.io.close()
