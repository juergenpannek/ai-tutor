"""Tests of the PDF-independent parts of build_tutor.py on made-up data that belong to no course.
Own tests for a particular course are recommended, not required; they belong with the
course materials, not here. Run: python3 -m unittest discover tests"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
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
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, data):
        path = self.dir / 'tutor.json'
        path.write_text(json.dumps(data), encoding='utf-8')
        return path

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
            config.write_text(json.dumps(self.base(documents=[{'id': 'notes', 'title': 'Notes', 'pdf_name': 'notes.pdf',
                                                               'path': '../notes.pdf'}])), encoding='utf-8')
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

    def test_documents_must_be_a_non_empty_list(self):
        for docs in ([], {'id': 'a'}, ['a.pdf']):
            with self.assertRaises(SystemExit) as ctx:
                bt.load_config(self.write(self.base(documents=docs)))
            self.assertIn('non-empty list', str(ctx.exception))
        for extra in ({}, {'pdf_name': 'x.pdf', 'documents': [{'id': 'a', 'title': 't', 'pdf_name': 'a.pdf'}]}):
            with self.assertRaises(SystemExit) as ctx:
                bt.load_config(self.write(self.base(**extra)))
            self.assertIn('either', str(ctx.exception))

    def test_optional_texts_and_icon_are_checked(self):
        for key in ('toc_heading', 'index_heading', 'check_query', 'icon'):
            with self.assertRaises(SystemExit) as ctx:
                bt.load_config(self.write(self.base(pdf_name='x.pdf', **{key: 5})))
            self.assertIn(key, str(ctx.exception))
        with self.assertRaises(SystemExit) as ctx:
            bt.load_config(self.write(self.base(pdf_name='x.pdf', icon='logo.png')))
        self.assertIn('SVG', str(ctx.exception))
        self.assertEqual(bt.load_config(self.write(self.base(pdf_name='x.pdf', icon='logo.SVG')))['icon'], 'logo.SVG')

    def test_example_configuration_is_valid(self):
        cfg = bt.load_config(bt.HERE / 'courses' / 'example.json')
        values = {key: cfg[key] for key in ('slug', 'course', 'display_name', 'author')}
        self.assertLessEqual(len(bt.claude_description(cfg, values)), bt.CLAUDE_MAX_DESCRIPTION)
        self.assertEqual(bt.reserved_name_warnings(cfg['slug']), [])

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
        self.assertIn(bt.TEMPLATE / f'{bt.PERSONA}.json', found)
        for target in bt.TARGETS:
            self.assertIn(bt.TEMPLATE / f'{bt.GUIDES[target]}.md', found, target)
        for name, languages in found.items():
            self.assertEqual(languages, set(bt.LANGUAGES), name)

    def test_template_is_rendered_in_the_language_of_the_course(self):
        saved = bt.BUILD, bt.DIST
        try:
            with tempfile.TemporaryDirectory() as tmp:
                bt.BUILD, bt.DIST = Path(tmp) / 'build', Path(tmp) / 'dist'
                for language, short in (('de', 'Tutor mit Belegen'), ('en', 'Tutor with references')):
                    plugin = bt.render_template({'slug': 'x-tutor', 'icon': None}, {**VALUES, 'language': language})
                    manifest = json.loads((plugin / 'plugin.json').read_text(encoding='utf-8'))
                    self.assertTrue(manifest['extensions']['com.openai']['interface']['shortDescription']
                                    .startswith(short))
                    self.assertTrue((plugin / 'skills' / 'x-tutor' / 'agents' / 'openai.yaml').is_file())
                    self.assertEqual([p.name for p in plugin.rglob('*') if bt.VARIANT_RE.match(p.name)], [])
        finally:
            bt.BUILD, bt.DIST = saved


VALUES = {'slug': 'x-tutor', 'course': 'VorlesungX', 'display_name': 'X Tutor', 'author': 'A. Muster',
          'date': '01.01.2026', 'page_count': 3, 'plugin_version': '0.1.0', 'documents': '- x',
          'document_count': 1, 'language': 'en', 'chatai_arcana': 'jdoe/vorlesungx', 'chatai_model_name': 'Model X'}


class Targets(unittest.TestCase):
    def setUp(self):
        self.saved = bt.BUILD, bt.DIST
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        bt.BUILD, bt.DIST = self.root / 'build', self.root / 'dist'

    def tearDown(self):
        bt.BUILD, bt.DIST = self.saved
        self.tmp.cleanup()

    def config(self, **extra):
        path = self.root / 'tutor.json'
        path.write_text(json.dumps({'slug': 'x-tutor', 'course': 'X', 'display_name': 'X Tutor', 'author': 'A',
                                    'plugin_version': '0.1.0', 'pdf_name': 'x.pdf', **extra}), encoding='utf-8')
        return path

    def test_targets_default_and_validation(self):
        self.assertEqual(bt.load_config(self.config())['targets'], ['chatgpt', 'claude'])
        self.assertEqual(bt.load_config(self.config(targets=['claude']))['targets'], ['claude'])
        self.assertEqual(bt.load_config(self.config(targets=['gemini']))['targets'], ['gemini'])
        self.assertEqual(bt.load_config(self.config(targets=list(bt.TARGETS), chatai={'arcana': 'jdoe/x'}))['targets'],
                         list(bt.TARGETS))
        self.assertNotIn('gemini', bt.DEFAULTS['targets'])
        self.assertNotIn('chatai', bt.DEFAULTS['targets'])
        for bad, word in (([], 'non-empty'), ('claude', 'non-empty'), (['copilot'], 'copilot'),
                          (['claude', 'claude'], 'twice')):
            with self.assertRaises(SystemExit) as ctx:
                bt.load_config(self.config(targets=bad))
            self.assertIn(word, str(ctx.exception))

    def test_skill_description_is_one_line(self):
        for target in bt.SKILL_TARGETS:
            self.assertTrue((bt.DESCRIPTIONS / f'{target}.txt').is_file(), target)
            text = bt.skill_description(target, VALUES)  # render stops on an unknown placeholder
            self.assertNotIn('\n', text)
            self.assertIn('VorlesungX', text)
        self.assertLessEqual(len(bt.skill_description('claude', VALUES)), bt.CLAUDE_MAX_DESCRIPTION)
        self.assertEqual(bt.claude_description({'slug': 'x-tutor'}, VALUES), bt.skill_description('claude', VALUES))

    def test_claude_description_limits(self):
        with self.assertRaises(SystemExit) as ctx:
            bt.claude_description({'slug': 'x' * 65}, VALUES)
        self.assertIn('65', str(ctx.exception))
        self.assertEqual(bt.claude_description({'slug': 'x' * 64}, VALUES),
                         bt.skill_description('claude', VALUES))
        with self.assertRaises(SystemExit) as ctx:
            bt.claude_description({'slug': 'x-tutor'}, {**VALUES, 'course': 'Y' * 1100})
        self.assertIn('1024', str(ctx.exception))
        base = len(bt.skill_description('claude', {**VALUES, 'course': 'Y'}))
        exact = {**VALUES, 'course': 'Y' * (bt.CLAUDE_MAX_DESCRIPTION - base + 1)}
        self.assertEqual(len(bt.claude_description({'slug': 'x-tutor'}, exact)), bt.CLAUDE_MAX_DESCRIPTION)

    def test_reserved_words_in_the_slug_give_a_warning(self):
        self.assertEqual(bt.reserved_name_warnings('x-tutor'), [])
        self.assertEqual(bt.reserved_name_warnings('claude-tutor'),
                         ['slug contains "claude": claude.ai may reject a skill of that name'])
        self.assertEqual(len(bt.reserved_name_warnings('anthropic-claude')), 2)

    def render_both(self, language='en'):
        values = {**VALUES, 'language': language}
        plugin = bt.render_template({'slug': 'x-tutor', 'icon': None, 'targets': list(bt.TARGETS)}, values)
        return values, plugin

    def test_render_template_leaves_out_descriptions_and_guides_and_sets_the_chatgpt_description(self):
        _, plugin = self.render_both()
        self.assertFalse((plugin / 'skill-description').exists())
        self.assertEqual([p.name for p in plugin.rglob('*') if p.name.startswith('INSTALL')], [])
        self.assertFalse(bt.DIST.exists())
        text = (plugin / 'skills' / 'x-tutor' / 'SKILL.md').read_text(encoding='utf-8')
        lines = text.split('\n')
        self.assertEqual(lines[0], '---')
        head = lines[1:lines.index('---', 1)]
        self.assertEqual([l.split(':')[0] for l in head], ['name', 'description'])
        self.assertEqual(head[1], 'description: ' + bt.skill_description('chatgpt', VALUES))

    def test_render_claude(self):
        values, plugin = self.render_both()
        skill = plugin / 'skills' / 'x-tutor'
        (skill / 'references').mkdir(exist_ok=True)
        (skill / 'references' / 'p.md').write_text('page', encoding='utf-8')
        description = bt.claude_description({'slug': 'x-tutor'}, values)
        folder = bt.render_claude({'slug': 'x-tutor'}, values, skill, description)
        self.assertEqual(folder, bt.BUILD / 'x-tutor' / 'claude.ai' / 'x-tutor')
        self.assertTrue((folder / 'SKILL.md').is_file())
        self.assertTrue((folder / 'scripts').is_dir())
        self.assertTrue((folder / 'references' / 'p.md').is_file())
        self.assertFalse((folder / 'agents').exists())
        self.assertTrue((skill / 'agents').exists())
        claude = (folder / 'SKILL.md').read_text(encoding='utf-8')
        chatgpt = (skill / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('description: ' + description + '\n', claude)
        self.assertEqual(claude.split('\n---\n', 1)[1], chatgpt.split('\n---\n', 1)[1])
        self.assertNotEqual(claude.split('\n---\n', 1)[0], chatgpt.split('\n---\n', 1)[0])

    def test_guides_are_written_per_target_and_name_their_zip(self):
        for language in bt.LANGUAGES:
            values = {**VALUES, 'language': language}
            for target, name, head in (('chatgpt', 'INSTALL-x-tutor-chatgpt.md', '# Installation in ChatGPT:'),
                                       ('claude', 'INSTALL-x-tutor-claude.md', '# Installation in Claude:'),
                                       ('gemini', 'INSTALL-x-tutor-gemini.md', '# Installation in Gemini:'),
                                       ('chatai', 'INSTALL-x-tutor-chatai.md', '# Installation in Chat AI:')):
                for version in ('0.1.0', '0.1.0-dry-run'):
                    zip_file = bt.zip_name('x-tutor', version, target)
                    extension = '.json' if target == 'chatai' else '.zip'
                    self.assertEqual(zip_file, f'x-tutor-{version}-{target}{extension}')
                    path = bt.write_guide({'slug': 'x-tutor'}, values, target, zip_file)
                    self.assertEqual(path, bt.DIST / name)
                    text = path.read_text(encoding='utf-8')
                    self.assertTrue(text.startswith(head), (language, target))
                    self.assertIn(zip_file, text)

    def test_guides_know_zip_name_and_plugin_version(self):
        saved = bt.TEMPLATE
        try:
            with tempfile.TemporaryDirectory() as tmp:
                bt.TEMPLATE = Path(tmp)
                (bt.TEMPLATE / 'INSTALL-chatgpt.en.md').write_text('{{zip_name}} {{plugin_version}}', encoding='utf-8')
                path = bt.write_guide({'slug': 'x-tutor'}, {**VALUES, 'language': 'en'}, 'chatgpt', 'z.zip')
                self.assertEqual(path.read_text(encoding='utf-8'), 'z.zip 0.1.0')
        finally:
            bt.TEMPLATE = saved

    def test_targets_are_named_symmetrically(self):
        self.assertEqual(set(bt.TARGET_SUFFIX), set(bt.TARGETS))
        self.assertEqual(set(bt.GUIDES), set(bt.TARGETS))
        self.assertEqual(set(bt.TARGET_NAMES), set(bt.TARGETS))
        self.assertEqual(set(bt.TARGET_EXTENSION), set(bt.TARGETS))
        self.assertEqual(set(bt.TARGETS), set(bt.SKILL_TARGETS) | {'chatai'})
        self.assertEqual(len(set(bt.TARGET_SUFFIX.values())), len(bt.TARGETS))
        self.assertEqual(len(set(bt.GUIDES.values())), len(bt.TARGETS))
        for target in bt.TARGETS:
            self.assertEqual(bt.TARGET_SUFFIX[target], f'-{target}')
            self.assertEqual(bt.GUIDES[target], f'INSTALL-{target}')
            for language in bt.LANGUAGES:
                self.assertTrue((bt.TEMPLATE / f'{bt.GUIDES[target]}.{language}.md').is_file(), (target, language))
        self.assertEqual(sorted(p.name for p in bt.TEMPLATE.glob('INSTALL*')),
                         sorted(f'{bt.GUIDES[t]}.{l}.md' for t in bt.TARGETS for l in bt.LANGUAGES))

    def test_frontmatter_value_quotes_only_when_needed(self):
        for text in ('Beantworte Fragen zu VorlesungX von A. Muster; mit Fundstelle, ohne externes Wissen.',
                     'Answer questions about C# and 3:2 ratios (Prof. Doe), e.g. "quoted" words'):
            self.assertEqual(bt.frontmatter_value(text), text)
        for text in ('Answer questions about Physics: Mechanics', 'Answer about X #1', 'ends with colon:',
                     '#starts with a hash', '"starts with a quote', '- dash', '1.5', 'yes', 'trailing '):
            quoted = bt.frontmatter_value(text)
            self.assertTrue(quoted.startswith('"') and quoted.endswith('"'), text)
            self.assertEqual(json.loads(quoted), text)

    def test_course_names_with_colon_or_hash_keep_the_frontmatter_valid(self):
        values = {**VALUES, 'course': 'Physik: Mechanik #2'}
        plugin = bt.render_template({'slug': 'x-tutor', 'icon': None, 'targets': list(bt.TARGETS)}, values)
        skill = plugin / 'skills' / 'x-tutor'
        folder = bt.render_claude({'slug': 'x-tutor'}, values, skill, bt.claude_description({'slug': 'x-tutor'}, values))
        for path, target in ((skill / 'SKILL.md', 'chatgpt'), (folder / 'SKILL.md', 'claude')):
            head = path.read_text(encoding='utf-8').split('\n')[1:3]
            self.assertEqual(head[0], 'name: x-tutor')
            self.assertTrue(head[1].startswith('description: "'), head[1])
            self.assertEqual(json.loads(head[1][len('description: '):]), bt.skill_description(target, values))

    def test_quotes_and_backslashes_in_names_are_rejected(self):
        for key in bt.QUOTED_FIELDS:
            for bad in ('Say "hi"', 'a\\b', 'two\nlines'):
                with self.assertRaises(SystemExit) as ctx:
                    bt.load_config(self.config(**{key: bad}))
                self.assertIn(key, str(ctx.exception))
        self.assertEqual(bt.load_config(self.config(course='Physik: Mechanik \u201eI\u201c'))['course'],
                         'Physik: Mechanik \u201eI\u201c')

    def make_skill(self, folder, pages=('references/p1.md',)):
        folder.mkdir(parents=True)
        (folder / 'SKILL.md').write_text('---\nname: x-tutor\n---\n', encoding='utf-8')
        for page in pages:
            (folder / page).parent.mkdir(parents=True, exist_ok=True)
            (folder / page).write_text('page', encoding='utf-8')

    def corpus(self, pdf):
        return {'pages': [{'path': 'references/p1.md'}],
                'documents': [{'id': 'notes', 'pdf_name': 'n.pdf', 'sha256': hashlib.sha256(pdf).hexdigest()}]}

    def test_claude_zip_layout_and_check(self):
        folder = self.root / 'claude.ai' / 'x-tutor'
        self.make_skill(folder)
        pdf = self.root / 'n.pdf'
        pdf.write_bytes(b'%PDF made up')
        docs = [{'id': 'notes', 'pdf_name': 'n.pdf'}]
        target, count = bt.build_zip(self.root / 'c.zip', folder, 'x-tutor', docs, {'notes': {'pdf': pdf}})
        self.assertEqual(count, 3)
        names = zipfile.ZipFile(target).namelist()
        self.assertEqual({n.split('/')[0] for n in names}, {'x-tutor'})
        self.assertIn('x-tutor/SKILL.md', names)
        self.assertIn('x-tutor/assets/n.pdf', names)
        bt.check_zip(target, 'x-tutor', self.corpus(b'%PDF made up'))
        with self.assertRaises(SystemExit):
            bt.check_zip(target, 'x-tutor', self.corpus(b'other'))

    def test_chatgpt_zip_layout(self):
        folder = self.root / 'build' / 'x-tutor' / 'x-tutor'
        self.make_skill(folder / 'skills' / 'x-tutor')
        pdf = self.root / 'n.pdf'
        pdf.write_bytes(b'%PDF made up')
        prefix = bt.skill_in_zip({'slug': 'x-tutor'}, 'chatgpt')
        self.assertEqual(prefix, 'x-tutor/skills/x-tutor')
        self.assertEqual(bt.skill_in_zip({'slug': 'x-tutor'}, 'claude'), 'x-tutor')
        target, _ = bt.build_zip(self.root / 'p.zip', folder, prefix, [{'id': 'notes', 'pdf_name': 'n.pdf'}],
                                 {'notes': {'pdf': pdf}})
        bt.check_zip(target, prefix, self.corpus(b'%PDF made up'))

    def test_check_zip_stops_on_missing_parts(self):
        pdf = self.root / 'n.pdf'
        pdf.write_bytes(b'%PDF made up')
        docs = [{'id': 'notes', 'pdf_name': 'n.pdf'}]
        data = {'notes': {'pdf': pdf}}
        corpus = self.corpus(b'%PDF made up')
        no_skill = self.root / 'a' / 'x-tutor'
        self.make_skill(no_skill)
        (no_skill / 'SKILL.md').unlink()
        target, _ = bt.build_zip(self.root / 'a.zip', no_skill, 'x-tutor', docs, data)
        with self.assertRaises(SystemExit) as ctx:
            bt.check_zip(target, 'x-tutor', corpus)
        self.assertIn('SKILL.md', str(ctx.exception))
        no_page = self.root / 'b' / 'x-tutor'
        self.make_skill(no_page, pages=())
        target, _ = bt.build_zip(self.root / 'b.zip', no_page, 'x-tutor', docs, data)
        with self.assertRaises(SystemExit) as ctx:
            bt.check_zip(target, 'x-tutor', corpus)
        self.assertIn('page extracts', str(ctx.exception))
        no_pdf = self.root / 'c' / 'x-tutor'
        self.make_skill(no_pdf)
        target, _ = bt.build_zip(self.root / 'c.zip', no_pdf, 'x-tutor', [], {})
        with self.assertRaises(SystemExit) as ctx:
            bt.check_zip(target, 'x-tutor', corpus)
        self.assertIn('missing', str(ctx.exception))


def made_up_document(count):
    """Data of a made-up document of count pages, as read_document returns it."""
    texts = [f'Mondgras {n}\nDas Blubberfeld {n} trägt Quarzlinge.\nSeite {n}\n' for n in range(1, count + 1)]
    return {'texts': texts, 'per_page': [(None, [], None)] * count, 'headings': [f'Mondgras {n}' for n in range(1, count + 1)],
            'printed': [str(n) for n in range(1, count + 1)], 'roles': ['content'] * count, 'labels': [str(n) for n in range(1, count + 1)],
            'labels_defined': True, 'unnumbered': 0, 'content': 0, 'sections': [], 'date': '01.12.2026'}


class Gemini(unittest.TestCase):
    CFG = {'slug': 'x-tutor', 'icon': None, 'course': 'VorlesungX', 'author': 'A. Muster', 'toc_heading': None}

    def setUp(self):
        self.saved = bt.BUILD, bt.DIST
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        bt.BUILD, bt.DIST = self.root / 'build', self.root / 'dist'
        self.addCleanup(self.restore)

    def restore(self):
        bt.BUILD, bt.DIST = self.saved

    def build(self, pages=12, documents=1):
        """Plugin and Gemini skill of a made-up course: the steps of main() without PDF reading."""
        plugin = bt.render_template(self.CFG, {**VALUES, 'language': 'de'})
        skill = plugin / 'skills' / 'x-tutor'
        docs, data, items, documents_ = [], {}, [], []
        for k in range(documents):
            doc = {'id': f'teil-{k + 1}', 'title': f'Teil {k + 1}', 'pdf_name': f'teil-{k + 1}.pdf'}
            pdf = self.root / doc['pdf_name']
            pdf.write_bytes(b'%PDF made up ' + bytes([k]))
            d = {**made_up_document(pages), 'pdf': pdf, 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest()}
            docs.append(doc)
            data[doc['id']] = d
            items += bt.write_document(skill, doc, d)
            documents_.append({'id': doc['id'], 'title': doc['title'], 'pdf_name': doc['pdf_name'], 'version': d['date'],
                               'sha256': d['sha256'], 'page_count': pages, 'sections': []})
        corpus = {'course': 'VorlesungX', 'author': 'A. Muster', 'documents': documents_, 'pages': items}
        bt.write_references(skill / 'references', corpus, bt.source_index(self.CFG, docs, data, items))
        description = bt.gemini_description(self.CFG, VALUES)
        folder, gemini_corpus = bt.render_gemini(self.CFG, {**VALUES, 'language': 'de'}, skill, description, docs, data,
                                                 corpus)
        return skill, folder, gemini_corpus, docs, data

    def test_zip_has_the_skill_in_its_root_and_bundled_page_extracts(self):
        skill, folder, corpus, docs, data = self.build()
        bt.check_gemini(bt.zip_files(folder, '', docs, data))
        target, count = bt.build_zip(self.root / 'g.zip', folder, bt.skill_in_zip(self.CFG, 'gemini'), docs, data)
        with zipfile.ZipFile(target) as z:
            names = sorted(z.namelist())
        self.assertEqual(names, ['SKILL.md', 'assets/teil-1.pdf', 'references/corpus.json', 'references/source-index.md',
                                 'references/teil-1.md', 'scripts/search_notes.py'])
        self.assertEqual(count, len(names))
        self.assertEqual(corpus['pages'][2]['path'], 'references/teil-1.md#pdf-003')
        self.assertIn('[Read page](teil-1.md#pdf-003)', (folder / 'references' / 'source-index.md').read_text(encoding='utf-8'))
        sys.dont_write_bytecode = True
        bodies = [p['body'] for p in bt.load_search(skill).load(skill)[1]]
        bt.check_zip(target, '', corpus, bodies)
        with self.assertRaises(SystemExit) as ctx:
            bt.check_zip(target, '', corpus, bodies[1:])
        self.assertIn('search', str(ctx.exception))

    def test_file_count_does_not_grow_with_pages(self):
        _, folder, _, docs, data = self.build(pages=130)
        files = bt.zip_files(folder, '', docs, data)
        self.assertLess(len(files), bt.GEMINI_MAX_FILES)
        self.assertEqual(len(files), 6)
        self.assertEqual((folder / 'references' / 'teil-1.md').read_text(encoding='utf-8').count('<a id="pdf-'), 131)

    def test_too_many_files_or_bytes_stop_the_build(self):
        _, folder, _, docs, data = self.build(pages=2, documents=49)
        with self.assertRaises(SystemExit) as ctx:
            bt.check_gemini(bt.zip_files(folder, '', docs, data))
        self.assertIn('102 files', str(ctx.exception))
        self.assertIn('at most 100 files', str(ctx.exception))
        with self.assertRaises(SystemExit) as ctx:
            bt.gemini_limits(10, bt.GEMINI_MAX_BYTES + 1, at_least=True)
        self.assertIn('at least 10 files and 100.0 MB', str(ctx.exception))
        bt.gemini_limits(bt.GEMINI_MAX_FILES, bt.GEMINI_MAX_BYTES)

    def test_only_accepted_file_types(self):
        bt.gemini_file_types(['SKILL.md', 'assets/a.PDF', 'scripts/s.py', 'references/c.json'])
        for bad in ('assets/icon.png', 'scripts/__pycache__/s.py', 'scripts/s.pyc', 'LICENSE'):
            with self.assertRaises(SystemExit) as ctx:
                bt.gemini_file_types(['SKILL.md', bad])
            self.assertIn(bad, str(ctx.exception))

    def test_name_and_description_rules(self):
        description = bt.gemini_description(self.CFG, VALUES)
        self.assertEqual(description, bt.skill_description('gemini', VALUES))
        self.assertLessEqual(len(description), bt.GEMINI_MAX_DESCRIPTION)
        self.assertEqual(bt.gemini_description({'slug': 'x' * 64}, VALUES), description)
        for slug in ('x' * 65, 'X-Tutor', 'x_tutor'):
            with self.assertRaises(SystemExit) as ctx:
                bt.gemini_description({'slug': slug}, VALUES)
            self.assertIn('Gemini skill name', str(ctx.exception))
        with self.assertRaises(SystemExit) as ctx:
            bt.gemini_description(self.CFG, {**VALUES, 'course': 'Y' * 1100})
        self.assertIn('1024', str(ctx.exception))

    def test_skill_md_describes_the_layout_of_its_target(self):
        skill, folder, _, _, _ = self.build()
        values = {**VALUES, 'language': 'de'}
        claude = bt.render_claude(self.CFG, values, skill, bt.claude_description(self.CFG, values))
        bundled, single = bt.LAYOUT_TEXT['bundled'], bt.LAYOUT_TEXT['pages']
        gemini = (folder / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn(bundled['references_layout'], gemini)
        self.assertIn(bundled['references_hint'], gemini)
        self.assertNotIn(single['references_layout'], gemini)
        self.assertIn('description: ' + bt.skill_description('gemini', values) + '\n', gemini)
        for path in (skill / 'SKILL.md', claude / 'SKILL.md'):
            text = path.read_text(encoding='utf-8')
            self.assertIn('`references/<Kennung>/` enthält seitenweise Textauszüge der Originale, jeweils mit', text)
            self.assertIn('darin suchen.\n4. ', text)
            self.assertNotIn(bundled['references_layout'], text)
            self.assertNotIn('<a id=', text)
        self.assertFalse((folder / 'agents').exists())
        self.assertFalse((folder / 'references' / 'teil-1').exists())


class Variants(unittest.TestCase):
    """Marker blocks in template texts and the instructions of the skill targets, which they must not change."""
    SKILL = bt.TEMPLATE / 'skills' / '{{slug}}' / 'SKILL.md'
    # SHA-256 of the instructions of the skill targets (SKILL.md without the Chat AI parts, placeholders not
    # replaced). It guards them against changes made for Chat AI: change it only when the instructions of ChatGPT,
    # Claude and Gemini are changed on purpose (then rebuild every course with a new --plugin-version).
    SKILL_SHA256 = '64c0ab03d8ac3b9b5a4b3a09624d2327f3e46152ebf27cff8a5f45dabd9bd434'

    def test_blocks_are_kept_or_removed_with_their_lines(self):
        text = 'a\n<!-- only: skill -->\nb\n<!-- end -->\n<!-- only: chatai -->\nc\n<!-- end -->\nd\n'
        self.assertEqual(bt.select_variant(text, 'skill'), 'a\nb\nd\n')
        self.assertEqual(bt.select_variant(text, 'chatai'), 'a\nc\nd\n')
        self.assertEqual(bt.select_variant('no markers\n<!-- other -->', 'chatai'), 'no markers\n<!-- other -->')

    def test_malformed_blocks_stop(self):
        for text, word in (('<!-- only: skill -->\na\n', 'not closed'), ('a\n<!-- end -->\n', 'closes no block'),
                           ('<!-- only: copilot -->\n<!-- end -->\n', 'unknown variant'),
                           ('<!-- only: skill -->\n<!-- only: chatai -->\n<!-- end -->\n', 'inside another')):
            with self.assertRaises(SystemExit) as ctx:
                bt.select_variant(text, 'skill')
            self.assertIn(word, str(ctx.exception))

    def test_instructions_of_the_skill_targets_are_unchanged(self):
        text = self.SKILL.read_text(encoding='utf-8')
        # resolved independently of select_variant: Chat AI blocks out, marker lines of skill blocks out
        resolved = re.sub(r'<!-- only: chatai -->\n.*?<!-- end -->\n', '', text, flags=re.S)
        resolved = re.sub(r'^(<!-- only: skill -->|<!-- end -->)\n', '', resolved, flags=re.M)
        skill = bt.skill_template('skill')
        self.assertEqual(skill, resolved)
        self.assertTrue(skill.startswith('---\nname: {{slug}}\n'))
        self.assertEqual(hashlib.sha256(skill.encode('utf-8')).hexdigest(), self.SKILL_SHA256)

    def test_rendered_skill_md_has_no_markers(self):
        saved = bt.BUILD, bt.DIST
        try:
            with tempfile.TemporaryDirectory() as tmp:
                bt.BUILD, bt.DIST = Path(tmp) / 'build', Path(tmp) / 'dist'
                cfg = {'slug': 'x-tutor', 'icon': None}
                plugin = bt.render_template(cfg, VALUES)
                skill = plugin / 'skills' / 'x-tutor'
                claude = bt.render_claude(cfg, VALUES, skill, bt.claude_description(cfg, VALUES))
                expected = bt.render(bt.skill_template('skill'), {
                    **bt.LAYOUT_TEXT['pages'], **VALUES,
                    'skill_description': bt.frontmatter_value(bt.skill_description('chatgpt', VALUES))})
                self.assertEqual((skill / 'SKILL.md').read_text(encoding='utf-8'), expected)
                for path in plugin.rglob('*'):
                    if path.is_file() and path.suffix in bt.TEXT_SUFFIXES:
                        self.assertNotIn('<!-- only:', path.read_text(encoding='utf-8'), path)
                self.assertNotIn('<!-- only:', (claude / 'SKILL.md').read_text(encoding='utf-8'))
                self.assertFalse(any(p.name.startswith(bt.PERSONA) for p in plugin.rglob('*')))
        finally:
            bt.BUILD, bt.DIST = saved

    def test_every_template_renders_with_and_without_chatai(self):
        for chatai in (None, {'arcana': 'jdoe/x'}):
            values = {**VALUES, **bt.chatai_values({'chatai': chatai}), **bt.LAYOUT_TEXT['pages'],
                      'skill_description': 'd', 'zip_name': 'z'}
            for src in bt.TEMPLATE.rglob('*'):
                if src.is_file() and src.suffix in bt.TEXT_SUFFIXES and '__pycache__' not in src.parts:
                    for variant in bt.VARIANTS:
                        bt.render(bt.select_variant(src.read_text(encoding='utf-8'), variant), values)


class ChatAI(unittest.TestCase):
    def setUp(self):
        self.saved = bt.BUILD, bt.DIST, bt.TEMPLATE
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        bt.BUILD, bt.DIST = self.root / 'build', self.root / 'dist'
        self.addCleanup(self.restore)

    def restore(self):
        bt.BUILD, bt.DIST, bt.TEMPLATE = self.saved

    def config(self, **extra):
        path = self.root / 'tutor.json'
        path.write_text(json.dumps({'slug': 'x-tutor', 'course': 'VorlesungX', 'display_name': 'X Tutor',
                                    'author': 'A. Muster', 'plugin_version': '0.1.0', 'pdf_name': 'x.pdf', **extra}),
                        encoding='utf-8')
        return path

    def test_configuration(self):
        cfg = bt.load_config(self.config(targets=['chatai'], chatai={'arcana': 'jdoe/vorlesungx'}))
        self.assertEqual(cfg['chatai'], {'arcana': 'jdoe/vorlesungx'})  # no defaults added to the configuration
        self.assertEqual(bt.chatai_values(cfg), {'chatai_arcana': 'jdoe/vorlesungx',
                                                 'chatai_model_name': bt.CHATAI_DEFAULTS['model_name']})
        cfg = bt.load_config(self.config(chatai={'arcana': 'jdoe/x', 'model': 'm', 'model_name': 'M'}))
        self.assertEqual(cfg['targets'], ['chatgpt', 'claude'])  # the key without the target is allowed
        self.assertEqual(bt.chatai_values(cfg)['chatai_model_name'], 'M')
        self.assertEqual(bt.chatai_values(bt.load_config(self.config())),
                         {'chatai_arcana': '', 'chatai_model_name': ''})
        for chatai, word in ((None, 'needs the collection'), ({}, 'needs the collection'),
                             ({'model': 'm'}, 'needs the collection'), ('jdoe/x', 'object'),
                             ({'arcana': 'jdoe/x', 'colour': 'red'}, 'colour'), ({'arcana': 5}, 'chatai.arcana'),
                             ({'arcana': 'jdoe/x', 'model_name': 'two\nlines'}, 'chatai.model_name'),
                             ({'arcana': 'jdoe/x', 'model': ''}, 'chatai.model')):
            extra = {} if chatai is None else {'chatai': chatai}
            with self.assertRaises(SystemExit) as ctx:
                bt.load_config(self.config(targets=['chatai'], **extra))
            self.assertIn(word, str(ctx.exception))
        for arcana in ('jdoe', 'jdoe/', '/x', 'jdoe/x/y', 'j doe/x', 'jdoe/x '):
            with self.assertRaises(SystemExit) as ctx:
                bt.load_config(self.config(targets=['chatai'], chatai={'arcana': arcana}))
            self.assertIn('<owner>/<name>', str(ctx.exception))

    def build(self, language='de', documents=1):
        cfg = {'slug': 'x-tutor', 'display_name': 'X Tutor', 'chatai': {'arcana': 'jdoe/vorlesungx'}}
        values = {**VALUES, 'language': language, **bt.chatai_values(cfg)}
        docs, data = [], {}
        for k in range(documents):
            doc = {'id': f'teil-{k + 1}', 'title': f'Teil {k + 1}', 'pdf_name': f'teil-{k + 1}.pdf'}
            docs.append(doc)
            data[doc['id']] = made_up_document(1 + k)
        path = bt.DIST / bt.zip_name('x-tutor', '0.1.0-dry-run', 'chatai')
        length = bt.write_persona(cfg, values, docs, data, path)
        return path, length, json.loads(path.read_text(encoding='utf-8'))

    def test_persona(self):
        path, length, persona = self.build(documents=2)
        self.assertEqual(path, bt.DIST / 'x-tutor-0.1.0-dry-run-chatai.json')
        self.assertEqual(list(persona), ['title', 'subtitle', 'model-name', 'model', 'temperature', 'top_p',
                                         'enable_tools', 'tools', 'arcana', 'messages'])
        self.assertEqual(persona['title'], 'X Tutor')
        self.assertEqual((persona['model'], persona['model-name']),
                         (bt.CHATAI_DEFAULTS['model'], bt.CHATAI_DEFAULTS['model_name']))
        self.assertEqual((persona['temperature'], persona['top_p'], persona['enable_tools']), (0.2, 0.5, True))
        self.assertEqual(list(persona['tools']), list(bt.CHATAI_TOOLS))
        self.assertEqual({k for k, v in persona['tools'].items() if v}, {'arcana_tools', 'browser_storage'})
        self.assertEqual(persona['arcana'], {'id': 'jdoe/vorlesungx'})
        self.assertEqual([m['role'] for m in persona['messages']], ['system', 'info'])
        prompt = persona['messages'][0]['content']
        self.assertEqual(length, len(prompt))
        self.assertIn('- `teil-1.pdf`: Teil 1, Stand 01.12.2026, 1 PDF-Seite\n- `teil-2.pdf`: Teil 2, Stand 01.12.2026, '
                      '2 PDF-Seiten\n', prompt)
        self.assertTrue(prompt.startswith('# X Tutor\n\n## Rolle'))
        self.assertIn('Arcana-Sammlung `jdoe/vorlesungx`', prompt)
        self.assertEqual(prompt, (bt.BUILD / 'x-tutor' / 'chatai' / 'system-prompt.md').read_text(encoding='utf-8'))
        self.assertIn('"title": "X Tutor"', path.read_text(encoding='utf-8'))  # indent 2, UTF-8 as text

    def test_instructions_name_nothing_of_the_skill(self):
        _, _, persona = self.build()
        prompt = persona['messages'][0]['content']
        for word in bt.CHATAI_FORBIDDEN + ('<!--', '{{', '---\nname:', 'Kennung', '`toc`'):
            self.assertNotIn(word, prompt)
        skill = bt.render(bt.skill_template('skill'), {**VALUES, **bt.LAYOUT_TEXT['pages'], 'skill_description': 'd'})
        # the parts both share keep their wording
        for heading in re.findall(r'^## .+$', skill, flags=re.M):
            self.assertIn(heading, prompt)
        self.assertIn(skill.split('## Qualitätsprüfung', 1)[1], prompt)

    def test_persona_texts_in_both_languages(self):
        for language, words in (('de', ('VorlesungX', 'jdoe/vorlesungx', 'schalte', 'angewiesen')),
                                ('en', ('VorlesungX', 'jdoe/vorlesungx', 'switch on', 'instructed'))):
            _, _, persona = self.build(language)
            text = persona['subtitle'] + ' ' + persona['messages'][1]['content']
            for word in words:
                self.assertIn(word, text, language)
            self.assertNotIn('{{', text)
        self.assertNotEqual(self.build('de')[2]['subtitle'], self.build('en')[2]['subtitle'])

    def test_skill_words_in_the_instructions_stop_the_build(self):
        bt.TEMPLATE = self.root / 'template'
        (bt.TEMPLATE / 'skills' / '{{slug}}').mkdir(parents=True)
        for text, word in (('see references/x.md\n', 'references/'),
                           ('<!-- only: chatai -->\nrun search_notes\n<!-- end -->\n', 'search_notes')):
            (bt.TEMPLATE / 'skills' / '{{slug}}' / 'SKILL.md').write_text(text, encoding='utf-8')
            with self.assertRaises(SystemExit) as ctx:
                bt.chatai_instructions(VALUES, [], {})
            self.assertIn(word, str(ctx.exception))

    def test_check_persona(self):
        path, _, persona = self.build()
        listing = '- `teil-1.pdf`: Teil 1, Stand 01.12.2026, 1 PDF-Seite'
        self.assertGreater(bt.check_persona(path, 'jdoe/vorlesungx', listing), 1000)
        for change, word in ((lambda p: p.pop('model'), 'lacks model'),
                             (lambda p: p['messages'].pop(0), 'system prompt'),
                             (lambda p: p.update(arcana={'id': 'other/x'}), 'collection'),
                             (lambda p: p['messages'][0].update(content='# X'), 'list of documents')):
            broken = json.loads(json.dumps(persona))
            change(broken)
            path.write_text(json.dumps(broken), encoding='utf-8')
            with self.assertRaises(SystemExit) as ctx:
                bt.check_persona(path, 'jdoe/vorlesungx', listing)
            self.assertIn(word, str(ctx.exception))
        path.write_text('{', encoding='utf-8')
        with self.assertRaises(SystemExit):
            bt.check_persona(path, 'jdoe/vorlesungx', listing)


class SkillContract(unittest.TestCase):
    """SKILL.md names commands, options and texts of the search script and the page extracts."""
    SKILL = bt.TEMPLATE / 'skills' / '{{slug}}' / 'SKILL.md'
    SCRIPT = bt.TEMPLATE / 'skills' / '{{slug}}' / 'scripts' / 'search_notes.py'

    def help(self, *command):
        return subprocess.run([sys.executable, '-B', str(self.SCRIPT), *command, '--help'], capture_output=True,
                              text=True, check=True).stdout

    def test_commands_and_options_in_skill_md_exist(self):
        text = self.SKILL.read_text(encoding='utf-8')
        calls = re.findall(r'search_notes\.py (\w+)([^`]*)`', text)
        self.assertGreaterEqual(len(calls), 3)
        everything = ''
        for command, rest in calls:
            usage = self.help(command)
            everything += usage
            for option in re.findall(r'--[a-z-]+', rest):
                self.assertIn(option, usage, command)
        for option in set(re.findall(r'`(--[a-z-]+)', text)):
            self.assertIn(option, everything)

    def test_skill_md_quotes_the_head_of_unnumbered_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp)
            data = {'texts': ['some text'], 'per_page': [(None, [], None)], 'headings': [None], 'printed': [None],
                    'roles': ['content'], 'date': '01.01.2026'}
            bt.write_document(skill, {'id': 'notes', 'pdf_name': 'n.pdf', 'title': 'Notes'}, data)
            head = next(line for line in (skill / 'references' / 'notes' / 'pdf-001.md').read_text(
                encoding='utf-8').splitlines() if line.startswith('Printed page:'))
        self.assertIn(f'`{head}`', self.SKILL.read_text(encoding='utf-8'))

    def test_document_lines_in_both_languages(self):
        one = {'texts': ['a'], 'date': '01.01.2026'}
        two = {'texts': ['a', 'b'], 'date': '01.01.2026'}
        doc = {'id': 'notes', 'pdf_name': 'n.pdf', 'title': 'Notes'}
        self.assertTrue(bt.document_line(doc, one, 'de').endswith('1 PDF-Seite (Kennung `notes`)'))
        self.assertTrue(bt.document_line(doc, two, 'de').endswith('2 PDF-Seiten (Kennung `notes`)'))
        self.assertEqual(bt.document_line(doc, one, 'en'), '- `assets/n.pdf`: Notes, version 01.01.2026, 1 PDF page (id `notes`)')
        self.assertTrue(bt.document_line(doc, two, 'en').endswith('2 PDF pages (id `notes`)'))


if __name__ == '__main__':
    unittest.main()
