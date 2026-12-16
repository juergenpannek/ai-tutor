"""Tests of the tutor's search (template/skills/{{slug}}/scripts/search_notes.py) on a
small made-up corpus that belongs to no course, so that they need no lecture notes.
Own tests for a particular course are recommended, not required; they belong with the
course materials, not here. Run: python3 -m unittest discover tests"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'template' / 'skills' / '{{slug}}' / 'scripts' / 'search_notes.py'
spec = importlib.util.spec_from_file_location('search_notes', SCRIPT)
sn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sn)

PAGES = {
    'notes': [
        ('Contents\n1 Heat engines ..... 1\n2 Heat exchangers ..... 3', 'navigation', None, 'Contents'),
        ('1 Heat engines\nA heat engine is used to turn heat into work. Heat engines run cycles.', 'content', '1', '1 Heat engines'),
        ('Definition 1.1 (Heat engine)\nA heat engine is a device that runs a cycle of states.', 'content', '2', 'Definition'),
        ('2 Heat exchangers\nA heat exchanger moves heat between two fluids. Heat engine mentioned once.', 'content', '3', '2 Heat exchangers'),
        ('Satz 2.1 (Wärmeleitung)\nDer Wärmestrom ist proportional zum Temperaturgefälle.', 'content', '4', 'Wärmeleitung'),
        ('Aufgabe 3\nBerechnen Sie die Strömungen und Zustände. Die Messwerte liefert die IT-Abteilung.', 'content', '5', 'Übung'),
        ('Lösung:\nDie Strömung ist laminar. Die Bernoulli-Gleichung zeigt es. Matrix A.', 'content', '6', 'Lösung'),
    ],
    'slides': [
        ('Pumpen\n• Bauarten der Pumpen\n• Kreiselpumpe', 'content', '1', 'Pumpen'),
        ('Ventile\n• Rückschlagventil\n• Sicherheitsventil', 'content', '1', 'Ventile'),
        ('Ende\n• Fragen', 'content', None, 'Ende'),
    ],
}


def make_corpus(root):
    pages, docs = [], []
    for doc, items in PAGES.items():
        (root / 'references' / doc).mkdir(parents=True)
        for i, (text, role, printed, heading) in enumerate(items):
            path = f'references/{doc}/pdf-{i + 1:03d}.md'
            (root / path).write_text(f'# Source page {i + 1}\n\n<!-- SOURCE TEXT -->\n{text}', encoding='utf-8')
            pages.append({'doc': doc, 'pdf_page': i + 1, 'printed_page': printed, 'role': role,
                          'section': heading, 'sections_starting': [], 'heading': heading, 'path': path})
        sections = [{'level': 0, 'title': '1 Heat engines', 'pdf_page': 2, 'printed_page': '1'},
                    {'level': 0, 'title': '2 Heat exchangers', 'pdf_page': 4, 'printed_page': '3'}] if doc == 'notes' else []
        docs.append({'id': doc, 'title': doc, 'pdf_name': f'{doc}.pdf', 'version': '01.01.2026',
                     'sha256': '', 'page_count': len(items), 'sections': sections})
    (root / 'references' / 'corpus.json').write_text(json.dumps({'documents': docs, 'pages': pages}), encoding='utf-8')
    (root / 'scripts').mkdir()
    (root / 'scripts' / 'search_notes.py').write_bytes(SCRIPT.read_bytes())


class Stemming(unittest.TestCase):
    def test_inflections_share_a_stem(self):
        for group in (['net', 'nets'], ['network', 'networks'], ['configuration', 'configurations'],
                      ['system', 'systems', 'systeme', 'systemen'], ['Netz', 'Netze'], ['policy', 'policies']):
            self.assertEqual(len({sn.stem(w.lower()) for w in group}), 1, group)

    def test_umlauts_match_both_spellings(self):
        self.assertEqual(sn.stem('wärme'), sn.stem('waerme'))

    def test_german_plurals_and_umlaut_plurals(self):
        for group in (['strömung', 'strömungen'], ['zustand', 'zustände'], ['satz', 'sätze'], ['zug', 'züge'],
                      ['pol', 'pole'], ['möglichkeit', 'möglichkeiten'], ['matrix', 'matrices'],
                      ['analysis', 'analyses'], ['bus', 'buses']):
            self.assertEqual(len({sn.stem(w) for w in group}), 1, group)
        self.assertNotEqual(sn.stem('strömungen'), sn.stem('strömen'))
        self.assertNotEqual(sn.stem('messungen'), sn.stem('messen'))

    def test_acronyms_in_capitals_are_kept(self):
        self.assertIn('it', sn.query_terms('What is IT?'))
        self.assertIn('and', sn.query_terms('AND gate'))

    def test_stopwords_are_dropped_but_never_everything(self):
        self.assertEqual(sn.query_terms('What is a heat engine?'), [sn.stem('heat'), sn.stem('engine')])
        self.assertEqual(sn.query_terms('Was ist das?'), [sn.stem(w) for w in ('was', 'ist', 'das')])


class Search(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        make_corpus(cls.root)
        cls.corpus, cls.pages = sn.load(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def top(self, query, doc=None):
        hits = sn.search(self.corpus, self.pages, query, 3, doc)
        return [(h['doc'], h['pdf_page']) for h in hits]

    def test_definition_ranks_first(self):
        self.assertEqual(self.top('what is a heat engine')[0], ('notes', 3))
        self.assertEqual(self.top('Heat engines')[0], ('notes', 3))

    def test_german_theorem_title(self):
        self.assertEqual(self.top('Wärmeleitung')[0], ('notes', 5))

    def test_navigation_ranks_below_content(self):
        self.assertNotEqual(self.top('heat exchangers')[0], ('notes', 1))

    def test_slide_heading_and_document_filter(self):
        self.assertEqual(self.top('Pumpen')[0], ('slides', 1))
        self.assertTrue(all(d == 'slides' for d, _ in self.top('Ventil', doc='slides')))

    def test_numbers_point_to_objects_and_sections(self):
        self.assertEqual(self.top('Definition 1.1')[0], ('notes', 3))
        self.assertEqual(self.top('Aufgabe 3')[0], ('notes', 6))
        self.assertEqual(self.top('Kapitel 2')[0], ('notes', 4))

    def test_plurals_compounds_and_acronyms(self):
        self.assertIn(self.top('Strömungen')[0], [('notes', 6), ('notes', 7)])
        self.assertEqual(self.top('Bernoulligleichung')[0], ('notes', 7))
        self.assertEqual(self.top('What is IT?')[0], ('notes', 6))
        self.assertEqual(self.top('Zustände')[0], ('notes', 6))

    def test_unnumbered_objects_are_found(self):
        hit = sn.search(self.corpus, self.pages, 'Bernoulli', 1)[0]
        self.assertIn('Lösung', hit['objects'])

    def test_objects_are_reported(self):
        hit = sn.search(self.corpus, self.pages, 'heat engine', 1)[0]
        self.assertIn('Definition 1.1 (Heat engine)', hit['objects'])
        self.assertEqual(hit['document'], 'notes.pdf')

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(self.root / 'scripts' / 'search_notes.py'), *args],
                              capture_output=True, text=True)

    def test_cli_page_needs_document_and_rejects_ambiguous_printed_pages(self):
        self.assertNotEqual(self.run_cli('page', '--pdf-page', '1').returncode, 0)
        out = self.run_cli('page', '--doc', 'slides', '--printed-page', '1')
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('PDF pages 1, 2', out.stderr)
        self.assertIn('Ventile', self.run_cli('page', '--doc', 'slides', '--pdf-page', '2').stdout)

    def test_cli_unnumbered_pages_have_no_printed_number(self):
        out = self.run_cli('page', '--doc', 'slides', '--printed-page', 'None')
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('no page of slides is printed as None', out.stderr)
        self.assertIn('Ende', self.run_cli('page', '--doc', 'slides', '--pdf-page', '3').stdout)

    def test_cli_search_and_docs(self):
        out = json.loads(self.run_cli('search', '--query', 'heat engine', '--limit', '2').stdout)
        self.assertEqual(out['results'][0]['pdf_page'], 3)
        self.assertIn('slides: slides', self.run_cli('docs').stdout)


class OlderCorpus(unittest.TestCase):
    # The corpus of make_corpus has no "section_path", as the corpora of builds before it was added.

    def test_single_document_corpus_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'references' / 'pages').mkdir(parents=True)
            (root / 'references' / 'pages' / 'pdf-001.md').write_text('<!-- SOURCE TEXT -->\nHello world', encoding='utf-8')
            (root / 'references' / 'corpus.json').write_text(json.dumps({
                'document': 'old.pdf', 'version': '1', 'pages': [
                    {'pdf_page': 1, 'printed_page': '1', 'role': 'content', 'path': 'references/pages/pdf-001.md'}]}))
            corpus, pages = sn.load(root)
            self.assertEqual(sn.search(corpus, pages, 'hello', 1)[0]['document'], 'old.pdf')


if __name__ == '__main__':
    unittest.main()
