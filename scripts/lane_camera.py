"""Lane camera debug, simulation only until actual line-sensor firmware is supplied."""
import argparse,time
from pathlib import Path
import cv2,numpy as np,yaml
from camera_sources import add_source_args,open_source
from lane_detection import detect
from lane_control import LaneController

def main():
    parser=argparse.ArgumentParser();add_source_args(parser)
    parser.add_argument('--camera-index',type=int);parser.add_argument('--max-camera-index',type=int,default=9)
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    cfg=yaml.safe_load((root/'configs/lane.yaml').read_text(encoding='utf-8-sig'))
    camera_cfg=yaml.safe_load((root/'configs/camera.yaml').read_text(encoding='utf-8-sig'))
    camera=open_source(args,camera_cfg);controller=LaneController(cfg);enabled=False;last=time.perf_counter();seq=-1
    title='LANE SIMULATION ONLY - S start / Space emergency stop / Q quit'
    cv2.namedWindow(title,cv2.WINDOW_NORMAL);cv2.createTrackbar('Threshold',title,cfg['threshold'],255,lambda _:None)
    cv2.createTrackbar('Adaptive',title,int(cfg['adaptive']),1,lambda _:None)
    try:
        while True:
            frame,age,sequence=camera.latest();now=time.perf_counter()
            if frame is not None and sequence!=seq and age<cfg['camera_timeout']:
                cfg['threshold']=cv2.getTrackbarPos('Threshold',title);cfg['adaptive']=bool(cv2.getTrackbarPos('Adaptive',title))
                result=detect(frame,cfg);left,right=controller.step(result,now-last,now,enabled);last=now;seq=sequence
                overlay=frame.copy();h,w=overlay.shape[:2];cv2.polylines(overlay,[np.int32(np.array(cfg['roi'])*[w,h])],True,(0,255,0),2)
                view=result.bird.copy();ys=np.arange(view.shape[0])
                for poly in result.fits:cv2.polylines(view,[np.int32(np.column_stack([np.polyval(poly,ys),ys]))],False,(0,255,0),2)
                if result.center is not None:cv2.line(view,(int(result.center),0),(int(result.center),view.shape[0]-1),(0,0,255),2)
                panels=[cv2.resize(overlay,(480,360)),cv2.resize(view,(480,360)),cv2.resize(cv2.cvtColor(result.mask,cv2.COLOR_GRAY2BGR),(480,360))]
                canvas=cv2.hconcat(panels);cv2.putText(canvas,f'SIM enabled={enabled} lanes={result.count} error={result.error} heading={result.heading} PWM={left},{right} RX FPS={camera.fps:.1f}',(10,30),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,255),2)
                cv2.imshow(title,canvas)
            elif age>=cfg['camera_timeout']:
                enabled=False;controller.reset()
                blank=np.full((360,960,3),40,np.uint8);cv2.putText(blank,'STOP - camera stale / disconnected',(20,60),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,0,255),2);cv2.imshow(title,blank)
            key=cv2.waitKey(10)&255
            if key in (27,ord('q')):break
            if key==32:enabled=False;controller.reset()
            if key==ord('s') and age<cfg['camera_timeout']:enabled=True;controller.reset()
    finally:controller.reset();camera.release();cv2.destroyAllWindows()
if __name__=='__main__':main()
