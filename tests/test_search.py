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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_tutor as bt  # noqa: E402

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


def make_corpus(root, documents=PAGES):
    pages, docs = [], []
    for doc, items in documents.items():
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

    def test_ues_plurals_share_a_stem(self):
        for singular in ('value', 'issue', 'technique', 'eigenvalue', 'queue', 'clue', 'statue', 'argue',
                         'continue', 'dialogue', 'hue'):
            with self.subTest(singular):
                self.assertEqual(sn.stem(singular + 's'), sn.stem(singular))

    def test_statues_differ_from_status(self):
        self.assertNotEqual(sn.stem('statues'), sn.stem('status'))

    def test_words_in_us_are_kept(self):
        for word in ('status', 'radius', 'bus', 'virus', 'focus', 'campus'):
            with self.subTest(word):
                self.assertEqual(sn.stem(word), word)


class ParseObjects(unittest.TestCase):
    def one(self, line):
        found = sn.parse_objects(line)
        self.assertEqual(len(found), 1, (line, found))
        return found[0]

    def test_uppercase_text_after_number_is_a_title(self):
        for line, number in (('Aufgabe 3 Berechnen Sie den Grenzwert', '3'), ('Satz 4.1 Sei x eine reelle Zahl', '4.1'),
                             ('Exercise 2.3 Compute the limit', '2.3'), ('Lemma 3.2 Let f be continuous', '3.2'),
                             ('Definition 2.12 Stability', '2.12'), ('Aufgabe 3 Übertragen Sie die Werte', '3')):
            with self.subTest(line):
                self.assertEqual(self.one(line)[2], number)

    def test_title_without_mark_goes_into_label(self):
        self.assertEqual(self.one('Aufgabe 3 Berechnen Sie den Grenzwert')[0], 'Aufgabe 3 (Berechnen Sie den Grenzwert)')
        self.assertEqual(self.one('Definition 2.12 Stability')[3], {sn.stem('stability')})

    def test_dash_is_not_part_of_the_title(self):
        for line, number, label in (('Aufgabe 3 \u2013 Grenzwerte', '3', 'Aufgabe 3 (Grenzwerte)'),
                                    ('Exercise 2.3 - Limits', '2.3', 'Exercise 2.3 (Limits)'),
                                    ('Beispiel 2 \u2014 Pendel', '2', 'Beispiel 2 (Pendel)')):
            with self.subTest(line):
                found = self.one(line)
                self.assertEqual((found[2], found[0]), (number, label))

    def test_long_title_is_recognized_without_title_stems(self):
        line = 'Aufgabe 3 ' + 'Berechnen Sie den Grenzwert der Pumpenkennlinie ' * 2 + 'genau'
        self.assertGreater(len(line) - len('Aufgabe 3 '), 60)
        found = self.one(line)
        self.assertEqual(found[2], '3')
        self.assertEqual(found[3], set())

    def test_unchanged_forms(self):
        for line, label, number in (('Definition 2.12 (Stability)', 'Definition 2.12 (Stability)', '2.12'),
                                    ('Exercise 2.3: Compute the limit', 'Exercise 2.3 (Compute the limit)', '2.3'),
                                    ('Satz 4.1. Sei x eine reelle Zahl', 'Satz 4.1 (Sei x eine reelle Zahl)', '4.1'),
                                    ('Aufgabe 3', 'Aufgabe 3', '3'), ('Aufgabe 3a', None, '3a'),
                                    ('Example 2.', 'Example 2', '2'),
                                    ('Aufgabe 3 (5 Punkte)', 'Aufgabe 3 (5 Punkte)', '3'),
                                    ('Beispiel. Ein Kran hebt eine Last', 'Beispiel (Ein Kran hebt eine Last)', None),
                                    ('L\u00f6sung:', 'L\u00f6sung', None), ('Merke', None, None), ('Beweis', None, None),
                                    ('Proof. Let x be', 'Proof (Let x be)', None)):
            with self.subTest(line):
                found = self.one(line)
                self.assertEqual(found[2], number)
                if label:
                    self.assertEqual(found[0], label)

    def test_running_text_is_no_object(self):
        for line in ('Beispiel daf\u00fcr ist die Pumpe', 'Problem solving is a skill', 'Solution of the equation',
                     'Theorem 4.1 and Lemma 3.2 show the claim', 'Satz 4.1 folgt aus der Definition',
                     'Example 2 shows the result', 'Aufgabe 3 des letzten Blatts',
                     'Definition 2.3, which we use below', 'Aufgabe 3 \u2013 siehe oben',
                     'Task 1      Task 2      Task 3', 'Satz 4.1   Lemma 4.2   Satz 4.3'):
            with self.subTest(line):
                self.assertEqual(sn.parse_objects(line), [])

    def test_number_is_never_truncated(self):
        text = 'as shown in\nTheorem 4.1 and Lemma 3.2, the system is stable.\n\nSatz 4.1 Sei x eine reelle Zahl.'
        found = sn.parse_objects(text)
        self.assertEqual([(f[1], f[2]) for f in found], [(sn.stem('satz'), '4.1')])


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


SHEET = {
    'sheet': [
        ('Pumps\nThe pump curve is explained in the next section.', 'content', '1', 'Pumps'),
        ('Valves\nAs shown for the valve\nExercise 2.3 and the pump curve are related in running text.',
         'content', '2', 'Valves'),
        ('Exercise 2.3 Compute the limit of the pump curve.\nUse the table of the pump.', 'content', '3', 'Exercise'),
        ('Tables\nThe value of the pressure is constant in the pump.', 'content', '4', 'Tables'),
        ('Ende\nThanks for reading.', 'content', '5', 'Ende'),
    ],
}


class ObjectsAndPluralsEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        make_corpus(Path(cls.tmp.name), SHEET)
        cls.corpus, cls.pages = sn.load(Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def top(self, query):
        return [h['pdf_page'] for h in sn.search(self.corpus, self.pages, query, 3)]

    def test_object_start_beats_reference_in_running_text(self):
        self.assertEqual(self.top('Exercise 2.3')[0], 3)
        self.assertEqual(self.pages[1]['objects'], [])  # the reference on page 2 is no object
        self.assertEqual(self.pages[2]['objects'], ['Exercise 2.3 (Compute the limit of the pump curve)'])

    def test_plural_query_finds_singular_page(self):
        self.assertEqual(self.top('values')[:1], [4])


def bundle_corpus(single, root):
    """The corpus of make_corpus in single, with the page extracts of every document bundled in one file in root
    (references/<id>.md), as the build writes them for Gemini."""
    corpus = json.loads((single / 'references' / 'corpus.json').read_text(encoding='utf-8'))
    (root / 'references').mkdir(parents=True)
    for doc in corpus['documents']:
        items = [p for p in corpus['pages'] if p['doc'] == doc['id']]
        text = bt.bundle(single, doc, {'texts': items}, items)
        (root / 'references' / f'{doc["id"]}.md').write_text(text, encoding='utf-8')
    corpus['pages'] = [{**p, 'path': bt.bundled_path(p)} for p in corpus['pages']]
    (root / 'references' / 'corpus.json').write_text(json.dumps(corpus), encoding='utf-8')
    (root / 'scripts').mkdir()
    (root / 'scripts' / 'search_notes.py').write_bytes(SCRIPT.read_bytes())


class BundledPages(unittest.TestCase):
    """Gemini: the page extracts of a document in one file; search and page read the same texts."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.single, cls.bundled = Path(cls.tmp.name) / 'single', Path(cls.tmp.name) / 'bundled'
        cls.single.mkdir()
        make_corpus(cls.single)
        bundle_corpus(cls.single, cls.bundled)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_cli(self, root, *args):
        return subprocess.run([sys.executable, '-B', str(root / 'scripts' / 'search_notes.py'), *args],
                              capture_output=True, text=True)

    def test_no_file_per_page(self):
        self.assertEqual(sorted(p.name for p in (self.bundled / 'references').iterdir()),
                         ['corpus.json', 'notes.md', 'slides.md'])

    def test_search_reads_the_same_pages(self):
        corpus, pages = sn.load(self.bundled)
        _, single = sn.load(self.single)
        self.assertEqual([p['body'] for p in pages], [p['body'] for p in single])
        self.assertEqual(sn.search(corpus, pages, 'heat engine', 1)[0]['pdf_page'], 3)

    def test_page_shows_the_same_text_in_both_layouts(self):
        for args in (('--doc', 'notes', '--pdf-page', '1'), ('--doc', 'notes', '--pdf-page', '4', '--context', '3'),
                     ('--doc', 'slides', '--printed-page', 'x'), ('--doc', 'slides', '--pdf-page', '3', '--context', '1')):
            single, bundled = self.run_cli(self.single, 'page', *args), self.run_cli(self.bundled, 'page', *args)
            self.assertEqual((bundled.returncode, bundled.stdout), (single.returncode, single.stdout), args)
        out = self.run_cli(self.bundled, 'page', '--doc', 'notes', '--pdf-page', '7').stdout
        self.assertTrue(out.startswith('# Source page 7\n'))
        self.assertIn('Bernoulli-Gleichung', out)
        self.assertNotIn('<a id=', out)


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
            self.assertEqual(sn.show_pages(sn.read_corpus(root), root, 'notes', 1, 1), '<!-- SOURCE TEXT -->\nHello world')


if __name__ == '__main__':
    unittest.main()
