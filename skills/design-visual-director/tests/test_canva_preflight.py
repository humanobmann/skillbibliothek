"""Synthetic regression fixtures, not Canva tool outputs or live test claims."""
import copy
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'scripts' / 'canva_preflight.py'
spec = importlib.util.spec_from_file_location('canva_preflight', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def sample():
    data = {k: {'type': t, **({'text': 'Beispiel'} if t == 'text' else {'asset_id': 'fixture-image'})} for k, t in module.FIELDS.items()}
    elements = []
    for (key, kind), y, h in zip(module.FIELDS.items(), [126, 380, 510, 640], [201, 43, 31, 560]):
        e = {'element_id': key, 'containerElement': {'type': 'MEDIA' if kind == 'image' else 'TEXT', 'position': {'left': 86, 'top': y}, 'dimension': {'width': 906, 'height': h}}}
        if kind == 'image': e.update(asset_id='fixture-image', editable=True)
        else: e['regions'] = [{'text': 'Beispiel'}]
        elements.append(e)
    return {'stage': 'review', 'project_scope': 'personal', 'account': 'Peter',
            'brand_namespace': 'Peter Schuller', 'source_design_id': 'fixture-source', 'update_in_place': False,
            'dataset': {k: {'type': v} for k, v in module.FIELDS.items()}, 'data': data,
            'verified_asset_ids': ['fixture-image','fixture-paper'], 'bindings': {k: k for k in module.FIELDS},
            'snapshot': {'pages': [{'dimension': {'width': 1080, 'height': 1350}, 'is_editable': True}], 'richtexts': elements[:3],
                         'fills': [elements[3], {'element_id': 'background', 'asset_id': 'fixture-paper'}]},
            'background_element_id': 'background', 'neutral_background_asset_id': 'fixture-paper', 'visual_review': 'PASS'}


class CanvaTests(unittest.TestCase):
    def reject(self, obj, message):
        result = module.inspect(obj)
        self.assertEqual(result['status'], 'FAIL', result)
        self.assertTrue(any(message in e for e in result['errors']), result)

    def test_review_valid(self): self.assertEqual(module.inspect(sample())['status'], 'PASS')
    def test_populate_valid(self):
        r=sample(); r['stage']='populate'; r.pop('snapshot'); self.assertEqual(module.inspect(r)['status'], 'PASS')
    def test_non_object(self): self.reject([], 'object')
    def test_wrong_account(self):
        r=sample(); r['account']='SPÖ'; self.reject(r, 'account')
    def test_same_account_wrong_brand(self):
        r=sample(); r['brand_namespace']='Menschlichkeit Österreich'; self.reject(r, 'namespace')
    def test_ngo_no_personal_brand(self):
        r=sample(); r['project_scope']='ngo'; self.reject(r, 'NGO')
    def test_ngo_correct_brand(self):
        r=sample(); r.update(project_scope='ngo',brand_namespace='Menschlichkeit Österreich'); self.assertEqual(module.inspect(r)['status'],'PASS')
    def test_official_no_private_brand(self):
        r=sample(); r.update(project_scope='party',account='SPÖ'); self.reject(r, 'official')
    def test_no_overwrite(self):
        r=sample(); r['update_in_place']=True; self.reject(r, 'update_in_place')
    def test_unknown_overwrite_default(self):
        r=sample(); r.pop('update_in_place'); self.reject(r, 'update_in_place')
    def test_empty_dataset(self):
        r=sample(); r['dataset']={}; self.reject(r, 'nonempty')
    def test_schema_headline_image(self):
        r=sample(); r['dataset']['headline']['type']='image'; self.reject(r, 'dataset type')
    def test_value_wrong_type(self):
        r=sample(); r['data']['headline']={'type':'image','asset_id':'fixture-image'}; self.reject(r, 'value type')
    def test_missing_field(self):
        r=sample(); r['data'].pop('supporting_text'); self.reject(r, 'missing')
    def test_unknown_field(self):
        r=sample(); r['data']['source']={'type':'text','text':'x'}; self.reject(r, 'unknown field')
    def test_no_asset_readback(self):
        r=sample(); r['verified_asset_ids']=[]; self.reject(r, 'upload/readback')
    def test_empty_headline(self):
        r=sample(); r['data']['headline']['text']=''; self.reject(r, 'empty')
    def test_unbounded_copy(self):
        r=sample(); r['data']['headline']['text']='x'*161; self.reject(r, 'reflow')
    def test_long_profile(self):
        r=sample(); r['stage']='populate'; r['data']['headline']['text']='x'*127; self.assertEqual(module.inspect(r)['profile'],'long')
    def test_newline_profile(self):
        r=sample(); r['stage']='populate'; r['data']['headline']['text']='Kurz\nText'; self.assertEqual(module.inspect(r)['profile'],'long')
    def test_original_overlap_regression(self):
        r=sample(); r['snapshot']['richtexts'][0]['containerElement']['dimension']['height']=674.3928203613281; self.reject(r, 'overlap')
    def test_gap(self):
        r=sample(); r['snapshot']['richtexts'][0]['containerElement']['dimension']['height']=235; self.reject(r, '24px')
    def test_safe_area(self):
        r=sample(); r['snapshot']['richtexts'][0]['containerElement']['position']['left']=0; self.reject(r, 'safe bounds')
    def test_bad_dimensions(self):
        r=sample(); r['snapshot']['pages'][0]['dimension']['height']=1920; self.reject(r, '1080')
    def test_nan_bounds(self):
        r=sample(); r['snapshot']['richtexts'][0]['containerElement']['dimension']['height']=float('nan'); self.reject(r, 'finite')
    def test_flattened_text(self):
        r=sample(); r['snapshot']['richtexts'][0]['containerElement']['type']='MEDIA'; self.reject(r, 'native layer')
    def test_locked_copy_changed(self):
        r=sample(); r['snapshot']['richtexts'][0]['regions'][0]['text']='Changed'; self.reject(r, 'locked text')
    def test_wrong_hero(self):
        r=sample(); r['snapshot']['fills'][0]['asset_id']='fixture-other'; self.reject(r, 'independently')
    def test_baked_in_background(self):
        r=sample(); r['snapshot']['fills'][1]['asset_id']='fixture-image'; self.reject(r, 'neutral')
    def test_unchecked_background(self):
        r=sample(); r.pop('neutral_background_asset_id'); self.reject(r, 'background differs')
    def test_missing_visual_review(self):
        r=sample(); r.pop('visual_review'); self.reject(r, 'visual review')
    def test_missing_snapshot(self):
        r=sample(); r.pop('snapshot'); self.reject(r, 'snapshot')
    def test_asset_evidence_cannot_be_substring(self):
        r=sample(); r['verified_asset_ids']='prefix_fixture-image_suffix'; self.reject(r, 'list')
    def test_background_without_asset_id(self):
        r=sample(); r['snapshot']['fills'][1].pop('asset_id'); r.pop('neutral_background_asset_id'); self.reject(r, 'verified neutral')
    def test_background_requires_asset_readback(self):
        r=sample(); r['verified_asset_ids']=['fixture-image']; self.reject(r, 'verified neutral')
    def test_explicitly_noneditable_text(self):
        r=sample(); r['snapshot']['richtexts'][0]['editable']=False; self.reject(r, 'noneditable')
    def test_noneditable_page(self):
        r=sample(); r['snapshot']['pages'][0]['is_editable']=False; self.reject(r, 'editable page')
    def test_two_sources(self):
        r=sample(); r['brand_template_id']='fixture-template'; self.reject(r, 'exactly one')
    def test_huge_integer(self):
        r=sample(); r['snapshot']['richtexts'][0]['containerElement']['dimension']['height']=10**400; self.reject(r, 'finite')
    def test_malformed_nested_inputs_fail_closed(self):
        for key in ['dataset','data','verified_asset_ids','bindings','snapshot']:
            for value in [None, [], 42, 'wrong']:
                r=sample(); r[key]=value
                with self.subTest(key=key,value=value):
                    self.assertEqual(module.inspect(r)['status'],'FAIL')


if __name__ == '__main__': unittest.main()
