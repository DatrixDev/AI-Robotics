"""Bounded PD/PID and lane-loss supervisor; no hardware IO."""
import math

class LaneController:
    def __init__(self,cfg):
        if not 0 < cfg["max_pwm"] <= 100:raise ValueError("PWM tối đa phải trong 1..100")
        if not all(0 < cfg[k] <= cfg["max_pwm"] for k in ("base_speed","single_line_speed")):raise ValueError("Tốc độ nền ngoài giới hạn PWM")
        if not 0 < cfg.get("turn_speed",min(30,cfg["base_speed"])) <= cfg["max_pwm"]/2:raise ValueError("PWM cua phải <= max_pwm/2")
        self.cfg=cfg;self.reset()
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
        if abs(error)>=c.get("turn_error_threshold",.35):
            speed=min(speed,c.get("turn_speed",30))
        speed=min(speed,c["max_pwm"]/2)
        derivative=0 if self.previous is None else (error-self.previous)/dt
        trial=self.integral+error*dt
        limit=min(speed,c['max_pwm']-speed)
        raw=c['kp']*error+c['ki']*trial+c['kd']*derivative
        if abs(raw)<=limit:self.integral=trial
        correction=max(-limit,min(limit,raw));self.previous=error
        return round(speed+correction),round(speed-correction)
