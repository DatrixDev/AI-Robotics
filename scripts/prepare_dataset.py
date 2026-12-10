"""Phase 4C: read-only audit, leakage-safe split and optional YOLO export.
KIẾN THỨC BỔ SUNG: checks, snapshots and connected-component grouping.
Uses standard library only. Never calls an inference model or edits sources.
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import zipfile

CLASSES = ('cube', 'bottle', 'box', 'can', 'ball')
RATIOS = {'train': .7, 'val': .2, 'test': .1}


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob('*')) if p.is_file()}


def snapshot(root: Path, destination: Path) -> dict[str, str]:
    before = inventory(root)
    with zipfile.ZipFile(destination / 'dataset_backup.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for name in before:
            archive.write(root / name, name)
    with zipfile.ZipFile(destination / 'dataset_backup.zip') as archive:
        copied = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}
    if copied != before or inventory(root) != before:
        raise RuntimeError('Dataset changed during backup; stop and save/close the reviewer.')
    (destination / 'source_sha256.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
    return before


def box_problem(box: dict) -> str | None:
    if type(box.get('class_id')) is not int or box['class_id'] not in range(5):
        return 'invalid_class_id'
    xy = box.get('xyxy')
    if not isinstance(xy, list) or len(xy) != 4 or any(type(v) not in (int, float) or not math.isfinite(v) for v in xy):
        return 'invalid_coordinates'
    x1, y1, x2, y2 = xy
    if x2 <= x1 or y2 <= y1:
        return 'degenerate_box'
    if not all(0 <= v <= 1 for v in xy):
        return 'out_of_bounds'
    return None


def overlap(a: list[float], b: list[float]) -> tuple[float, float]:
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    aa, ab = (a[2]-a[0])*(a[3]-a[1]), (b[2]-b[0])*(b[3]-b[1])
    return intersection/(aa+ab-intersection), intersection/min(aa, ab)


def yolo_rows(boxes: list[dict]) -> list[list[float]]:
    return [[b['class_id'], (b['xyxy'][0]+b['xyxy'][2])/2, (b['xyxy'][1]+b['xyxy'][3])/2,
             b['xyxy'][2]-b['xyxy'][0], b['xyxy'][3]-b['xyxy'][1]] for b in boxes]


def components(rows: list[dict]) -> list[list[int]]:
    """Transitive union on global physical IDs, sessions and identical image bytes."""
    parent = list(range(len(rows)))
    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    owners: dict[str, int] = {}
    for i, row in enumerate(rows):
        keys = ['session:'+row['session'], 'image:'+row['sha256']]
        keys += ['object:'+x for x in row['object_ids']]
        for key in keys:
            if key in owners:
                parent[find(i)] = find(owners[key])
            else:
                owners[key] = i
    groups: dict[int, list[int]] = {}
    for i in range(len(rows)):
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values(), key=lambda g: (-len(g), g[0]))


def split_groups(rows: list[dict], seed: int = 42) -> dict[str, list[int]]:
    groups = components(rows)
    if len(groups) < 3:
        raise ValueError(f'Only {len(groups)} independent groups; cannot create three nonempty splits.')
    rng = random.Random(seed)
    rng.shuffle(groups)
    groups.sort(key=len, reverse=True)
    splits: dict[str, list[int]] = {name: [] for name in RATIOS}
    targets = {name: len(rows)*ratio for name, ratio in RATIOS.items()}
    for pos, group in enumerate(groups):
        empty = [name for name, ids in splits.items() if not ids]
        choices = empty if len(groups)-pos == len(empty) else list(splits)
        name = min(choices, key=lambda name: sum((len(ids)+(len(group) if k == name else 0)-targets[k])**2 for k, ids in splits.items()))
        splits[name].extend(group)
    return splits


def audit(root: Path) -> tuple[dict, list[dict]]:
    rows, issues = [], []
    def issue(code: str, image: str, detail: object = None, severity: str = 'error') -> None:
        issues.append(dict(code=code, image=image, detail=detail, severity=severity))
    referenced_images, referenced_json = set(), set()
    reviewed = legacy_warnings = backgrounds = 0
    image_counts, object_counts = Counter(), Counter()
    for metadata_path in sorted((root/'raw').glob('*/metadata.jsonl')):
        for line_number, line in enumerate(metadata_path.read_text(encoding='utf-8').splitlines(), 1):
            if not line.strip():
                continue
            try:
                metadata = json.loads(line)
                image = (metadata_path.parent/metadata['image']).resolve()
                image.relative_to((root/'raw').resolve())
                session = metadata['session_id']
                if not isinstance(session, str) or not session:
                    raise ValueError('Missing session_id')
                name = image.relative_to(root).as_posix()
                ann = root/'annotations'/metadata_path.parent.name/(image.stem+'.json')
                if name in referenced_images:
                    issue('duplicate_metadata', name)
                referenced_images.add(name)
                referenced_json.add(ann.resolve())
                if not image.is_file():
                    issue('missing_image', name)
                    continue
                if not ann.is_file():
                    issue('missing_annotation', name)
                    continue
                data = json.loads(ann.read_text(encoding='utf-8'))
                if data.get('metadata') != metadata:
                    issue('metadata_mismatch', name)
                if Path(data.get('image', '')).resolve() != image:
                    issue('annotation_image_mismatch', name)
                boxes = data['boxes']
                if not isinstance(boxes, list) or any(not isinstance(b, dict) for b in boxes):
                    raise ValueError('boxes must be a list of dictionaries')
                reviewed += bool(data.get('reviewed'))
                legacy_warnings += bool(data.get('reasons'))
                background = metadata.get('image_mode') == 'background'
                if background and not boxes:
                    backgrounds += 1
                elif background:
                    issue('background_has_boxes', name)
                elif not boxes:
                    issue('object_image_empty', name)
                ids = sorted({str(x) for values in metadata.get('object_ids_by_class', {}).values() for x in values})
                if not background and not ids:
                    issue('missing_object_ids', name)
                valid = []
                for i, box in enumerate(boxes):
                    problem = box_problem(box)
                    if problem:
                        issue(problem, name, {'box': i})
                    else:
                        valid.append((i, box))
                        object_counts[box['class_id']] += 1
                image_counts.update(set(b['class_id'] for _, b in valid))
                for pos, (i, a) in enumerate(valid):
                    for j, b in valid[pos+1:]:
                        if a['class_id'] == b['class_id']:
                            iou, containment = overlap(a['xyxy'], b['xyxy'])
                            if a['xyxy'] == b['xyxy']:
                                issue('exact_duplicate_box', name, [i, j])
                            elif iou >= .7 or containment >= .9:
                                issue('possible_duplicate_box', name, dict(boxes=[i,j], iou=iou, containment=containment), 'warning')
                for cid in metadata.get('class_ids', []):
                    if type(cid) is not int or cid not in range(5):
                        issue('invalid_metadata_class', name, cid)
                        continue
                    minimum = max(1, len(metadata.get('object_ids_by_class', {}).get(CLASSES[cid], [])))
                    actual = sum(b['class_id'] == cid for _, b in valid)
                    if actual < minimum:
                        issue('expected_count_mismatch', name, dict(class_id=cid, expected=minimum, actual=actual), 'warning')
                txt = ann.with_suffix('.txt')
                if not txt.exists():
                    issue('missing_yolo_label', name)
                elif len(valid) == len(boxes):
                    try:
                        existing = [[float(v) for v in s.split()] for s in txt.read_text(encoding='utf-8').splitlines() if s.strip()]
                        expected = yolo_rows(boxes)
                        if len(existing) != len(expected) or any(len(a) != 5 or any(abs(x-y)>1e-7 for x,y in zip(a,b)) for a,b in zip(existing,expected)):
                            issue('json_txt_disagree', name)
                        if any(len(a) != 5 or not all(math.isfinite(v) for v in a) for a in existing):
                            issue('invalid_yolo_label', name)
                    except ValueError:
                        issue('invalid_yolo_label', name)
                rows.append(dict(image=name, annotation=ann.relative_to(root).as_posix(), session=session, object_ids=ids,
                                 sha256=digest(image), boxes=boxes, reviewed=bool(data.get('reviewed')), background=background))
            except (KeyError, ValueError, TypeError, OSError) as exc:
                issue('malformed_record', str(metadata_path), f'line {line_number}: {exc}')
    for p in (root/'raw').rglob('*'):
        if p.suffix.lower() in ('.jpg','.jpeg','.png','.bmp') and p.relative_to(root).as_posix() not in referenced_images:
            issue('image_without_metadata', p.relative_to(root).as_posix())
    for p in (root/'annotations').rglob('*.json'):
        if p.resolve() not in referenced_json:
            issue('orphan_annotation', p.relative_to(root).as_posix())
    groups = components(rows)
    blockers = []
    if not rows:
        blockers.append('No usable metadata records.')
    if any(i['severity']=='error' for i in issues):
        blockers.append('Resolve structural errors manually before export.')
    if any(i['severity']=='warning' for i in issues):
        blockers.append('Inspect actual warnings before export; no automatic label fixes.')
    if len(groups) < 3:
        blockers.append(f'Only {len(groups)} independent groups: 70/20/10 without session/object leakage is impossible.')
    if object_counts[4] == 0:
        blockers.append('ball has zero objects; five-class dataset is incomplete.')
    report = dict(images=len(rows), reviewed=reviewed, unreviewed=len(rows)-reviewed,
                  legacy_warning_images=legacy_warnings, background_empty=backgrounds,
                  classes=[dict(id=i,name=n,images=image_counts[i],objects=object_counts[i]) for i,n in enumerate(CLASSES)],
                  issue_counts=dict(Counter(i['code'] for i in issues)), issues=issues,
                  groups=[dict(images=len(g),sessions=sorted({rows[i]['session'] for i in g}),object_ids=sorted({o for i in g for o in rows[i]['object_ids']})) for g in groups],
                  blockers=blockers)
    return report, rows


def export(root: Path, destination: Path, rows: list[dict], splits: dict[str, list[int]]) -> None:
    destination.mkdir(exist_ok=False)
    manifest = []
    for split, indices in splits.items():
        (destination/'images'/split).mkdir(parents=True)
        (destination/'labels'/split).mkdir(parents=True)
        for i in indices:
            row = rows[i]
            source = root/row['image']
            name = f"{row['session']}__{source.name}"
            shutil.copy2(source, destination/'images'/split/name)
            # Copy the already verified latest saved TXT bytes; never regenerate labels.
            shutil.copy2((root/row['annotation']).with_suffix('.txt'), destination/'labels'/split/(Path(name).stem+'.txt'))
            manifest.append({k:v for k,v in row.items() if k != 'boxes'} | {'split':split, 'export_name':name})
    (destination/'data.yaml').write_text('path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnc: 5\nnames:\n'+''.join(f'  {i}: {name}\n' for i,name in enumerate(CLASSES)),encoding='utf-8')
    (destination/'split_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    with zipfile.ZipFile(destination.with_suffix('.zip'),'x',zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(destination.rglob('*')):
            if p.is_file():
                archive.write(p,p.relative_to(destination))
    with zipfile.ZipFile(destination.with_suffix('.zip')) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('Export ZIP CRC failed')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('datasets/sorting_objects'))
    parser.add_argument('--output', type=Path, default=Path('outputs/dataset_preparation'))
    parser.add_argument('--export', action='store_true', help='Export only if audit has no blockers.')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if not source.is_dir() or output == source or source in output.parents:
        parser.error('Source must exist; output must be outside source.')
    run = output/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    run.mkdir(parents=True, exist_ok=False)
    original = snapshot(source, run)
    report, rows = audit(source)
    report['source'] = str(source)
    report['backup_verified'] = True
    report['exported'] = False
    if not report['blockers']:
        splits = split_groups(rows, args.seed)
        report['split_counts'] = {k:len(v) for k,v in splits.items()}
        report['split_ratios'] = {k:len(v)/len(rows) for k,v in splits.items()}
        if any(abs(len(splits[k])/len(rows)-v) > .05 for k,v in RATIOS.items()):
            report['blockers'].append('Grouped split deviates over 5 percentage points from requested ratios.')
        if args.export and not report['blockers']:
            export(source, run/'yolo_dataset', rows, splits)
            report['exported'] = True
    report['source_unchanged'] = inventory(source) == original
    if not report['source_unchanged']:
        report['blockers'].append('Source changed during run; output is not approved for training.')
    (run/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('issues','source')},indent=2,ensure_ascii=False))
    print('REPORT:',run/'audit.json')
    return 2 if report['blockers'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
