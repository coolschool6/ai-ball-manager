"""Optional local OCR and Android accessibility-layout readers; never dispatch input."""
import hashlib
import importlib.util
import math
import re
import shutil
import time
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops, ImageStat


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', str(text)).casefold().split())


def doctor():
    return {
        'executables': {name: shutil.which(name) for name in ('adb', 'scrcpy', 'tesseract')},
        'python_modules': {name: importlib.util.find_spec(name) is not None
                           for name in ('PIL', 'rapidocr', 'onnxruntime', 'pydantic')},
        'notes': ['Host inventory only; does not connect or send phone input.',
                  'Use actual model confidence as a heuristic, not measured accuracy.',
                  'Game-rendered screens may have no useful accessibility nodes.']}


def parse_layout(xml, width, height):
    if len(xml) > 5_000_000 or '<!DOCTYPE' in xml or '<!ENTITY' in xml:
        raise ValueError('Unsupported accessibility XML')
    root = ET.fromstring(xml)
    result = []
    for node in root.iter('node'):
        bounds = re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', node.get('bounds', ''))
        if not bounds:
            continue
        x1, y1, x2, y2 = map(int, bounds.groups())
        if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
            continue
        text = node.get('text') or node.get('content-desc') or ''
        if text:
            result.append({'text': text, 'bbox': [x1, y1, x2, y2],
                           'clickable': node.get('clickable') == 'true',
                           'enabled': node.get('enabled') == 'true',
                           'source': 'android_accessibility'})
    return result


def read_layout(android, serial):
    android.require_game(serial)
    frame = android.capture(serial)
    remote = '/data/local/tmp/ai_ball_layout.xml'
    android.shell(serial, 'uiautomator', 'dump', remote)
    xml = android.shell(serial, 'cat', remote)
    android.require_game(serial)
    return {'frame_hash': frame.digest, 'width': frame.width, 'height': frame.height,
            'nodes': parse_layout(xml, frame.width, frame.height),
            'warning': 'Dump may lag the screenshot; verify labels and coordinates in a fresh frame before input.'}


def ocr_image(path, engine=None):
    path = Path(path)
    if not path.is_file():
        raise ValueError('Provide an existing local screenshot')
    if engine is None:
        try:
            from rapidocr import RapidOCR
        except ImportError as exc:
            raise RuntimeError('Install optional OCR requirements in a local environment; see runtime guidance.') from exc
        engine = RapidOCR()
    start = time.monotonic()
    with Image.open(path) as image:
        width, height = image.size
    result = engine(str(path.resolve()))
    spans = []
    texts = getattr(result, 'txts', None)
    boxes = getattr(result, 'boxes', None)
    scores = getattr(result, 'scores', None)
    if texts is not None and boxes is not None and scores is not None:
        for text, points, score in zip(texts, boxes, scores):
            score = float(score)
            if not math.isfinite(score) or not 0 <= score <= 1:
                continue
            xs, ys = [float(p[0]) for p in points], [float(p[1]) for p in points]
            if not all(math.isfinite(v) for v in xs + ys):
                continue
            bbox = [max(0, int(min(xs))), max(0, int(min(ys))),
                    min(width, math.ceil(max(xs))), min(height, math.ceil(max(ys)))]
            if bbox[0] < bbox[2] and bbox[1] < bbox[3]:
                spans.append({'text': str(text), 'confidence': score, 'bbox': bbox})
    return {'frame_hash': hashlib.sha256(path.read_bytes()).hexdigest(),
            'width': width, 'height': height, 'spans': spans,
            'elapsed_seconds': round(time.monotonic() - start, 3),
            'screen_hints': classify(spans),
            'warning': 'OCR is unconfirmed evidence; visually verify before consequential action.'}


def classify(spans):
    text = ' '.join(normalize(s['text']) for s in spans if s.get('confidence', 0) >= 0.75)
    labels = {
        'postmatch': ('post-match hub', 'positives', 'negatives'),
        'tactics': ('formation', 'shape', 'defence', 'attack'),
        'squad': ('club squad', 'selection', 'first team'),
        'match': ('pause', 'shots', 'possession', 'xg'),
        'inbox': ('news', 'unread', 'inbox'),
        'contract': ('wage', 'signing', 'contract'),
        'confirmation': ('please confirm', 'yes', 'no'),
    }
    return [{'screen': name, 'matched_labels': [w for w in words if w in text]}
            for name, words in labels.items() if sum(w in text for w in words) >= 2]


def find_label(observation, label, minimum_confidence=0.9, region=None):
    if not 0 <= minimum_confidence <= 1:
        raise ValueError('Confidence threshold must be within 0–1')
    matches = []
    for span in observation.get('spans', []):
        if normalize(span['text']) != normalize(label) or span.get('confidence', 0) < minimum_confidence:
            continue
        x1, y1, x2, y2 = span['bbox']
        if region and not (region[0] <= x1 and region[1] <= y1 and x2 <= region[2] and y2 <= region[3]):
            continue
        matches.append(span)
    if len(matches) != 1:
        return {'status': 'ambiguous' if matches else 'not_found', 'matches': matches, 'dispatch': False}
    span = matches[0]
    x1, y1, x2, y2 = span['bbox']
    return {'status': 'candidate', 'label': span['text'], 'center': [(x1 + x2) // 2, (y1 + y2) // 2],
            'bbox': span['bbox'], 'frame_hash': observation.get('frame_hash'), 'dispatch': False,
            'instruction': 'Verify the visible control and choose independent anchors; use a fresh guarded input.'}


def changed_screen(first, second):
    with Image.open(first) as a, Image.open(second) as b:
        if a.size != b.size:
            return {'orientation_or_size_changed': True, 'mean_pixel_difference': None}
        diff = ImageChops.difference(a.convert('RGB'), b.convert('RGB'))
        return {'orientation_or_size_changed': False,
                'mean_pixel_difference': sum(ImageStat.Stat(diff).mean) / 3,
                'warning': 'Pixel changes are a capture heuristic, not proof of a game action.'}


def stat_row(observation, label, minimum_confidence=0.9):
    """Read nearest numeric text either side of an exact table label. No auto-record."""
    anchor = find_label(observation, label, minimum_confidence)
    if anchor['status'] != 'candidate':
        return {'status': anchor['status'], 'label': label, 'confirmed': False}
    x1, y1, x2, y2 = anchor['bbox']
    middle = (y1 + y2) / 2
    nearby = [s for s in observation['spans']
              if abs((s['bbox'][1] + s['bbox'][3]) / 2 - middle) <= max(8, (y2 - y1) / 2)
              and s.get('confidence', 0) >= minimum_confidence]
    left = sorted((s for s in nearby if s['bbox'][2] <= x1), key=lambda s: -s['bbox'][2])
    right = sorted((s for s in nearby if s['bbox'][0] >= x2), key=lambda s: s['bbox'][0])
    def value(candidates):
        if not candidates:
            return {'value': None, 'raw': None}
        raw = candidates[0]['text'].strip()
        valid = re.fullmatch(r'\d+(?:\.\d+)?%?', raw)
        return {'value': float(raw.rstrip('%')) if valid else None, 'raw': raw,
                'percent': raw.endswith('%'), 'bbox': candidates[0]['bbox']}
    a, b = value(left), value(right)
    return {'status': 'candidate' if a['value'] is not None and b['value'] is not None else 'needs_visual_review',
            'label': label, 'left': a, 'right': b, 'frame_hash': observation.get('frame_hash'),
            'confirmed': False, 'warning': 'Establish home/away orientation and verify on the image before storing game facts.'}
