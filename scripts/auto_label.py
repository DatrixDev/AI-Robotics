import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

from traffic_classes import NAMES
CLASSES = list(NAMES)
from traffic_classes import ITEMS
PROMPTS = [item['prompt'] for item in ITEMS]

def candidate_classes(record):
    return list(range(len(CLASSES))) if record.get('image_mode') == 'multi_object' else record['class_ids']


def write_result(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, indent=2), encoding='utf-8')
    temporary.replace(path)
    rows = []
    for box in result['boxes']:
        x1, y1, x2, y2 = box['xyxy']
        rows.append(f"{box['class_id']} {(x1+x2)/2:.8f} {(y1+y2)/2:.8f} {x2-x1:.8f} {y2-y1:.8f}")
    temporary = path.with_suffix('.txt.tmp')
    temporary.write_text('\n'.join(rows) + ('\n' if rows else ''), encoding='utf-8')
    temporary.replace(path.with_suffix('.txt'))


def refill_allowed(data):
    return data.get("boxes") == [] and not data.get("reviewed") and not data.get("background_confirmed")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=Path('datasets/traffic_signs/raw'))
    parser.add_argument('--output', type=Path, default=Path('datasets/traffic_signs/annotations'))
    parser.add_argument('--manual', action='store_true', help='Create empty review records without downloading a model')
    parser.add_argument('--fill-empty-unreviewed', action='store_true', help='Back up and refill only empty unreviewed records')
    parser.add_argument('--device', default='auto')
    parser.add_argument('--threshold', type=float, default=0.25)
    parser.add_argument('--review-threshold', type=float, default=0.45)
    args = parser.parse_args()
    if not 0 < args.threshold <= args.review_threshold <= 1:
        parser.error('Require 0 < threshold <= review-threshold <= 1')
    if args.manual and args.fill_empty_unreviewed:
        parser.error("Do not combine --manual and --fill-empty-unreviewed")
    backup = Path("outputs/auto_label_backups") / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    detector = None
    for metadata in sorted(args.raw.glob('*/metadata.jsonl')):
        for line in metadata.read_text(encoding='utf-8').splitlines():
            record = json.loads(line)
            image_path = (metadata.parent / record['image']).resolve()
            image_path.relative_to(args.raw.resolve())
            destination = args.output / metadata.parent.name / (image_path.stem + '.json')
            original = destination.read_bytes() if destination.exists() else None
            if original is not None:
                previous = json.loads(original)
                if not args.fill_empty_unreviewed or not refill_allowed(previous) or record['image_mode'] == 'background':
                    continue

            expected = candidate_classes(record)
            if any(type(cid) is not int or cid not in range(len(CLASSES)) for cid in expected):
                raise ValueError(f'Invalid class IDs: {metadata}')
            background = record['image_mode'] == 'background'
            if background and expected:
                raise ValueError('Background metadata contains classes')
            boxes = []
            if not background and not args.manual:
                if not expected:
                    raise ValueError('Object image has no expected classes')
                if detector is None:
                    import torch
                    from PIL import Image
                    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
                    device = ('cuda' if torch.cuda.is_available() else 'cpu') if args.device == 'auto' else args.device
                    processor = AutoProcessor.from_pretrained('IDEA-Research/grounding-dino-tiny')
                    detector = AutoModelForZeroShotObjectDetection.from_pretrained('IDEA-Research/grounding-dino-tiny').to(device).eval()
                with Image.open(image_path) as source:
                    image = source.convert('RGB')
                width, height = image.size
                for cid in expected:
                    inputs = processor(images=image, text=PROMPTS[cid], return_tensors='pt').to(device)
                    with torch.inference_mode():
                        outputs = detector(**inputs)
                    result = processor.post_process_grounded_object_detection(outputs, inputs.input_ids, threshold=args.threshold, text_threshold=0.25, target_sizes=[(height, width)])[0]
                    for coordinates, score in zip(result['boxes'].tolist(), result['scores'].tolist()):
                        x1, y1, x2, y2 = coordinates
                        normalized = [max(0, min(1, x1/width)), max(0, min(1, y1/height)), max(0, min(1, x2/width)), max(0, min(1, y2/height))]
                        if normalized[2] > normalized[0] and normalized[3] > normalized[1]:
                            boxes.append(dict(class_id=cid, xyxy=normalized, confidence=score))
            reasons = ['verify_traffic_class_manually'] if not background else []
            for cid in ([] if record.get('image_mode') == 'multi_object' else expected):
                count = sum(box['class_id'] == cid for box in boxes)
                minimum = max(1, len(record.get('object_ids_by_class', {}).get(CLASSES[cid], [])))
                if count < minimum:
                    reasons.append(f'missing_count_{CLASSES[cid]}')
            if any(box['confidence'] < args.review_threshold for box in boxes):
                reasons.append('low_confidence')
            if original is not None:
                if destination.read_bytes() != original:
                    raise RuntimeError(f'Annotation changed externally: {destination}')
                saved = backup / destination.relative_to(args.output)
                saved.parent.mkdir(parents=True, exist_ok=True)
                saved.write_bytes(original)
                if destination.with_suffix('.txt').exists():
                    shutil.copy2(destination.with_suffix('.txt'), saved.with_suffix('.txt'))
                print('BACKUP:', saved)
            write_result(destination, dict(image=str(image_path), metadata=record, boxes=boxes, reviewed=False, reasons=reasons, model='IDEA-Research/grounding-dino-tiny'))
            print(destination, reasons)


if __name__ == '__main__':
    main()
