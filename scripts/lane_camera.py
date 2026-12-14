"""Two-boundary lane debug; simulation by default, explicit Serial opt-in."""
import argparse,time,logging,sys
from logging.handlers import RotatingFileHandler

LOGGER=logging.getLogger("lane")

def setup_logging(root):
    folder=root/"outputs"/"lane_logs";folder.mkdir(parents=True,exist_ok=True)
    LOGGER.setLevel(logging.INFO);LOGGER.propagate=False
    for handler in LOGGER.handlers[:]:handler.close();LOGGER.removeHandler(handler)
    formatter=logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    if hasattr(sys.stderr,"reconfigure"):sys.stderr.reconfigure(encoding="utf-8",errors="replace")
    console=logging.StreamHandler();console.setFormatter(formatter)
    file=RotatingFileHandler(folder/"lane.log",maxBytes=2_000_000,backupCount=3,encoding="utf-8")
    file.setFormatter(formatter);LOGGER.addHandler(console);LOGGER.addHandler(file)
    return folder/"lane.log"
from pathlib import Path
import cv2,numpy as np,yaml
from camera_sources import add_source_args,open_source
from lane_detection import detect
from lane_control import LaneController
from lane_serial import MotorLink

def main():
    parser=argparse.ArgumentParser();add_source_args(parser)
    parser.add_argument('--control-socket', help='Socket ble_control, UART tập trung')
    parser.add_argument('--camera-index',type=int);parser.add_argument('--max-camera-index',type=int,default=9)
    parser.add_argument("--serial-port",help="Explicit USB device, e.g. /dev/ttyACM0; omitted means simulation")
    parser.add_argument("--trace-serial", action="store_true", help="Hiện gói gửi và phản hồi Nano")
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    if args.control_socket and args.serial_port:
        parser.error('Chỉ chọn --control-socket hoặc --serial-port')
    logfile=setup_logging(root)
    LOGGER.info("Khởi động bám làn | %s | Log: %s", "MÔ PHỎNG" if not args.serial_port else "USB Serial "+args.serial_port,logfile)
    cfg=yaml.safe_load((root/'configs/lane.yaml').read_text(encoding='utf-8-sig'))
    camera_cfg=yaml.safe_load((root/'configs/camera.yaml').read_text(encoding='utf-8-sig'))
    camera=open_source(args,camera_cfg);controller=LaneController(cfg);enabled=False;last=time.perf_counter();seq=-1
    try:
        if args.control_socket:
            from control_client import BrokerLink
            link = BrokerLink(args.control_socket)
            link.poll()
        else:
            link = MotorLink(args.serial_port,cfg["serial_baud"],cfg["serial_status_timeout"],cfg["max_pwm"],trace=args.trace_serial)
    except Exception:
        LOGGER.exception("Không mở được Serial — dừng khởi động")
        camera.release();raise
    generation=link.generation
    observed_mode=link.mode;observed_error=None;camera_stale=None;lane_count=None;last_telemetry=0.
    LOGGER.info("Trạng thái ban đầu: %s",link.mode)
    title='LANE - S arm / Space emergency stop / Q quit'
    cv2.namedWindow(title,cv2.WINDOW_NORMAL);cv2.createTrackbar('Threshold',title,cfg['threshold'],255,lambda _:None)
    cv2.createTrackbar('Adaptive',title,int(cfg['adaptive']),1,lambda _:None)
    for name in ("kp","ki","kd"):
        cv2.createTrackbar(name.upper()+" x0.1",title,round(cfg[name]*10),2000,lambda _:None)
    previous_fits = ()
    last_pair_at = float("-inf")
    last_steering = 0
    last_steering_at = float("-inf")
    try:
        while True:
            frame,age,sequence=camera.latest();now=time.perf_counter()
            link.poll(now)
            if link.mode!=observed_mode:
                LOGGER.warning("Chế độ %s → %s — hủy kích hoạt và reset PID",observed_mode,link.mode)
                observed_mode=link.mode
            if link.error and link.error!=observed_error:
                LOGGER.error("Lỗi Serial: %s — hủy kích hoạt; mở lại chương trình để kết nối lại",link.error)
                observed_error=link.error
            stale=age>=cfg['camera_timeout']
            if stale!=camera_stale:
                if stale:LOGGER.warning("Camera chưa có ảnh hoặc ảnh quá hạn %.2fs — dừng, cần nhấn S lại",cfg['camera_timeout'])
                else:LOGGER.info("Đã có ảnh camera hợp lệ, độ phân giải %sx%s",frame.shape[1],frame.shape[0])
                camera_stale=stale
            if link.generation!=generation or not link.camera_ready:
                enabled=False;controller.reset();generation=link.generation
                last_steering_at = float("-inf")
            for name in ('kp','ki','kd'):
                value=cv2.getTrackbarPos(name.upper()+' x0.1',title)/10
                if value!=cfg[name]:
                    cfg[name]=value;controller.reset();LOGGER.info("Điều chỉnh %s=%.1f — reset PID",name.upper(),value)
            if frame is not None and sequence!=seq and age<cfg['camera_timeout']:
                cfg['threshold']=cv2.getTrackbarPos('Threshold',title);cfg['adaptive']=bool(cv2.getTrackbarPos('Adaptive',title))
                if now - last_pair_at >= cfg['single_line_timeout']:
                    previous_fits = ()
                result = detect(frame, cfg, previous_fits)
                if result.count == 2:
                    previous_fits = result.fits
                    last_pair_at = now
                left,right=controller.step(result,now-last,now,enabled);last=now;seq=sequence
                if result.count!=lane_count:
                    LOGGER.info("Nhận diện %s vạch%s",result.count," — ước lượng tâm và giảm tốc" if result.count==1 else "")
                    lane_count=result.count
                if enabled and result.count == 2 and (left or right):
                    last_steering = left - right
                    last_steering_at = now
                recovering = (
                    link.simulation and enabled and result.count == 0
                    and 0 <= now - last_steering_at < cfg['simulation_recovery_seconds']
                    and abs(last_steering) >= 4
                )
                if recovering:
                    # Show a low-speed correction in the last observed direction.
                    left, right = (20, 5) if last_steering > 0 else (5, 20)
                was_enabled = enabled
                if not recovering and (result.count == 0 or (left == 0 and right == 0 and enabled)):
                    if enabled:LOGGER.warning("Không đủ điều kiện bám làn hoặc hết thời gian một vạch — dừng, hủy kích hoạt")
                    enabled=False;controller.reset()
                sent=link.send(left,right,force=was_enabled and not enabled)
                if now-last_telemetry>=.5:
                    LOGGER.info("Điều khiển | chạy=%s | vạch=%d | lệch=%s | hiệu chỉnh=%.1f | PWM tính trái=%d phải=%d | lệnh=%s | FPS nhận=%.1f",enabled,result.count,"—" if result.error is None else f"{result.error:.3f}",(left-right)/2,left,right,"mô phỏng" if link.simulation else ("đã gửi" if sent else "không gửi"),camera.fps)
                    last_telemetry=now
                overlay=frame.copy();h,w=overlay.shape[:2];cv2.polylines(overlay,[np.int32(np.array(cfg['roi'])*[w,h])],True,(0,255,0),2)
                view=result.bird.copy();ys=np.arange(view.shape[0])
                for poly in result.fits:cv2.polylines(view,[np.int32(np.column_stack([np.polyval(poly,ys),ys]))],False,(0,255,0),2)
                if result.center is not None:cv2.line(view,(int(result.center),0),(int(result.center),view.shape[0]-1),(0,0,255),2)
                panels=[cv2.resize(overlay,(480,360)),cv2.resize(view,(480,360)),cv2.resize(cv2.cvtColor(result.mask,cv2.COLOR_GRAY2BGR),(480,360))]
                canvas=cv2.hconcat(panels);cv2.putText(canvas,f'{"SIM" if link.simulation else link.mode} enabled={enabled} lanes={result.count} {"recover-sim" if recovering else result.method} error={result.error} heading={result.heading} PWM={left},{right} RX FPS={camera.fps:.1f}',(10,30),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,255),2)
                cv2.imshow(title,canvas)
            elif age>=cfg['camera_timeout']:
                previous_fits = ()
                last_steering_at = float('-inf')
                was_enabled = enabled
                enabled=False;controller.reset();link.send(0,0,force=was_enabled)
                blank=np.full((360,960,3),40,np.uint8);cv2.putText(blank,'STOP - camera stale / disconnected',(20,60),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,0,255),2);cv2.imshow(title,blank)
            key=cv2.waitKey(10)&255
            if key in (27,ord('q')):
                LOGGER.info("Yêu cầu thoát — dừng điều khiển");break
            if key==32:
                last_steering_at = float("-inf")
                enabled=False;controller.reset();link.emergency_stop();LOGGER.warning("Đã gửi X — DỪNG KHẨN CẤP, cần nút vật lý chọn CAMERA lại")
            if key==ord('s'):
                if age < cfg['camera_timeout'] and link.camera_ready and lane_count == 2 and 0 <= now - last_pair_at < cfg['camera_timeout']:
                    last_steering_at = float('-inf')
                    enabled=True;controller.reset();LOGGER.info('Đã kích hoạt bám làn')
                else:LOGGER.warning('Từ chối bắt đầu: camera quá hạn hoặc Arduino chưa ở CAMERA hợp lệ')
    except Exception:
        LOGGER.exception("Lỗi xử lý bám làn — dừng điều khiển")
        raise
    finally:
        LOGGER.info("Đóng chương trình, gửi dừng nếu còn chế độ CAMERA hợp lệ")
        controller.reset()
        try:link.close()
        finally:camera.release();cv2.destroyAllWindows()
if __name__=='__main__':main()
