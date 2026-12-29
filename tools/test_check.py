"""The rules in tools/check.py, the schema reader's coverage of the schema, and the seed's dressing.
    python -m unittest discover -s tools -v
"""
import json
import tempfile
import unittest
from pathlib import Path

import check as C
import schema_check as S
import seed_from_site as SEED


def fact(**kw):
    it = {'id': 'f1', 'kind': 'fact', 'text': 'Octopus blood is blue.', 'status': 'verified',
          'sources': [{'url': 'https://example.org/a', 'title': 'A'}], 'written': {'on': '2026-11-06'},
          'licence': 'CC BY-SA 4.0', 'credit': 'Nimrod research', 'no_date': 'timeless'}
    it.update(kw)
    return it


class Rules(unittest.TestCase):
    def test_a_whole_item_passes(self):
        self.assertEqual(C.item_problems(fact()), [])

    def test_each_requirement(self):
        self.assertIn('no source with a link', C.item_problems(fact(sources=[{'url': 'not a link'}])))
        self.assertIn('no licence', C.item_problems(fact(licence=None)))
        self.assertIn('no credit line', C.item_problems(fact(credit=' ')))
        self.assertIn('no date it was written (written.on)', C.item_problems(fact(written={})))
        self.assertIn('neither its own date (when) nor no_date', C.item_problems(fact(no_date=None)))
        self.assertEqual(C.item_problems(fact(no_date=None, when={'from': '1969-07-20'})), [])

    def test_the_licence_gate_refuses_nc_and_nd(self):
        for lic in ('CC BY-NC 4.0', 'CC BY-ND 4.0', 'CC BY-NC-SA 4.0', 'all rights reserved'):
            self.assertTrue(any('not one this repo takes' in p for p in C.item_problems(fact(licence=lic))), lic)
        for lic in ('public domain', 'CC0 1.0', 'CC BY 4.0', 'CC BY-SA 3.0'):
            self.assertEqual(C.item_problems(fact(licence=lic)), [], lic)

    def test_a_short_quotation_is_for_quotes_and_long_ones_are_flagged(self):
        self.assertIn('only a quote may be a short quotation', C.item_problems(fact(licence='short quotation')))
        q = fact(kind='quote', speaker='Somebody', licence='short quotation', text=' '.join(['word'] * 26))
        self.assertIn('a quote of 26 words (over 25)', C.item_problems(q))
        self.assertEqual(C.item_problems(q, quote_words=30), [])

    def test_secrets_and_sizes(self):
        self.assertTrue(C.check_secrets({'a': 'key sk-ant-' + 'x' * 30}))
        self.assertFalse(C.check_secrets({'a': 'an ordinary fact'}))


class Schema(unittest.TestCase):
    def test_the_reader_knows_every_keyword_the_schema_uses(self):
        self.assertEqual(S.unknown_keywords(S.load_schema()), [])

    def test_check_packs_reads_a_pack(self):
        d = Path(tempfile.mkdtemp())
        p = d / 'facts__t.json'
        p.write_text(json.dumps({'schema': 'nimrod.research.v1', 'items': [fact()]}), encoding='utf-8')
        self.assertEqual(C.check_packs([p]), [])
        p.write_text(json.dumps({'schema': 'nimrod.research.v1', 'items': [fact(licence='CC BY-NC 4.0')]}), encoding='utf-8')
        self.assertTrue(C.check_packs([p]))


class Place(unittest.TestCase):
    PLACE = {'name': 'Pompeii', 'lat': 40.75, 'lon': 14.49, 'known': 'archaeology', 'source': 'https://example.org/p'}

    def problems(self, place):
        p = Path(tempfile.mkdtemp()) / 'facts__t.json'
        p.write_text(json.dumps({'schema': 'nimrod.research.v1', 'items': [fact(place=place)]}), encoding='utf-8')
        return C.check_packs([p])

    def test_a_place_needs_its_page_and_must_be_on_the_earth(self):
        self.assertEqual(self.problems(self.PLACE), [])
        self.assertTrue(self.problems({k: v for k, v in self.PLACE.items() if k != 'source'}))
        self.assertTrue(self.problems({**self.PLACE, 'lat': 140.75}))
        self.assertTrue(self.problems({**self.PLACE, 'known': 'a guess'}))


class Seed(unittest.TestCase):
    def test_a_fact_is_ours_and_a_quote_is_the_speakers(self):
        f = SEED.dressed({'kind': 'fact', 'sources': []})
        self.assertEqual((f['licence'], f['no_date']), ('CC BY-SA 4.0', 'not yet dated'))
        q = SEED.dressed({'kind': 'quote', 'speaker': 'Lou Gehrig', 'work': 'Farewell address', 'year': '1939'})
        self.assertEqual((q['licence'], q['credit']), ('short quotation', 'Lou Gehrig, Farewell address, 1939'))
        w = SEED.dressed({'kind': 'word', 'sources': [{'url': 'https://en-word.net/lemma/dog'}]})
        self.assertIn('Open English WordNet (CC BY 4.0)', w['credit'])
        self.assertNotIn('no_date', SEED.dressed({'kind': 'fact', 'when': {'from': '1939'}}))

    def test_the_seeded_packs_pass(self):
        files = sorted((C.ROOT / 'packs').glob('*.json'))
        self.assertTrue(files)
        self.assertEqual(C.check_packs(files), [])


if __name__ == '__main__':
    unittest.main()
