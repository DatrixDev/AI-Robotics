"""Two black boundaries on white floor; supplemental OpenCV implementation."""
from dataclasses import dataclass
import cv2
import numpy as np

@dataclass
class LaneResult:
    mask: np.ndarray
    bird: np.ndarray
    fits: list
    center: float | None
    error: float | None
    heading: float | None
    count: int


def detect(frame,cfg):
    width,height=cfg['warp_size'];h,w=frame.shape[:2]
    src=np.float32(cfg['roi'])*[w,h]
    dst=np.float32([[0,height-1],[0,0],[width-1,0],[width-1,height-1]])
    matrix=cv2.getPerspectiveTransform(src.astype(np.float32),dst)
    bird=cv2.warpPerspective(frame,matrix,(width,height),borderValue=(255,255,255))
    gray=cv2.GaussianBlur(cv2.cvtColor(bird,cv2.COLOR_BGR2GRAY),(5,5),0)
    if cfg['adaptive']:mask=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,31,9)
    else:_,mask=cv2.threshold(gray,cfg['threshold'],255,cv2.THRESH_BINARY_INV)
    mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    histogram=(mask[height//2:]>0).sum(axis=0)
    ys,xs=np.nonzero(mask);fits=[]
    for lo,hi in [(0,width//2),(width//2,width)]:
        peak=lo+int(np.argmax(histogram[lo:hi]));selected=[];current=peak
        for win in range(9):
            bottom=height-win*height//9;top=height-(win+1)*height//9
            ids=np.where((ys>=top)&(ys<bottom)&(abs(xs-current)<cfg['window_margin']))[0]
            if len(ids):
                # Wide dark blobs are rejected rather than treated as paint.
                if np.percentile(xs[ids],90)-np.percentile(xs[ids],10)>cfg['line_width_max_px']:continue
                selected.extend(ids);current=int(np.mean(xs[ids]))
        if len(selected)>=cfg['min_pixels']:
            ids=np.array(selected);poly=np.polyfit(ys[ids],xs[ids],2)
            if len(np.unique(ys[ids]))>height*.45:fits.append(poly)
    y=height*.8;center=None;heading=None
    if len(fits)==2:
        fits.sort(key=lambda p:np.polyval(p,y));gap=np.polyval(fits[1],y)-np.polyval(fits[0],y)
        if abs(gap-cfg['lane_width_px'])<=cfg['lane_width_px']*cfg['lane_width_tolerance']:
            center=sum(np.polyval(p,y) for p in fits)/2;heading=float(np.mean([2*p[0]*y+p[1] for p in fits]))
        else:fits=[]
    elif len(fits)==1:
        x=np.polyval(fits[0],y);center=x+(cfg['lane_width_px']/2 if x<width/2 else -cfg['lane_width_px']/2);heading=float(2*fits[0][0]*y+fits[0][1])
    return LaneResult(mask,bird,fits,float(center) if center is not None else None,float((center-width/2)/(width/2)) if center is not None else None,heading,len(fits))
