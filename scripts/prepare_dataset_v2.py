"""Traffic dataset audit and session/similarity grouped YOLO export."""
from __future__ import annotations
import argparse,json,shutil,zipfile,hashlib,random
from pathlib import Path
from datetime import datetime
from collections import Counter
import cv2
import yaml
from traffic_classes import NAMES


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('datasets/traffic_signs'))
    parser.add_argument('--output',type=Path,default=Path('outputs/traffic_preparation'))
    parser.add_argument('--export',action='store_true')
    parser.add_argument('--split-policy',choices=['session','burst'],default='session',help='burst permits shared sessions; keeps consecutive five-frame blocks and near-hash pairs together')
    parser.add_argument('--allow-unreviewed',action='store_true')
    args=parser.parse_args();root=args.source.resolve();out=args.output.resolve()
    if root==out or root in out.parents:raise ValueError('Output must be outside source')
    rows=[];issues=[];images_seen=set();annotations_seen=set()
    for file in sorted((root/'raw').glob('*/metadata.jsonl')):
        for line in file.read_text(encoding='utf-8').splitlines():
            if not line.strip():continue
            m=json.loads(line);image=(file.parent/m['image']).resolve();image.relative_to(root)
            ann=root/'annotations'/file.parent.name/(image.stem+'.json');annotations_seen.add(ann.resolve());images_seen.add(image)
            if not image.is_file():issues.append([str(image),'missing_image']);continue
            frame=cv2.imread(str(image))
            if frame is None:issues.append([str(image),'corrupt_image']);continue
            if not ann.is_file():issues.append([str(image),'missing_annotation']);continue
            d=json.loads(ann.read_text(encoding='utf-8'));boxes=d.get('boxes',[])
            if not d.get('reviewed') and not args.allow_unreviewed:issues.append([str(image),'unreviewed'])
            background=m.get('image_mode')=='background' or d.get('background_confirmed',False)
            if not boxes and not background:issues.append([str(image),'empty_object_annotation'])
            if boxes and background:issues.append([str(image),'background_with_boxes'])
            for b in boxes:
                cid=b.get('class_id');xy=b.get('xyxy',[])
                import math
                if type(cid)!=int or cid not in range(len(NAMES)) or len(xy)!=4 or not all(isinstance(v,(float,int)) and math.isfinite(v) for v in xy) or not (0<=xy[0]<xy[2]<=1 and 0<=xy[1]<xy[3]<=1):issues.append([str(image),'invalid_box'])
            gray=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(8,8));bits=gray>=gray.mean();ah=sum(int(v)<<i for i,v in enumerate(bits.flat))
            rows.append(dict(image=str(image),annotation=str(ann),session=m['session_id'],boxes=boxes,background=background,reviewed=d.get('reviewed',False),hash=hashlib.sha256(image.read_bytes()).hexdigest(),ahash=ah))
    for image in (root/'raw').rglob('*'):
        if image.suffix.lower() in ('.jpg','.png','.jpeg') and image.resolve() not in images_seen:issues.append([str(image),'image_without_metadata'])
    for ann in (root/'annotations').rglob('*.json'):
        if ann.resolve() not in annotations_seen:issues.append([str(ann),'annotation_without_metadata'])
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    pairs=[]
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            near=(a['ahash']^b['ahash']).bit_count()<=6
            if near:pairs.append([j,i])
            if (args.split_policy=='session' and a['session']==b['session']) or (args.split_policy=='burst' and a['session']==b['session'] and i//5==j//5) or a['hash']==b['hash'] or near:parent[find(i)]=find(j)
    groups={}
    for i in range(len(rows)):groups.setdefault(find(i),[]).append(i)
    counts=Counter(NAMES[b['class_id']] for r in rows for b in r['boxes'] if type(b.get('class_id'))==int and b['class_id'] in range(len(NAMES)))
    report=dict(images=len(rows),classes=dict(counts),background=sum(r['background'] for r in rows),reviewed=sum(r['reviewed'] for r in rows),issues=issues,near_pairs=pairs,groups=[len(g) for g in groups.values()],split_policy=args.split_policy,limitations='Hash grouping is heuristic. Burst policy shares sessions and physical signs across splits: metrics may be optimistic and do not establish unseen-scene generalization.')
    if not rows:issues.append(['dataset','no_images'])
    if len(groups)<3:issues.append(['split','need_at_least_three_split_groups'])
    missing=[n for n in NAMES if not counts[n]]
    if missing:issues.append(['classes','missing: '+','.join(missing)])
    run=out/datetime.now().strftime('%Y%m%d_%H%M%S_%f');run.mkdir(parents=True)
    if args.export and not issues:
        import numpy as np
        vectors=np.array([[1]+[int(c in {b['class_id'] for b in r['boxes']}) for c in range(len(NAMES))]+[int(r['background'])] for r in rows],dtype=float)
        grouped=list(groups.values());gv=np.array([vectors[g].sum(axis=0) for g in grouped])
        targets=np.array([.7,.2,.1])[:,None]*vectors.sum(axis=0)
        weights=np.array([100]+[1]*len(NAMES)+[1])
        def score(counts):
            cost=float(np.sum(weights*((counts-targets)/np.maximum(targets,1))**2))
            # Avoid tiny test/validation support when group structure permits.
            cost+=float(np.sum(np.maximum(0,np.minimum(targets[1:,1:-1],8)-counts[1:,1:-1])**2))*5
            cost+=float(np.sum(np.maximum(0, targets[0,7:10]-counts[0,7:10])**2))*10; return cost
        rng=np.random.default_rng(42);best=None
        for trial in range(80):
            order=np.argsort(-gv[:,0]*(1+rng.uniform(-.3,.3,len(grouped))))
            assigned=np.zeros(len(grouped),dtype=int);counts=np.zeros_like(targets)
            for g in order:
                options=[]
                for k in range(3):
                    candidate=counts.copy();candidate[k]+=gv[g];options.append(score(candidate))
                k=int(np.argmin(options));assigned[g]=k;counts[k]+=gv[g]
            for _ in range(12):
                improved=False
                for g in rng.permutation(len(grouped)):
                    old=assigned[g];current=score(counts)
                    for k in range(3):
                        if k==old:continue
                        candidate=counts.copy();candidate[old]-=gv[g];candidate[k]+=gv[g]
                        if score(candidate)<current-1e-9:
                            assigned[g]=k;counts=candidate;improved=True;break
                if not improved:break
            cost=score(counts)
            if best is None or cost<best[0]:best=(cost,assigned.copy())
        splits={name:[] for name in ('train','val','test')}
        for g,k in zip(grouped,best[1]):splits[list(splits)[k]].extend(g)
        assert sorted(i for ids in splits.values() for i in ids)==list(range(len(rows)))
        membership={i:k for k,ids in splits.items() for i in ids}
        assert all(membership[a]==membership[b] for a,b in pairs)
        report['balancing']='seed42 grouped image/class/background objective; no groups split'
        dest=run/'traffic_signs_yolo';dest.mkdir();manifest=[]
        for split,indices in splits.items():
            (dest/'images'/split).mkdir(parents=True);(dest/'labels'/split).mkdir(parents=True)
            for i in indices:
                r=rows[i];source=Path(r['image']);name=r['session']+'__'+source.name
                shutil.copy2(source,dest/'images'/split/name)
                lines=[]
                for b in r['boxes']:
                    x1,y1,x2,y2=b['xyxy'];lines.append(f"{b['class_id']} {(x1+x2)/2:.8f} {(y1+y2)/2:.8f} {x2-x1:.8f} {y2-y1:.8f}")
                (dest/'labels'/split/(Path(name).stem+'.txt')).write_text('\n'.join(lines)+('\n' if lines else ''),encoding='utf-8')
                manifest.append(dict(image=r['image'],split=split,sha256=r['hash']))
        report['split_counts']={s:len(v) for s,v in splits.items()}
        report['split_class_images']={s:dict(Counter(NAMES[c] for i in ids for c in {b['class_id'] for b in rows[i]['boxes']})) for s,ids in splits.items()}
        report['split_ratios']={s:len(v)/len(rows) for s,v in splits.items()}
        (dest/'data.yaml').write_text(yaml.safe_dump(dict(train='images/train',val='images/val',test='images/test',nc=len(NAMES),names=dict(enumerate(NAMES))),sort_keys=False),encoding='utf-8')
        (dest/'split_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        (dest/'preparation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        with zipfile.ZipFile(dest.with_suffix('.zip'),'x',zipfile.ZIP_DEFLATED) as z:
            for f in dest.rglob('*'):
                if f.is_file():z.write(f,f.relative_to(dest))
        with zipfile.ZipFile(dest.with_suffix('.zip')) as z:assert z.testzip() is None
        print('ZIP:',dest.with_suffix('.zip'))
    (run/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
    return 2 if issues else 0
if __name__=='__main__':raise SystemExit(main())

