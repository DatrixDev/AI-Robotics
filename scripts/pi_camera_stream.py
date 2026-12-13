"""Run on Raspberry Pi; latest JPEG only, /stream.mjpg endpoint."""
import argparse,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import cv2
from camera_sources import pi_camera

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8080);args=parser.parse_args()
    camera=pi_camera({});condition=threading.Condition();state={'jpeg':None,'sequence':0};stop=threading.Event()
    def capture():
        while not stop.is_set():
            frame=camera.capture_array('main');ok,jpeg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,90])
            if ok:
                with condition:state.update(jpeg=jpeg.tobytes(),sequence=state['sequence']+1);condition.notify_all()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path=='/':
                self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b'<img src="/stream.mjpg">');return
            if self.path!='/stream.mjpg':self.send_error(404);return
            self.connection.settimeout(5)
            self.send_response(200);self.send_header('Content-Type','multipart/x-mixed-replace; boundary=frame');self.end_headers();sequence=-1
            try:
                while not stop.is_set():
                    with condition:
                        condition.wait_for(lambda:state['sequence']!=sequence or stop.is_set(),timeout=3)
                        data=state['jpeg'];sequence=state['sequence']
                    if data:self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(data)).encode()+b'\r\n\r\n'+data+b'\r\n')
            except (OSError,TimeoutError):pass
        def log_message(self,*args):pass
    thread=threading.Thread(target=capture,daemon=True);thread.start();server=ThreadingHTTPServer(('0.0.0.0',args.port),Handler);server.daemon_threads=True
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:stop.set();server.server_close();thread.join(3);camera.stop();camera.close()
if __name__=='__main__':main()
