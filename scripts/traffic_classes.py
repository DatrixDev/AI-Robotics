"""Shared traffic class configuration; traffic IDs are separate from COCO."""
from pathlib import Path
import yaml
CONFIG = Path(__file__).resolve().parents[1]/'configs/traffic_signs.yaml'
with CONFIG.open(encoding='utf-8-sig') as stream:
    ITEMS = yaml.safe_load(stream)['classes']
if [item['id'] for item in ITEMS] != list(range(len(ITEMS))):
    raise ValueError('Traffic IDs must be contiguous starting at zero')
NAMES = tuple(item['name'] for item in ITEMS)
DISPLAY = tuple(item['display'] for item in ITEMS)
