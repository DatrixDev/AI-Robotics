"""Metadata grouping and portable review exchange; no ML dependencies."""
import copy,hashlib,json,math,zipfile
from pathlib import Path
from auto_label import write_result
from traffic_classes import NAMES


def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def group_of(metadata):
    mode=metadata.get('image_mode')
    if mode=='multi_object':return 'multi'
    if mode=='background':return 'background'
    ids=metadata.get('class_ids',[])
    if len(ids)==1 and type(ids[0]) is int and ids[0] in range(len(NAMES)):return str(ids[0])
    raise ValueError('Metadata không xác định được nhóm: '+str(metadata))


def records(root):
    items=[]
    for file in sorted((root/'raw').glob('*/metadata.jsonl')):
        for line in file.read_text(encoding='utf-8').splitlines():
            if not line.strip():continue
            m=json.loads(line);image=(file.parent/m['image']).resolve();image.relative_to(root.resolve())
            ann=root/'annotations'/file.parent.name/(image.stem+'.json')
            items.append(dict(group=group_of(m),metadata=m,image=image,annotation=ann))
    return items


def export_group(root,items,destination):
    project=Path(__file__).resolve().parents[1];manifest={'version':1,'classes':list(NAMES),'items':[]}
    with zipfile.ZipFile(destination,'x',zipfile.ZIP_DEFLATED) as z:
        for item in items:
            ann=item['annotation'];image=item['image']
            if not ann.is_file():raise ValueError('Chưa có annotation: '+str(ann))
            original=json.loads(ann.read_text(encoding='utf-8'));relative=ann.relative_to(root).as_posix();image_rel=image.relative_to(root.resolve()).as_posix()
            portable=copy.deepcopy(original);portable['image']=image_rel
            z.write(image,'dataset/'+image_rel)
            z.writestr('dataset/'+relative,json.dumps(portable,ensure_ascii=False,indent=2))
            if ann.with_suffix('.txt').exists():z.write(ann.with_suffix('.txt'),'dataset/'+str(Path(relative).with_suffix('.txt')).replace('\\','/'))
            manifest['items'].append(dict(annotation=relative,image=image_rel,base=fingerprint(original),portable_base=fingerprint(portable),metadata=item['metadata']))
        sessions={}
        for item in items:sessions.setdefault(item['image'].relative_to(root.resolve()).parts[1],[]).append(item['metadata'])
        for session,values in sessions.items():z.writestr('dataset/raw/'+session+'/metadata.jsonl',''.join(json.dumps(m,ensure_ascii=False)+'\n' for m in values))
        z.writestr('review_manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        for name in ['review_labels.py','review_exchange.py','auto_label.py','traffic_classes.py']:z.write(project/'scripts'/name,'scripts/'+name)
        z.write(project/'configs/traffic_signs.yaml','configs/traffic_signs.yaml')
        z.writestr('REVIEW_WINDOWS.txt','Giải nén toàn bộ ZIP. Cài Python Windows có Tcl/Tk.\npy -m pip install pillow pyyaml\npy scripts/review_labels.py --dataset dataset\nKhông cần torch/DINO; không chạy auto_label.\nSau review: ZIP lại toàn bộ thư mục (bao gồm review_manifest.json và dataset) rồi gửi lại.\n')


def validate(data):
    if not isinstance(data.get('boxes'),list):raise ValueError('boxes phải là list')
    for b in data['boxes']:
        xy=b.get('xyxy',[])
        if type(b.get('class_id')) is not int or b['class_id'] not in range(len(NAMES)) or len(xy)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in xy) or not (0<=xy[0]<xy[2]<=1 and 0<=xy[1]<xy[3]<=1):raise ValueError('Box/class không hợp lệ')


def import_package(root,archive,apply=False):
    changes=[];conflicts=[]
    with zipfile.ZipFile(archive) as z:
        manifests=[n for n in z.namelist() if n.endswith('review_manifest.json')]
        if len(manifests)!=1:raise ValueError('Cần đúng một review_manifest.json')
        prefix=manifests[0][:-len('review_manifest.json')];manifest=json.loads(z.read(manifests[0]))
        if manifest.get('classes')!=list(NAMES):raise ValueError('Class mapping khác')
        seen=set()
        for entry in manifest['items']:
            rel=entry['annotation'];target=(root/rel).resolve();target.relative_to((root/'annotations').resolve())
            if target in seen:raise ValueError('Annotation trùng manifest')
            seen.add(target)
            incoming=json.loads(z.read(prefix+'dataset/'+rel));validate(incoming)
            if not target.exists():conflicts.append(rel+': không có nhãn gốc');continue
            current=json.loads(target.read_text(encoding='utf-8'))
            # Incoming labels may change; immutable provenance is taken from local copy.
            merged=copy.deepcopy(current)
            for key in ['boxes','reviewed','background_confirmed']:
                if key in incoming:merged[key]=incoming[key]
            if merged==current:continue
            if fingerprint(incoming)==entry['portable_base']:
                conflicts.append(rel+': nhãn trong ZIP khác máy chính nhưng trùng mốc xuất ZIP; có thể gói đã được xuất lại sau review. Cần đối chiếu bản ZIP gốc trước khi nhập.')
                continue
            if fingerprint(current)!=entry['base']:conflicts.append(rel+': nhãn máy chính đã thay đổi');continue
            changes.append((target,merged))
    if apply:
        if conflicts:raise ValueError('Có xung đột; không nhập bất kỳ nhãn nào.\n'+'\n'.join(conflicts))
        for target,data in changes:write_result(target,data)
    return changes,conflicts
