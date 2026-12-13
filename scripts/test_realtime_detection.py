import unittest,time,threading
import numpy as np
from realtime_detection import validate_names,convert_boxes,InferenceWorker

class DetectionTests(unittest.TestCase):
    def test_metadata_mapping(self):
        names=validate_names({0:'stop',1:'turn_right',2:'go_straight',3:'min_speed_40',4:'max_speed_20',5:'turn_left'})
        d=convert_boxes([[10,20,30,60,.8,0]],names,100,100)[0]
        self.assertEqual(d.system_class_id,5);self.assertEqual(d.center_xy,(20,40))
        with self.assertRaises(ValueError):validate_names({0:'person'})
    def test_invalid_output(self):
        names=validate_names(['turn_left','turn_right','go_straight','min_speed_40','max_speed_20','stop'])
        for row in [[0,0,1,1,.8,6],[0,0,1,1,float('nan'),0],[-1,0,1,1,.8,0]]:
            with self.assertRaises(ValueError):convert_boxes([row],names,100,100)
        self.assertEqual(convert_boxes([],names,100,100),())
    def test_bounded_queue_toggle(self):
        entered=threading.Event();release=threading.Event();calls=[]
        class Fake:
            def predict(self,frame,fid,stamp,confidence):
                calls.append(fid);entered.set();release.wait(2);return fid
        w=InferenceWorker(Fake)
        try:
            w.submit(np.zeros((2,2,3)),1,time.monotonic());self.assertTrue(entered.wait(1))
            for i in range(2,20):w.submit(np.zeros((2,2,3)),i,time.monotonic())
            self.assertEqual(w.pending[1],19)
            w.configure(False,.3);release.set();time.sleep(.05)
            self.assertIsNone(w.poll());self.assertEqual(calls,[1])
            w.configure(True,.7);w.submit(np.zeros((2,2,3)),20,time.monotonic())
            deadline=time.monotonic()+2;packet=None
            while packet is None and time.monotonic()<deadline:packet=w.poll();time.sleep(.005)
            self.assertEqual(packet[1],20)
        finally:release.set();self.assertTrue(w.close())
    def test_worker_failure(self):
        def fail():raise RuntimeError('checkpoint failed')
        w=InferenceWorker(fail)
        self.assertTrue(w.close());self.assertIn('checkpoint failed',w.error)

if __name__=='__main__':unittest.main()
