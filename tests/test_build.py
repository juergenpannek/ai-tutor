"""Tests of the PDF-independent parts of build_tutor.py on made-up data that belong to no course.
Own tests for a particular course are recommended, not required; they belong with the
course materials, not here. Run: python3 -m unittest discover tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_tutor as bt  # noqa: E402


class Headings(unittest.TestCase):
    def test_recurring_head_lines_are_skipped(self):
        topics = ['Atoms', 'Bonds', 'Crystals', 'Defects', 'Elasticity', 'Fatigue', 'Grains', 'Hardness', 'Inclusions', 'Joints']
        texts = [f'Course title\n{t}\nbody\nFooter | page {i}' for i, t in enumerate(topics)]
        boiler = bt.boilerplate_lines(texts)
        self.assertEqual(bt.page_heading(texts[3], boiler), 'Defects')

    def test_page_numbers_are_removed(self):
        self.assertEqual(bt.page_heading('   12      2.4 Heat Exchangers     '), '2.4 Heat Exchangers')
        self.assertEqual(bt.page_heading('2.4 Heat Exchangers     37'), '2.4 Heat Exchangers')

    def test_sections_from_numbered_headings(self):
        headings = ['Title', '1 Intro', '1 Intro', '1.1 Motivation', '2 Models', None]
        sections = bt.heading_sections(headings, [str(i) for i in range(1, 7)])
        self.assertEqual([(s['title'], s['pdf_page'], s['level']) for s in sections],
                         [('1 Intro', 2, 0), ('1.1 Motivation', 4, 1), ('2 Models', 5, 0)])
        self.assertEqual(bt.heading_sections(['Title', '1 Intro'], ['1', '2']), [])

    def test_one_section_per_number_with_the_usual_title(self):
        headings = ['4.2 Definition Quelle: http://x', '4.2 Definition', '4.2 Definition', '4.3 Beispiel', '5 Ende']
        sections = bt.heading_sections(headings, [None] * 5)
        self.assertEqual([(s['title'], s['pdf_page']) for s in sections],
                         [('4.2 Definition', 1), ('4.3 Beispiel', 4), ('5 Ende', 5)])

    def test_only_title_like_lines_become_headings(self):
        self.assertEqual(bt.page_heading('qR = 0\nEinsetzen in die DGL:\nWärmeleitung im Stab\n'),
                         'Wärmeleitung im Stab')
        self.assertEqual(bt.page_heading('• first bullet\na) Specify a material\nMaterial models\n'),
                         'Material models')

    def test_small_capitals_are_joined(self):
        self.assertEqual(bt.page_heading('2. T HERMODYNAMICS      23'), '2. THERMODYNAMICS')

    def test_letterhead_in_several_documents_is_boilerplate(self):
        course = {bt.line_key('Prof. Dr. J. Doe'): 3}
        boiler = bt.boilerplate_lines(['Prof. Dr. J. Doe\nExercise sheet 4\nbody'], course)
        self.assertEqual(bt.page_heading('Prof. Dr. J. Doe\nExercise sheet 4\nbody', boiler), 'Exercise sheet 4')

    def test_overlay_titles_are_no_boilerplate(self):
        texts = ['Intro\nx'] + ['Heat engines\nstep %d' % i for i in range(3)] + ['Summary\ny'] * 1 + \
                ['Topic %s\nz' % c for c in 'ABCDE']
        self.assertNotIn(bt.line_key('Heat engines'), bt.boilerplate_lines(texts))


class PageNumbers(unittest.TestCase):
    def test_numbers_from_foot_lines_follow_restarts(self):
        texts = [f'Title\nbody\nSeite {n}' for n in (1, 2, 3, 4)] + [f'Topic\nbody\nSeite {n}' for n in (12, 13, 14, 15)]
        self.assertEqual(bt.printed_from_page_lines(texts), ['1', '2', '3', '4', '12', '13', '14', '15'])

    def test_unconfirmed_numbers_stay_unnumbered(self):
        texts = ['Cover\n2026'] + [f'x\nbody\nFolie {n}' for n in range(2, 8)]
        self.assertEqual(bt.printed_from_page_lines(texts), [None, '2', '3', '4', '5', '6', '7'])
        self.assertIsNone(bt.printed_from_page_lines(['a\nb', 'c\nd', 'e\nf']))


class Roles(unittest.TestCase):
    def test_front_matter_and_back_matter_are_navigation(self):
        labels = ['1', '2', 'i', 'ii', '1', '2', '3', '4']
        texts = ['x'] * 8
        per_page = [(None, [], None)] * 6 + [('Bibliography', ['Bibliography'], None), ('7 Glossar', [], None)]
        printed, roles, unnumbered, content = bt.classify(labels, True, texts, None, per_page)
        self.assertEqual(printed[:3], [None, None, 'i'])
        self.assertEqual(roles, ['navigation'] * 4 + ['content'] * 2 + ['navigation'] * 2)

    def test_slides_without_roman_numbers_are_content(self):
        printed, roles, _, _ = bt.classify(['0', '1', '2'], True, ['a', 'b', 'c'], None, [(None, [], None)] * 3)
        self.assertEqual(printed, ['0', '1', '2'])
        self.assertEqual(roles, ['content'] * 3)

    def test_single_letter_labels_are_not_roman_front_matter(self):
        printed, roles, _, _ = bt.classify(['A', 'B', 'C', 'D'], True, ['a'] * 4, None, [(None, [], None)] * 4)
        self.assertEqual(roles, ['content'] * 4)

    def test_listing_pages_are_navigation(self):
        toc = '\n'.join(f'{n} Chapter {n} . . . . . . . . {n * 10}' for n in range(1, 9))
        _, roles, _, _ = bt.classify(['1', '2'], True, [toc, 'text'], None, [(None, [], None)] * 2)
        self.assertEqual(roles, ['navigation', 'content'])

    def test_section_paths(self):
        sections = [{'level': 0, 'title': '2 Thermodynamics', 'pdf_page': 1}, {'level': 1, 'title': '2.4 Cycles', 'pdf_page': 2},
                    {'level': 0, 'title': '3 Heat transfer', 'pdf_page': 3}]
        paths = [p[2] for p in bt.page_sections(sections, 3)]
        self.assertEqual(paths, ['2 Thermodynamics', '2 Thermodynamics > 2.4 Cycles', '3 Heat transfer'])


class Configuration(unittest.TestCase):
    def write(self, data):
        tmp = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        json.dump(data, tmp)
        tmp.close()
        return Path(tmp.name)

    def base(self, **extra):
        return {'slug': 'x-tutor', 'course': 'X', 'display_name': 'X Tutor', 'author': 'A', 'plugin_version': '0.1.0',
                **extra}

    def test_single_pdf_name_becomes_one_document(self):
        cfg = bt.load_config(self.write(self.base(pdf_name='x.pdf')))
        self.assertEqual(cfg['documents'], [{'id': 'notes', 'title': 'Lecture notes', 'pdf_name': 'x.pdf'}])

    def test_invalid_documents_are_rejected(self):
        for docs in ([{'id': 'A', 'title': 't', 'pdf_name': 'a.pdf'}],
                     [{'id': 'a', 'title': 't', 'pdf_name': 'a.txt'}],
                     [{'id': 'a', 'title': 't', 'pdf_name': 'a.pdf'}, {'id': 'a', 'title': 'u', 'pdf_name': 'b.pdf'}]):
            with self.assertRaises(SystemExit):
                bt.load_config(self.write(self.base(documents=docs)))

    def test_old_version_record_maps_to_first_document(self):
        cfg = bt.load_config(self.write(self.base(pdf_name='x.pdf', source={'sha256': 'abc', 'date': '1.1.2026'})))
        self.assertEqual(bt.previous_sources(cfg), {'notes': {'sha256': 'abc', 'date': '1.1.2026'}})

    def test_pdf_arguments_need_ids_for_several_documents(self):
        docs = [{'id': 'a', 'title': 't', 'pdf_name': 'a.pdf'}, {'id': 'b', 'title': 'u', 'pdf_name': 'b.pdf'}]
        cfg = bt.load_config(self.write(self.base(documents=docs)))
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            with self.assertRaises(SystemExit):
                bt.pdf_arguments(cfg, [f.name], Path(f.name))
            paths = bt.pdf_arguments(cfg, [f'a={f.name}', f'b={f.name}'], Path(f.name))
            self.assertEqual(set(paths), {'a', 'b'})

    def test_pdf_paths_relative_to_the_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'course' / 'tutor').mkdir(parents=True)
            (root / 'course' / 'notes.pdf').write_bytes(b'%PDF')
            (root / 'other.pdf').write_bytes(b'%PDF')
            config = root / 'course' / 'tutor' / 'tutor.json'
            json.dump(self.base(documents=[{'id': 'notes', 'title': 'Notes', 'pdf_name': 'notes.pdf',
                                            'path': '../notes.pdf'}]), config.open('w'))
            cfg = bt.load_config(config)
            self.assertEqual(bt.pdf_arguments(cfg, [], config)['notes'], (root / 'course' / 'notes.pdf').resolve())
            self.assertEqual(bt.pdf_arguments(cfg, [str(root / 'other.pdf')], config)['notes'],
                             (root / 'other.pdf').resolve())
            (root / 'course' / 'notes.pdf').unlink()
            with self.assertRaises(SystemExit):
                bt.pdf_arguments(cfg, [], config)

    def test_generator_version_has_no_credentials(self):
        version = bt.generator_version()
        if version:
            self.assertNotIn('@', version['repository'] or '')
            self.assertEqual(len(version['commit']), 40)

    def test_duplicate_pdf_names_and_bad_versions_are_rejected(self):
        docs = [{'id': 'a', 'title': 't', 'pdf_name': 'x.pdf'}, {'id': 'b', 'title': 'u', 'pdf_name': 'X.pdf'}]
        with self.assertRaises(SystemExit):
            bt.load_config(self.write(self.base(documents=docs)))
        with self.assertRaises(SystemExit):
            bt.load_config(self.write(self.base(pdf_name='x.pdf', plugin_version='1.0')))

    def test_placeholders(self):
        self.assertEqual(bt.render('{{course}} {{date}}', {'course': 'X', 'date': '1'}), 'X 1')
        with self.assertRaises(SystemExit):
            bt.render('{{unknown}}', {})

    def test_language_must_be_known(self):
        self.assertEqual(bt.load_config(self.write(self.base(pdf_name='x.pdf', language='en')))['language'], 'en')
        self.assertIsNone(bt.load_config(self.write(self.base(pdf_name='x.pdf')))['language'])
        with self.assertRaises(SystemExit):
            bt.load_config(self.write(self.base(pdf_name='x.pdf', language='fr')))


class Languages(unittest.TestCase):
    def test_language_of_the_materials(self):
        self.assertEqual(bt.language(['Die Pumpe ist nicht mit der Leitung verbunden, und sie wird geprüft.']), 'de')
        self.assertEqual(bt.language(['The pump is connected with the pipe, and this is the valve of the system.']), 'en')

    def test_variant_names(self):
        self.assertEqual(bt.template_name(Path('plugin.de.json'), 'de'), Path('plugin.json'))
        self.assertIsNone(bt.template_name(Path('plugin.de.json'), 'en'))
        self.assertEqual(bt.template_name(Path('skills/{{slug}}/agents/openai.en.yaml'), 'en'),
                         Path('skills/{{slug}}/agents/openai.yaml'))
        for name in ('skills/{{slug}}/SKILL.md', 'assets/icon.svg', 'scripts/search_notes.py'):
            self.assertEqual(bt.template_name(Path(name), 'de'), Path(name))

    def test_every_variant_exists_in_every_language(self):
        found = {}
        for src in bt.TEMPLATE.rglob('*'):
            m = bt.VARIANT_RE.match(src.name)
            if src.is_file() and m:
                found.setdefault(src.parent / (m['stem'] + m['ext']), set()).add(m['language'])
        self.assertIn(bt.TEMPLATE / 'plugin.json', found)
        self.assertIn(bt.TEMPLATE / 'INSTALL.md', found)
        for name, languages in found.items():
            self.assertEqual(languages, set(bt.LANGUAGES), name)

    def test_template_is_rendered_in_the_language_of_the_course(self):
        values = {'slug': 'x-tutor', 'course': 'X', 'display_name': 'X Tutor', 'author': 'A', 'date': '01.01.2026',
                  'page_count': 3, 'plugin_version': '0.1.0', 'documents': '- x', 'document_count': 1}
        saved = bt.BUILD, bt.DIST
        try:
            with tempfile.TemporaryDirectory() as tmp:
                bt.BUILD, bt.DIST = Path(tmp) / 'build', Path(tmp) / 'dist'
                for language, short, install_head in (('de', 'Tutor mit Belegen', '# Installation:'),
                                                      ('en', 'Tutor with references', '# Installing')):
                    plugin, install = bt.render_template({'slug': 'x-tutor', 'icon': None},
                                                         {**values, 'language': language})
                    manifest = json.loads((plugin / 'plugin.json').read_text(encoding='utf-8'))
                    self.assertTrue(manifest['extensions']['com.openai']['interface']['shortDescription']
                                    .startswith(short))
                    self.assertTrue((plugin / 'skills' / 'x-tutor' / 'agents' / 'openai.yaml').is_file())
                    self.assertEqual([p.name for p in plugin.rglob('*') if bt.VARIANT_RE.match(p.name)], [])
                    self.assertFalse((plugin / 'INSTALL.md').exists())
                    self.assertTrue(install.read_text(encoding='utf-8').startswith(install_head))
        finally:
            bt.BUILD, bt.DIST = saved


if __name__ == '__main__':
    unittest.main()
