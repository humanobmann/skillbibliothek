#!/usr/bin/env python3
"""Offline Canva evidence preflight. Validates supplied records, never calls Canva.

Does not authenticate asset IDs, permissions, links, rights or visual quality.
"""
import argparse
import json
import math
from pathlib import Path

FIELDS = {'headline': 'text', 'subheadline': 'text', 'supporting_text': 'text', 'hero_image': 'image'}
ACCOUNTS = {'personal': 'Peter', 'ngo': 'Peter', 'party': 'SPÖ', 'parliamentary': 'SPÖ'}
LIMITS = {'headline': 160, 'subheadline': 70, 'supporting_text': 180}


def _inspect(record):
    errors, warnings = [], []
    if not isinstance(record, dict):
        return {'status': 'FAIL', 'errors': ['record must be an object'], 'warnings': []}
    stage = record.get('stage')
    if stage not in {'populate', 'review'}:
        errors.append('stage must be populate or review')
    scope = record.get('project_scope')
    if scope not in ACCOUNTS or record.get('account') != ACCOUNTS.get(scope):
        errors.append('scope/account mismatch')
    brand = record.get('brand_namespace')
    if scope == 'personal' and brand != 'Peter Schuller':
        errors.append('personal brand namespace mismatch')
    elif scope == 'ngo' and brand != 'Menschlichkeit Österreich':
        errors.append('NGO brand namespace mismatch')
    elif scope in {'party', 'parliamentary'} and brand in {None, '', 'Peter Schuller', 'Menschlichkeit Österreich'}:
        errors.append('official brand namespace required')
    if record.get('update_in_place') is not False:
        errors.append('master-safe population requires update_in_place=false')
    if not isinstance(record.get('source_design_id'), str) or not record.get('source_design_id', '').strip():
        errors.append('source_design_id required')
    if record.get('brand_template_id') or record.get('design_id'):
        errors.append('use exactly one source_design_id selector in this pilot record')
    verified = record.get('verified_asset_ids')
    if not isinstance(verified, list) or not all(isinstance(a, str) and a.strip() for a in verified):
        errors.append('verified_asset_ids must be a list of nonempty strings'); verified = []
    dataset = record.get('dataset')
    if not isinstance(dataset, dict) or not dataset:
        errors.append('verified nonempty dataset required'); dataset = {}
    for key, kind in FIELDS.items():
        if not isinstance(dataset.get(key), dict) or dataset[key].get('type') != kind:
            errors.append('dataset type mismatch: ' + key)
    data = record.get('data')
    if not isinstance(data, dict):
        errors.append('data must be an object'); data = {}
    for key in FIELDS:
        if key not in data:
            errors.append('four-field pilot value missing: ' + key)
    for key, value in data.items():
        if key not in dataset:
            errors.append('unknown field: ' + key); continue
        if not isinstance(value, dict) or value.get('type') != dataset[key].get('type'):
            errors.append('value type mismatch: ' + key); continue
        if value['type'] == 'text':
            txt = value.get('text')
            if not isinstance(txt, str):
                errors.append('text must be a string: ' + key)
            elif key == 'headline' and not txt.strip():
                errors.append('headline must not be empty')
            elif len(txt) > LIMITS.get(key, 10000):
                errors.append('text exceeds tested profile; reflow required: ' + key)
        elif value['type'] == 'image':
            aid = value.get('asset_id')
            if not isinstance(aid, str) or not aid.strip():
                errors.append('real asset_id required: ' + key)
            if aid not in verified:
                errors.append('asset not in supplied upload/readback record: ' + key)
    headline = data.get('headline', {})
    txt = headline.get('text', '') if isinstance(headline, dict) else ''
    profile = 'long' if isinstance(txt, str) and (len(txt) > 48 or '\n' in txt) else 'short'
    if stage == 'review':
        snapshot = record.get('snapshot')
        if not isinstance(snapshot, dict):
            errors.append('provider snapshot required'); snapshot = {}
        pages = snapshot.get('pages', [])
        if not pages or pages[0].get('dimension') != {'width': 1080, 'height': 1350}:
            errors.append('pilot requires measured 1080 x 1350 page')
        if not pages or pages[0].get('is_editable') is not True:
            errors.append('editable page required')
        bindings = record.get('bindings', {})
        elements = {e.get('element_id'): e for e in snapshot.get('richtexts', []) + snapshot.get('fills', [])}
        boxes = {}
        for key in FIELDS:
            e = elements.get(bindings.get(key), {})
            box = e.get('containerElement', {})
            if not e or box.get('type') != ('MEDIA' if key == 'hero_image' else 'TEXT'):
                errors.append('native layer missing or wrong: ' + key); continue
            if key == 'hero_image':
                if e.get('asset_id') != data.get(key, {}).get('asset_id') or e.get('editable') is not True:
                    errors.append('hero image not independently filled/editable')
            elif ''.join(r.get('text', '') for r in e.get('regions', [])) != data.get(key, {}).get('text'):
                errors.append('locked text changed: ' + key)
            if e.get('editable') is False:
                errors.append('layer explicitly noneditable: ' + key)
            pos, dim = box.get('position', {}), box.get('dimension', {})
            nums = [pos.get('left'), pos.get('top'), dim.get('width'), dim.get('height')]
            if any(type(n) not in (int, float) or abs(n) > 1000000 or not math.isfinite(n) for n in nums):
                errors.append('finite bounds required: ' + key); continue
            x, y, w, h = nums
            if w <= 0 or h <= 0 or x < 80-0.01 or x+w > 1000+0.01 or y < 108-0.01 or y+h > 1242+0.01:
                errors.append('content outside conservative safe bounds: ' + key)
            boxes[key] = (x, y, w, h)
        order = list(FIELDS)
        for a, b in zip(order, order[1:]):
            if a in boxes and b in boxes and boxes[a][1]+boxes[a][3]+24 > boxes[b][1]+0.01:
                errors.append('overlap or less than 24px gap: ' + a + '/' + b)
        bg = elements.get(record.get('background_element_id'), {})
        neutral = record.get('neutral_background_asset_id')
        if not isinstance(neutral, str) or not neutral.strip() or neutral not in verified:
            errors.append('verified neutral background asset required')
        if not bg or bg.get('asset_id') == data.get('hero_image', {}).get('asset_id'):
            errors.append('separate neutral background must be inspected')
        if bg.get('asset_id') != record.get('neutral_background_asset_id'):
            errors.append('background differs from verified neutral asset')
        if record.get('visual_review') != 'PASS':
            errors.append('real visual review missing; metadata cannot prove crop/legibility')
    warnings.append('Supplied evidence is not authenticated; live provider readback and visual inspection remain required.')
    return {'status': 'FAIL' if errors else 'PASS', 'profile': profile, 'errors': errors, 'warnings': warnings}


def inspect(record):
    try:
        return _inspect(record)
    except (TypeError, AttributeError, ValueError, KeyError, OverflowError) as exc:
        return {'status': 'FAIL', 'errors': ['malformed nested evidence: ' + str(exc)], 'warnings': []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record', type=Path)
    args = parser.parse_args()
    try:
        result = inspect(json.loads(args.record.read_text(encoding="utf-8")))
    except (ValueError, OSError, TypeError) as exc:
        result = {'status': 'FAIL', 'errors': [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result['status'] != 'PASS'


if __name__ == '__main__':
    raise SystemExit(main())
