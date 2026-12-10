import sys, tempfile, unittest, json, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_dataset as p

class PreparationTests(unittest.TestCase):
    def test_invalid_boxes(self):
        for box, reason in [({'class_id':5,'xyxy':[0,0,1,1]},'invalid_class_id'),({'class_id':0,'xyxy':[0,0,float('nan'),1]},'invalid_coordinates'),({'class_id':0,'xyxy':[0,0,0,1]},'degenerate_box'),({'class_id':0,'xyxy':[-.1,0,1,1]},'out_of_bounds')]:
            self.assertEqual(p.box_problem(box),reason)
        self.assertIsNone(p.box_problem({'class_id':4,'xyxy':[0,0,1,1]}))
    def test_transitive_leakage(self):
        rows=[dict(session='a',object_ids=['x'],sha256='1'),dict(session='b',object_ids=['x','y'],sha256='2'),dict(session='c',object_ids=['y'],sha256='3'),dict(session='d',object_ids=[],sha256='4')]
        self.assertEqual([len(g) for g in p.components(rows)],[3,1])
        with self.assertRaises(ValueError):p.split_groups(rows)
    def test_split(self):
        rows=[dict(session=str(i),object_ids=[str(i)],sha256=str(i)) for i in range(100)]
        splits=p.split_groups(rows)
        self.assertEqual({k:len(v) for k,v in splits.items()},{'train':70,'val':20,'test':10})
        self.assertEqual(sorted(i for v in splits.values() for i in v),list(range(100)))
        self.assertEqual(splits,p.split_groups(rows))
    def test_snapshot_export_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'source';root.mkdir();out=Path(temp)/'backup';out.mkdir()
            (root/'image.jpg').write_bytes(b'fixture');(root/'label.txt').write_text('4 0.5 0.5 1 1\n')
            original=p.snapshot(root,out)
            rows=[dict(session='s',image='image.jpg',annotation='label.json',object_ids=['ball_1'],sha256=p.digest(root/'image.jpg'),boxes=[])]
            p.export(root,Path(temp)/'export',rows,{'train':[0],'val':[],'test':[]})
            self.assertEqual(p.inventory(root),original)
            self.assertEqual((Path(temp)/'export/labels/train/s__image.txt').read_bytes(),(root/'label.txt').read_bytes())
            self.assertIn('4: ball',(Path(temp)/'export/data.yaml').read_text())
            with zipfile.ZipFile(Path(temp)/'export.zip') as z:self.assertIsNone(z.testzip())
    def test_conversion_overlap(self):
        self.assertEqual(p.yolo_rows([{'class_id':2,'xyxy':[.1,.2,.5,.8]}])[0][:3],[2,.3,.5])
        self.assertEqual(p.overlap([0,0,1,1],[0,0,1,1]),(1,1))

if __name__=='__main__':unittest.main()
