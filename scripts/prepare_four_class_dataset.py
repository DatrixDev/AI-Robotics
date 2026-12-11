"""Four-class export for known objects/new views; supplemental split policy."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import argparse
import json
import zipfile
import cv2
import numpy as np
import prepare_dataset as base


def features(root, rows):
    hashes, thumbs, metadata = [], [], []
    for row in rows:
        image = cv2.imread(str(root/row['image']))
        if image is None:
            raise ValueError('Cannot decode '+row['image'])
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        dct = cv2.dct(cv2.resize(gray,(32,32)).astype(np.float32))[:8,:8].flatten()
        bits = dct > np.median(dct[1:]);bits[0]=False
        hashes.append(sum(int(b)<<i for i,b in enumerate(bits)))
        thumbs.append(cv2.resize(image,(32,32)).astype(np.float32)/255)
        metadata.append(json.loads((root/row['annotation']).read_text(encoding='utf-8'))['metadata'])
    return hashes,np.array(thumbs),metadata


def build_groups(root,rows):
    hashes,thumbs,metadata=features(root,rows)
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    def join(i,j):parent[find(i)]=find(j)
    edges=[]
    # Small consecutive bursts stay together. A burst is bounded by capture group,
    # at most five frames, and no inter-frame gap over ten seconds.
    burst=[];last=None
    for i,m in enumerate(metadata):
        now=datetime.fromisoformat(m['captured_at'])
        key=(m['session_id'],m['capture_group_id'])
        if last is None or key!=last[0] or (now-last[1]).total_seconds()>10 or len(burst)>=5:
            burst=[]
        if burst:join(burst[0],i)
        burst.append(i);last=(key,now)
    for i in range(len(rows)):
        for j in range(i):
            distance=(hashes[i]^hashes[j]).bit_count()
            rmse=float(np.sqrt(np.mean((thumbs[i]-thumbs[j])**2)))
            # Conservative union of perceptual and low-resolution pixel signals.
            if rows[i]['sha256']==rows[j]['sha256'] or distance<=8 or rmse<=.07 or (distance<=16 and (int(metadata[i]['average_hash'],16)^int(metadata[j]['average_hash'],16)).bit_count()<=6):
                join(i,j);edges.append((j,i,distance,rmse))
    groups={}
    for i in range(len(rows)):groups.setdefault(find(i),[]).append(i)
    return list(groups.values()),edges,hashes,thumbs,metadata


def allocate(rows,groups,metadata,seed=42):
    # Balance image totals, class presence and scene modes, without breaking groups.
    vectors=[]
    for row,m in zip(rows,metadata):
        ids={b['class_id'] for b in row['boxes']}
        vectors.append([1]+[int(c in ids) for c in range(4)]+[int(row['background']),int(m['image_mode']=='multi_object')])
    vectors=np.array(vectors,dtype=float)
    gv=np.array([vectors[g].sum(axis=0) for g in groups]);total=vectors.sum(axis=0)
    target=np.array([.7,.2,.1])[:,None]*total
    def score(counts):return float(np.sum(((counts-target)/np.maximum(target,1))**2 * np.array([15,1,1,1,1,1,1])))
    rng=np.random.default_rng(seed);best=None
    for trial in range(120):
        order=np.argsort(-gv[:,0]*(1+rng.uniform(-.25,.25,len(groups))))
        counts=np.zeros_like(target);assignment=np.zeros(len(groups),dtype=int)
        for g in order:
            costs=[]
            for s in range(3):
                candidate=counts.copy();candidate[s]+=gv[g];costs.append(score(candidate))
            s=int(np.argmin(costs));assignment[g]=s;counts[s]+=gv[g]
        for _ in range(15):
            improved=False
            for g in rng.permutation(len(groups)):
                old=assignment[g];current=score(counts)
                for s in range(3):
                    if s==old:continue
                    candidate=counts.copy();candidate[old]-=gv[g];candidate[s]+=gv[g]
                    if score(candidate)<current-1e-10:
                        counts=candidate;assignment[g]=s;improved=True;break
            if not improved:break
        if np.any(counts[:,:5]==0):continue
        cost=score(counts)
        if best is None or cost<best[0]:best=(cost,assignment.copy(),counts.copy())
    if best is None:raise ValueError('No split with all four classes in each partition.')
    splits={s:[] for s in ('train','val','test')}
    for g,s in zip(groups,best[1]):splits[list(splits)[s]].extend(g)
    return splits


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('datasets/sorting_objects'))
    parser.add_argument('--output',type=Path,default=Path('outputs/dataset_preparation'))
    args=parser.parse_args();root=args.source.resolve()
    out=args.output.resolve()
    if out==root or root in out.parents:raise ValueError('Output must be outside source')
    run=out/('four_class_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'));run.mkdir(parents=True)
    original=base.snapshot(root,run)
    audit,rows=base.audit(root)
    if any(i['severity']=='error' for i in audit['issues']):raise ValueError('Structural label errors; see source audit')
    if any(b['class_id']>=4 for r in rows for b in r['boxes']):raise ValueError('Four-class export cannot discard ball annotations')
    groups,edges,hashes,thumbs,metadata=build_groups(root,rows)
    splits=allocate(rows,groups,metadata)
    membership={i:s for s,indices in splits.items() for i in indices}
    assert len(membership)==len(rows)
    assert all(membership[a]==membership[b] for a,b,_,_ in edges)
    cross=[]
    for i in range(len(rows)):
        for j in range(i):
            if membership[i]!=membership[j]:
                distance=(hashes[i]^hashes[j]).bit_count()
                rmse=float(np.sqrt(np.mean((thumbs[i]-thumbs[j])**2)))
                cross.append((distance,rmse,j,i))
    stats={}
    for s,indices in splits.items():
        stats[s]={'images':len(indices),'ratio':len(indices)/len(rows),'background':sum(rows[i]['background'] for i in indices),'objects':dict(Counter(base.CLASSES[b['class_id']] for i in indices for b in rows[i]['boxes']))}
    if any(abs(stats[s]['ratio']-ratio)>.05 for s,ratio in base.RATIOS.items()):raise ValueError('Split differs over five percentage points')
    destination=run/'sorting_objects_4class'
    base.export(root,destination,rows,splits)
    # Modify only exported configuration; global source class map stays five classes.
    (destination/'data.yaml').write_text('path: /content/sorting_objects_4class\ntrain: images/train\nval: images/val\ntest: images/test\nnc: 4\nnames:\n  0: cube\n  1: bottle\n  2: box\n  3: can\n',encoding='utf-8')
    report={'policy':'known objects, new views; shared objects/sessions permitted','seed':42,'images':len(rows),'classes':list(base.CLASSES[:4]),'group_sizes':sorted(map(len,groups),reverse=True),'similarity_edges':len(edges),'cross_split_flagged_pairs':0,'minimum_cross_phash_distance':min(x[0] for x in cross),'minimum_cross_thumbnail_rmse':min(x[1] for x in cross),'splits':stats,'remaining_warning_counts':audit['issue_counts'],'limitations':['Not an unseen-object or unseen-session benchmark.','Perceptual hashes and thumbnails cannot prove semantic independence; shared background and nearby views can inflate scores.','37 metadata-count warnings and 11 overlap candidates retained as user-reviewed source labels, not automatically repaired.'],'nearest_cross_pairs':[dict(a=rows[a]['image'],b=rows[b]['image'],phash_distance=d,rmse=r) for d,r,a,b in sorted(cross)[:30]]}
    for row_index,row in enumerate(rows):row['split_group']=next(k for k,g in enumerate(groups) if row_index in g)
    (destination/'group_manifest.json').write_text(json.dumps([{'image':r['image'],'group':r['split_group'],'split':membership[i],'capture_group':metadata[i]['capture_group_id']} for i,r in enumerate(rows)],indent=2),encoding='utf-8')
    (destination/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    (destination/'preparation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (destination/'COLAB_README.txt').write_text('Extract ZIP to /content/sorting_objects_4class. Set teacher notebook YAML_PATH="/content/sorting_objects_4class/data.yaml". Keep model YOLOv10n. Choose batch for GPU memory; teacher batch=256 is not a safe default. This export contains four classes only. Test is reserved for final evaluation. See preparation_report.json for limitations. No training has been run.\n',encoding='utf-8')
    for s,indices in splits.items():
        for i in indices:
            name=f"{rows[i]['session']}__{Path(rows[i]['image']).name}"
            assert base.digest(root/rows[i]['image'])==base.digest(destination/'images'/s/name)
            assert base.digest((root/rows[i]['annotation']).with_suffix('.txt'))==base.digest(destination/'labels'/s/(Path(name).stem+'.txt'))
    assert base.inventory(root)==original
    with zipfile.ZipFile(destination.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for file in sorted(destination.rglob('*')):
            if file.is_file():z.write(file,file.relative_to(destination))
    with zipfile.ZipFile(destination.with_suffix('.zip')) as z:
        assert z.testzip() is None
        for file in destination.rglob('*'):
            if file.is_file():assert z.read(file.relative_to(destination).as_posix())==file.read_bytes()
    print(json.dumps(report,indent=2));print('EXPORT',destination)

if __name__=='__main__':main()
