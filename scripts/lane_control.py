"""Bounded PD/PID and lane-loss supervisor; no hardware IO."""
import math

class LaneController:
    def __init__(self,cfg):self.cfg=cfg;self.reset()
    def reset(self):self.integral=0.;self.previous=None;self.single_since=None
    def step(self,result,dt,now,enabled=False):
        c=self.cfg
        if not enabled or result.count==0 or result.error is None or not 0<dt<=.5:
            self.reset();return 0,0
        if result.count==1:
            if self.single_since is None:self.single_since=now
            if now-self.single_since>c['single_line_timeout']:self.integral=0.;self.previous=None;return 0,0
            speed=c['single_line_speed']
        else:self.single_since=None;speed=c['base_speed']
        error=result.error
        if not math.isfinite(error):self.reset();return 0,0
        derivative=0 if self.previous is None else (error-self.previous)/dt
        trial=self.integral+error*dt
        limit=min(speed,c['max_pwm']-speed)
        raw=c['kp']*error+c['ki']*trial+c['kd']*derivative
        if abs(raw)<=limit:self.integral=trial
        correction=max(-limit,min(limit,raw));self.previous=error
        return round(speed+correction),round(speed-correction)
