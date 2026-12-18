#!/usr/bin/env python3
"""Build a course tutor (ChatGPT plugin, Claude skill, Gemini skill, Chat AI persona) from the course materials.

Takes a course configuration (tutor.json, kept with the course materials) and the PDFs
(lecture notes, slide decks, exercise sheets, ...), renders the tutor from template/ into
build/<slug>/, writes a text extract of every page, the corpus and the source index, and
measures how well the search finds the material. For every target in "targets" it writes
a tutor file and the students' installation guide to dist/: a ZIP with the PDFs for
ChatGPT (plugin), Claude (skill) and Gemini (skill), and a persona file (JSON, without
the PDFs) for Chat AI of the Academic Cloud, where the lecturer uploads the PDFs to a
collection. Neither the PDFs nor anything extracted from them is written into the
repository; only the version record in the course configuration is updated.

Needs pdftotext (poppler) and pypdf. See README.md.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'template'
BUILD = HERE / 'build'
DIST = HERE / 'dist'
TEXT_SUFFIXES = {'.md', '.json', '.yaml', '.py', '.svg', '.txt'}
REQUIRED = ('slug', 'course', 'display_name', 'author', 'plugin_version')
# What the build makes: a ChatGPT plugin, a skill for claude.ai and a skill for Gemini, each as its own ZIP in dist/
# (the targets with the skill folder and the search script), and a persona file for Chat AI of the Academic Cloud,
# which runs no code and searches the materials in a collection ("Arcana") on the service
SKILL_TARGETS = ('chatgpt', 'claude', 'gemini')
TARGETS = SKILL_TARGETS + ('chatai',)
# Targets of a configuration without "targets": Gemini and Chat AI only on request
DEFAULT_TARGETS = ('chatgpt', 'claude')
TARGET_NAMES = {'chatgpt': 'ChatGPT plugin', 'claude': 'Claude skill', 'gemini': 'Gemini skill',
                'chatai': 'Chat AI persona'}
# Suffix of the file and of the installation guide of a target in dist/: <slug>-<version><suffix>.zip (.json for
# Chat AI)
TARGET_SUFFIX = {'chatgpt': '-chatgpt', 'claude': '-claude', 'gemini': '-gemini', 'chatai': '-chatai'}
TARGET_EXTENSION = {'chatgpt': '.zip', 'claude': '.zip', 'gemini': '.zip', 'chatai': '.json'}
# Installation guides: template/<name>.<language>.md, written to dist/INSTALL-<slug><suffix>.md
GUIDES = {'chatgpt': 'INSTALL-chatgpt', 'claude': 'INSTALL-claude', 'gemini': 'INSTALL-gemini',
          'chatai': 'INSTALL-chatai'}
# Fields of the course configuration that are written into JSON and YAML strings of the template
QUOTED_FIELDS = ('course', 'display_name', 'author')
# Descriptions of the skill in the SKILL.md frontmatter, one per target: template/skill-description/<target>.txt
DESCRIPTIONS = TEMPLATE / 'skill-description'
# Limits of claude.ai for an uploaded skill
CLAUDE_MAX_NAME = 64
CLAUDE_MAX_DESCRIPTION = 1024
# Words that the Agent Skills rules reserve in a skill name
CLAUDE_RESERVED_WORDS = ('claude', 'anthropic')
# Rules of Google's Gemini Apps for an uploaded skill: SKILL.md in the root of the ZIP, name of lower-case letters,
# digits and hyphens, at most 100 files and 100 MB (uncompressed) of the accepted file types
GEMINI_NAME_RE = re.compile(r'[a-z0-9-]+')
GEMINI_MAX_NAME = 64
GEMINI_MAX_DESCRIPTION = 1024
GEMINI_MAX_FILES = 100
GEMINI_MAX_BYTES = 100 * 10 ** 6
GEMINI_FILE_TYPES = ('.md', '.json', '.py', '.pdf', '.svg', '.yaml', '.txt')
# Chat AI of the Academic Cloud: settings of the key "chatai" in the course configuration and their defaults
CHATAI_KEYS = ('arcana', 'model', 'model_name')
CHATAI_DEFAULTS = {'model': 'qwen3-30b-a3b-instruct-2507', 'model_name': 'Qwen 3 30B A3B Instruct 2507'}
# A collection of Chat AI: <owner>/<name>
ARCANA_RE = re.compile(r'[^\s/]+/[^\s/]+')
# The persona the students import: the texts they see in template/<PERSONA>.<language>.json (keys subtitle and info),
# the tools of Chat AI and which of them the tutor switches on (search in the collection, chats kept in the browser)
PERSONA = 'chatai-persona'
CHATAI_TOOLS = ('web_search', 'image_generation', 'image_modification', 'audio_generation', 'arcana_tools', 'arcana',
                'mcp', 'workspace_write_access', 'browser_storage', 'create_docx')
CHATAI_TOOLS_ON = ('arcana_tools', 'browser_storage')
# Words of the skill that must not remain in the instructions for Chat AI, which has no skill folder and no script
CHATAI_FORBIDDEN = ('search_notes', 'references/', 'assets/', 'scripts/', 'Skill-Verzeichnis', 'Skillverzeichnis',
                    'skill-directory')
DEFAULTS = {'toc_heading': None, 'index_heading': None, 'check_query': None, 'source': None, 'icon': None,
            'language': None, 'targets': list(DEFAULT_TARGETS), 'chatai': None}
# Languages of the texts the students see; template files named <name>.<language>.<ext> are their variants
LANGUAGES = ('de', 'en')
VARIANT_RE = re.compile(r'^(?P<stem>.+)\.(?P<language>' + '|'.join(LANGUAGES) + r')(?P<ext>\.[^.]+)$')
ID_RE = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*')

# A page with less text than this is treated as empty (figure, scan, blank page)
MIN_PAGE_CHARS = 20
# Share of empty pages from which a document counts as scanned
MAX_EMPTY_SHARE = 0.5

PAGE = """# Source page {n}

Document: {pdf} ({title})
Version: {version}
Printed page: {printed}
PDF page position: {n}
Section: {section}
Page heading (detected automatically, check it on the page): {heading}

Text extraction may distort equations, columns and diagrams. Verify decisive symbols visually in assets/{pdf}.

<!-- SOURCE TEXT -->
{text}"""

# The page extracts of a document in one file (Gemini, whose skills may have only GEMINI_MAX_FILES files): this
# head, then for every page a line PAGE_ANCHOR with its PAGE_ID and the page extract unchanged (search_notes.py
# reads it back: keep the format in step with PAGE_MARK there)
BUNDLE_HEAD = """# Page extracts: {title}

Document: {pdf}. The extracts of its {count} follow one after the other. Each begins with a line <a id="pdf-NNN"></a> (NNN: PDF page position, e.g. pdf-007), followed by its head lines and its text.
"""
PAGE_ID = 'pdf-{n:03d}'
PAGE_ANCHOR = '<a id="{id}"></a>'

# How SKILL.md describes the page extracts: one file per page (ChatGPT, Claude) or one file per document (Gemini).
# The wording is part of the tutor's instructions, so it lives in the template: first line the beginning of the
# paragraph on references/, further lines a hint that follows the sentence on reading the files directly.
def layout_text(kind):
    lines = (DESCRIPTIONS / f'layout-{kind}.txt').read_text(encoding='utf-8').splitlines()
    hint = ' '.join(lines[1:]).strip()
    return {'references_layout': lines[0], 'references_hint': f' {hint}' if hint else ''}


LAYOUT_TEXT = {kind: layout_text(kind) for kind in ('pages', 'bundled')}

INDEX_HEAD = """# Source index — {course}

Approved sources ({author}):

{documents}

These are navigation aids and literal text extracts, not independent sources. Read full subject sections. For formulas and figures inspect the original PDF.

"""

# Front and back matter: their pages are navigation, which the search ranks lower
NAVIGATION_SECTION = re.compile(
    r'^\s*(contents|table of contents|list of .*|bibliography|references|literature|glossary|index|acronyms|'
    r'abbreviations|inhalt|.*verzeichnis|literatur|quellen|glossar|abkürzungen|table des matières|sommaire|'
    r'bibliographie|glossaire|indice|índice|bibliografía)\s*$', re.I)
SECTION_NUMBER = re.compile(r'^\s*(\d+(?:\.\d+)*|[IVXLC]{2,}|[IVXLC](?=\.)|[A-H](?=\.?\s))\.?\s+')
# A line of a table of contents or an index: text, dot leaders or a wide gap, page number(s) at the end
LEADER_LINE = re.compile(r'(?:\.\s?){3,}\s*[\dIVXLCivxlc][\dIVXLCivxlc ,f.–-]*$|\S\s{4,}\d{1,4}\s*$')
# Page number in a head or foot line. Marked: "Seite 12", "Page 12 of 40", "S. 12", "Folie 12", "12 / 40";
# bare: "- 12 -", "12", or a number set apart at the start or end of the line
MARKED_PAGE_NUMBER = re.compile(r'(?:seite|page|s\.|folie|slide|p\.)\s*(\d{1,4})\b|(\d{1,4})\s*(?:/|of|von)\s*\d{1,4}', re.I)
BARE_PAGE_NUMBER = re.compile(r'^\s*[-–]?\s*(\d{1,4})\s*[-–]?\s*$|\S\s{3,}(\d{1,4})\s*$|^\s*(\d{1,4})\s{3,}\S')
BULLET = re.compile(r'^\s*(?:[•▪◦‣∙·*–-]|\(?[a-z]\)|\(?\d+\)|\d+\s*[=+*/<>])')

NUMBERS = ['no', 'one', 'two', 'three', 'four', 'five', 'six']


# --- reading a PDF ---------------------------------------------------------------------------

def page_texts(pdf):
    """Text of every page as pdftotext -layout prints it (form feeds removed)."""
    try:
        out = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', str(pdf), '-'],
                             check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError as e:
        sys.exit(f'{pdf}: pdftotext cannot read the file ({e.stderr.strip() or e.returncode})')
    pages = out.split('\f')
    if pages and not pages[-1].strip():
        pages.pop()
    return [unicodedata.normalize('NFC', p) for p in pages]


def first_line(text):
    return next((line.strip() for line in text.splitlines() if line.strip()), '')


def compact(line):
    return line.replace(' ', '')


def page_labels(reader, count, warnings):
    """Page labels of the PDF and whether the PDF defines them. Without /PageLabels
    pypdf returns 1..N, which need not be the numbers printed on the pages."""
    try:
        defined = '/PageLabels' in reader.trailer['/Root']
        labels = list(reader.page_labels)
    except Exception:
        defined, labels = False, []
    if len(labels) != count:
        if defined:
            warnings.append(f'page labels unreadable ({len(labels)} labels, {count} pages)')
        defined, labels = False, [str(i + 1) for i in range(count)]
    return labels, defined


def printed_from_page_lines(texts):
    """Printed page numbers read from the head and foot lines, for PDFs without page
    labels. A number counts if its offset to the PDF page is confirmed by at least two
    of the six neighbouring pages, so numbering that restarts (merged slide decks,
    chapters) is followed. Pages without a confirmed number stay unnumbered (None)."""
    offsets = []
    for i, text in enumerate(texts):
        lines = [l for l in text.splitlines() if l.strip()]
        found = set()
        for pattern, window in ((MARKED_PAGE_NUMBER, 5), (BARE_PAGE_NUMBER, 2)):
            for line in lines[:window] + lines[-window:]:
                for m in pattern.finditer(line):
                    value = next(int(g) for g in m.groups() if g)
                    if value >= 1:
                        found.add(value - (i + 1))
        offsets.append(found)
    printed = []
    for i, found in enumerate(offsets):
        near = [offsets[j] for j in range(max(0, i - 3), min(len(texts), i + 4)) if j != i]
        confirmed = [o for o in found if sum(o in f for f in near) >= 2 and i + 1 + o >= 0]
        printed.append(str(i + 1 + min(confirmed, key=abs)) if confirmed else None)
    return printed if sum(p is not None for p in printed) >= min(3, len(texts)) else None


def is_roman(label):
    return re.fullmatch(r'[ivxlcdm]+', label) is not None


def outline_sections(reader, printed):
    """Sections from the PDF bookmarks in document order: level, title, first PDF
    page and its printed page. Empty if the PDF has no usable bookmarks."""
    sections = []

    def walk(entries, level):
        for entry in entries:
            if isinstance(entry, list):
                walk(entry, level + 1)
                continue
            try:
                n = reader.get_destination_page_number(entry) + 1
            except Exception:
                continue
            title = ' '.join(str(getattr(entry, 'title', '')).split())
            if n >= 1 and title:
                sections.append({'level': level, 'title': title, 'pdf_page': n,
                                 'printed_page': printed[n - 1] if n <= len(printed) else None})
    try:
        walk(reader.outline, 0)
    except Exception:
        return []
    if len(sections) >= 4 and len({s['pdf_page'] for s in sections}) <= 1:
        return []  # broken bookmarks that all point to one page
    return sections


def page_sections(sections, count):
    """For every page the section open at its end, the sections starting on it and the
    path from the top level to that section ("2 Thermodynamics > 2.4 Cycles")."""
    current, stack, out = None, [], []
    for n in range(1, count + 1):
        starting = [s for s in sections if s['pdf_page'] == n]
        for s in starting:
            stack = [t for t in stack if t['level'] < s['level']] + [s]
            current = s['title']
        out.append((current, [s['title'] for s in starting], ' > '.join(t['title'] for t in stack) or None))
    return out


def line_key(line):
    """A line with digits and spacing neutralized, to recognize repeated head and foot lines."""
    return re.sub(r'\d+', '#', ' '.join(line.split())).lower()


def page_keys(text):
    return {line_key(l) for l in text.splitlines() if l.strip()}


def boilerplate_lines(texts, course_keys=None):
    """Lines that recur on many pages of the document (page heads, footers, the title in a
    slide master) or in several documents of the course (letterheads of exercise sheets).
    A title repeated on consecutive overlay slides of a short deck is not boilerplate."""
    where = {}
    for i, text in enumerate(texts):
        for key in page_keys(text):
            where.setdefault(key, []).append(i)
    limit = max(3, 0.3 * len(texts))
    out = set()
    for key, pages in where.items():
        consecutive = pages[-1] - pages[0] + 1 == len(pages)
        if len(pages) >= limit and not (consecutive and len(pages) < 0.5 * len(texts)):
            out.add(key)
        elif course_keys and course_keys.get(key, 0) >= 2:
            out.add(key)
    return out


def clean_heading(line):
    # page numbers stand apart from the text in the layout: "12      2.4 Cycles" or "Cycles      37"
    line = re.sub(r'^\s*\d+\s{2,}|\s{2,}\d+\s*$', '', line)
    line = ' '.join(line.split())
    # small capitals come out letter-spaced: "2. T HERMODYNAMICS"
    return re.sub(r'\b([A-ZÄÖÜ]) (?=[A-ZÄÖÜ]{2,}\b)', r'\1', line)


def is_title(line):
    """A line that can be a heading: short, words, not a formula, list item or lead-in."""
    letters = len(re.findall(r'[^\W\d_]', line))
    return (3 <= len(line) <= 90 and re.search(r'[^\W\d_]{3}', line) and letters >= 0.65 * len(line.replace(' ', ''))
            and not line.endswith((':', '=', ',')) and '=' not in line and not BULLET.match(line)
            and not re.search(r'https?://|www\.', line))


def page_heading(text, boilerplate=frozenset()):
    """First title-like line among the first lines of the page that is not a recurring
    head line: the slide title of a slide deck, the running head or the first heading."""
    lines = [l for l in text.splitlines() if l.strip() and line_key(l) not in boilerplate]
    for line in lines[:4]:
        line = clean_heading(line)
        if is_title(line):
            return line[:120]
    return None


NUMBERED_HEADING = re.compile(r'^(\d+(?:\.\d+){0,3})\.?\s+([^\W\d_].{2,100})$')


def heading_sections(headings, printed):
    """Sections derived from numbered page headings (e.g. running heads "4.2 Stability"),
    for documents without bookmarks: one section per number, starting on its first page,
    with the title that occurs most often for that number."""
    first, titles = {}, {}
    for i, heading in enumerate(headings):
        m = NUMBERED_HEADING.match(heading or '')
        if not m:
            continue
        number = m.group(1)
        first.setdefault(number, i)
        titles.setdefault(number, {}).setdefault(heading, 0)
        titles[number][heading] += 1
    sections = []
    for number, i in sorted(first.items(), key=lambda kv: kv[1]):
        title = max(titles[number].items(), key=lambda kv: (kv[1], -len(kv[0])))[0]
        sections.append({'level': number.count('.'), 'title': title, 'pdf_page': i + 1,
                         'printed_page': printed[i], 'derived': True})
    return sections if len(sections) >= 3 else []


def is_navigation_title(title):
    return bool(NAVIGATION_SECTION.match(SECTION_NUMBER.sub('', title or '')))


def is_listing_page(text):
    """Table of contents or index page: many lines ending in page numbers after dot leaders or a gap."""
    lines = [l for l in text.splitlines() if l.strip()]
    hits = sum(bool(LEADER_LINE.search(l)) for l in lines)
    return hits >= 6 and hits >= 0.4 * len(lines)


def classify(labels, defined, texts, index_heading, per_page):
    """Role of every page and the printed page numbers. Front matter (before the first
    arabic page number, if the document numbers its front matter in roman numerals),
    pages of front or back matter sections, listing pages (contents, index) and pages
    from the subject index on are navigation."""
    first_roman = None
    if defined:
        first_roman = next((i for i, lab in enumerate(labels) if is_roman(lab) and
                            (lab == 'i' or (i + 1 < len(labels) and is_roman(labels[i + 1])))), None)
    if first_roman is None:
        unnumbered, content = 0, 0
    else:
        unnumbered = first_roman
        content = next((i for i in range(first_roman, len(labels)) if labels[i].isdigit()), first_roman)
    heading = compact(index_heading) if index_heading else None
    index = next((i for i in range(content, len(texts))
                  if heading and re.sub(r'\d', '', compact(first_line(texts[i]))) == heading), len(texts))
    if defined:
        printed = [None if i < unnumbered else lab for i, lab in enumerate(labels)]
    else:
        printed = printed_from_page_lines(texts) or [None] * len(texts)
    roles = []
    for i in range(len(labels)):
        nav = (i < content or i >= index or is_navigation_title(per_page[i][0]) or is_listing_page(texts[i]))
        roles.append('navigation' if nav else 'content')
    return printed, roles, unnumbered, content


def toc_pages(texts, front, toc_heading):
    """Pages of the table of contents (front matter before page `front`): the page
    headed `toc_heading` and the following pages with it as running head."""
    if not toc_heading:
        return []
    start = next((i for i in range(front) if first_line(texts[i]) == toc_heading), None)
    if start is None:
        return []
    running = re.escape(compact(toc_heading).upper())
    pages = [start]
    while (pages[-1] + 1 < front and
           re.fullmatch(r'[IVXLCDM\d]*' + running + r'[IVXLCDM\d]*', compact(first_line(texts[pages[-1] + 1])))):
        pages.append(pages[-1] + 1)
    return pages


def words(labels):
    return labels[0] if len(labels) == 1 else ', '.join(labels[:-1]) + ' and ' + labels[-1]


# --- one document ----------------------------------------------------------------------------

def read_document(cfg, doc, pdf, date, warnings, course_keys=None):
    from pypdf import PdfReader
    try:
        reader = PdfReader(str(pdf))
    except Exception as e:
        sys.exit(f'{pdf}: not a readable PDF ({e})')
    texts = page_texts(pdf)
    if not texts:
        sys.exit(f'{pdf}: pdftotext found no pages')
    empty = [i + 1 for i, t in enumerate(texts) if len(re.sub(r'\s', '', t)) < MIN_PAGE_CHARS]
    if len(empty) / len(texts) > MAX_EMPTY_SHARE:
        sys.exit(f'{pdf}: {len(empty)} of {len(texts)} pages have no text. The PDF is probably scanned or consists '
                 f'of images: run OCR first (e.g. ocrmypdf --language deu+eng in.pdf out.pdf) and build again.')
    if empty:
        warnings.append(f'{doc["id"]}: {len(empty)} pages without text (figures or blank): '
                        f'{", ".join(map(str, empty[:12]))}{" ..." if len(empty) > 12 else ""}')
    labels, defined = page_labels(reader, len(texts), warnings)
    boilerplate = boilerplate_lines(texts, course_keys)
    headings = [page_heading(t, boilerplate) for t in texts]
    sections = outline_sections(reader, labels) or heading_sections(headings, labels)
    per_page = page_sections(sections, len(texts))
    printed, roles, unnumbered, content = classify(labels, defined, texts, cfg['index_heading'], per_page)
    for s in sections:
        s['printed_page'] = printed[s['pdf_page'] - 1] if s['pdf_page'] <= len(printed) else None
    if not defined:
        found = sum(p is not None for p in printed)
        warnings.append(f'{doc["id"]}: the PDF has no page labels; ' +
                        (f'printed page numbers read from head or foot lines on {found} of {len(texts)} pages'
                         if found else 'no printed page numbers found, the tutor cites PDF pages'))
    duplicates = sorted({p for p in printed if p is not None and printed.count(p) > 1})
    if duplicates:
        warnings.append(f'{doc["id"]}: printed page numbers occur more than once ({", ".join(duplicates[:8])}'
                        f'{" ..." if len(duplicates) > 8 else ""}): cite these with the PDF page as well')
    return {'texts': texts, 'labels': labels, 'printed': printed, 'roles': roles, 'unnumbered': unnumbered,
            'headings': headings, 'content': content, 'sections': sections, 'per_page': per_page, 'date': date,
            'sha256': sha256(pdf), 'pdf': pdf, 'labels_defined': defined}


def document_line(doc, data, lang):
    """A document in the list of approved sources: German for SKILL.md, English for source-index.md."""
    n = len(data['texts'])
    if lang == 'de':
        return (f'- `assets/{doc["pdf_name"]}`: {doc["title"]}, Stand {data["date"]}, '
                f'{n} PDF-{"Seite" if n == 1 else "Seiten"} (Kennung `{doc["id"]}`)')
    return (f'- `assets/{doc["pdf_name"]}`: {doc["title"]}, version {data["date"]}, '
            f'{n} PDF {"page" if n == 1 else "pages"} (id `{doc["id"]}`)')


def write_document(skill, doc, data):
    folder = f'references/{doc["id"]}'
    (skill / folder).mkdir(parents=True)
    pages = []
    for i, text in enumerate(data['texts']):
        n = i + 1
        path = f'{folder}/pdf-{n:03d}.md'
        section, starting, section_path = data['per_page'][i]
        if starting and starting[0] != section:
            label = f'{section_path} (starting on this page: {"; ".join(starting)})'
        elif starting:
            label = f'{section_path} (starts on this page)'
        else:
            label = section_path or 'unknown'
        heading = data['headings'][i]
        (skill / path).write_text(PAGE.format(n=n, pdf=doc['pdf_name'], title=doc['title'], version=data['date'],
                                              printed=data['printed'][i] or 'unnumbered (cite the PDF page)',
                                              section=label, heading=heading or 'none', text=text), encoding='utf-8')
        pages.append({'doc': doc['id'], 'pdf_page': n, 'printed_page': data['printed'][i], 'role': data['roles'][i],
                      'section': section, 'section_path': section_path, 'sections_starting': starting,
                      'heading': heading, 'path': path})
    return pages


def bundled_path(item):
    """Path of a page extract in the file of its document (search_notes.py splits it at PAGE_ANCHOR)."""
    return f'references/{item["doc"]}.md#{PAGE_ID.format(n=item["pdf_page"])}'


def bundle(skill, doc, data, pages):
    """The page extracts of a document, written by write_document into skill, as the text of one file."""
    count = len(data['texts'])
    text = BUNDLE_HEAD.format(title=doc['title'], pdf=doc['pdf_name'],
                              count=f'{count} PDF {"page" if count == 1 else "pages"}')
    for p in pages:
        anchor = PAGE_ANCHOR.format(id=PAGE_ID.format(n=p['pdf_page']))
        text += f'\n{anchor}\n{(skill / p["path"]).read_text(encoding="utf-8")}\n'
    return text


def source_index(cfg, docs, data, pages):
    """Text of references/source-index.md: the approved documents, their sections, contents and page maps."""
    return (INDEX_HEAD.format(course=cfg['course'], author=cfg['author'],
                              documents='\n'.join(document_line(d, data[d['id']], 'en') for d in docs)) +
            ''.join(index_part(cfg, doc, data[doc['id']], [p for p in pages if p['doc'] == doc['id']])
                    for doc in docs))


def write_references(refs, corpus, index):
    (refs / 'corpus.json').write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (refs / 'source-index.md').write_text(index, encoding='utf-8')


def index_part(cfg, doc, data, pages):
    texts, labels, unnumbered = data['texts'], data['labels'], data['unnumbered']
    outline = ''.join(f'{"  " * s["level"]}- {s["title"]}: PDF page {s["pdf_page"]}, printed '
                      f'{s["printed_page"] or "unnumbered"}\n' for s in data['sections'])
    derived = any(s.get('derived') for s in data['sections'])
    blocks = ['```text\n' + texts[i].strip('\n') + '\n```\n' for i in toc_pages(texts, data['content'], cfg['toc_heading'])]
    note = 'The PDF page position is one-based. Use the printed page number from the page itself for student citations.'
    if not data['labels_defined']:
        note += (' The PDF has no page labels: printed numbers were read from head or foot lines where they follow '
                 'the PDF pages consistently; "unnumbered" pages are cited by their PDF page.')
    if unnumbered:
        count = NUMBERS[unnumbered] if unnumbered < len(NUMBERS) else str(unnumbered)
        note += f' The first {count} pages are unnumbered despite the PDF viewer labels {words(labels[:unnumbered])}.'
    rows = [f'| {p["pdf_page"]} | {p["printed_page"] or "unnumbered"} | {(p["heading"] or "").replace("|", "/")[:70]} '
            f'| [Read page]({p["path"][len("references/"):]}) |' for p in pages]
    part = f'## {doc["title"]} (`{doc["id"]}`, assets/{doc["pdf_name"]})\n\n'
    part += (('### Sections (derived from numbered page headings, the PDF has no bookmarks)\n\n' if derived
              else '### Sections (PDF bookmarks)\n\n') +
             (outline or '(the PDF has no bookmarks: use the page headings below)\n'))
    if blocks:
        part += '\n### Contents (literal extraction)\n\n' + '\n'.join(blocks)
    part += ('\n### Page map\n\n' + note + '\n\n| PDF page | Printed page | Page heading | Extract |\n|---|---|---|---|\n' +
             '\n'.join(rows) + '\n\n')
    return part


# --- versions, template, ZIP -----------------------------------------------------------------

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bump(version):
    major, minor, patch = (int(x) for x in version.split('.'))
    return f'{major}.{minor}.{patch + 1}'


def render(text, values):
    def sub(match):
        key = match.group(1)
        if key not in values:
            sys.exit(f'unknown placeholder {{{{{key}}}}} in the template')
        return str(values[key])
    return re.sub(r'\{\{(\w+)\}\}', sub, text)


# Parts of a template text for only some kinds of tutor: a line "<!-- only: <variant> -->" opens a block, a line
# "<!-- end -->" closes it. The build keeps the blocks of its variant without the marker lines and removes the
# others with their lines. Variants: "skill" (ChatGPT, Claude, Gemini) and "chatai" (Chat AI, no search script).
VARIANTS = ('skill', 'chatai')
VARIANT_START = re.compile(r'<!-- only: (\S+) -->')
VARIANT_END = '<!-- end -->'


def select_variant(text, variant):
    """The text for one variant: marker lines removed, blocks of other variants removed with their lines."""
    out, block = [], None
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        stripped = line.strip()
        start = VARIANT_START.fullmatch(stripped)
        if start:
            if block is not None:
                sys.exit(f'template: block "only: {start[1]}" in line {number} opens inside another block')
            if start[1] not in VARIANTS:
                sys.exit(f'template: unknown variant "{start[1]}" in line {number}, variants are {", ".join(VARIANTS)}')
            block = start[1]
        elif stripped == VARIANT_END:
            if block is None:
                sys.exit(f'template: "{VARIANT_END}" in line {number} closes no block')
            block = None
        elif block is None or block == variant:
            out.append(line)
    if block is not None:
        sys.exit(f'template: block "only: {block}" is not closed')
    return ''.join(out)


def skill_template(variant):
    """Text of the tutor's instructions (template SKILL.md) for one variant, placeholders not yet replaced."""
    return select_variant((TEMPLATE / 'skills' / '{{slug}}' / 'SKILL.md').read_text(encoding='utf-8'), variant)


def template_name(rel, language):
    """Name of a template file in the build: a language variant <name>.<language>.<ext> becomes
    <name>.<ext> for courses of that language and is left out (None) for the others."""
    m = VARIANT_RE.match(rel.name)
    if not m:
        return rel
    return rel.with_name(m['stem'] + m['ext']) if m['language'] == language else None


def skill_description(target, values):
    """Description of the skill for the SKILL.md frontmatter of a target, on one line."""
    text = render((DESCRIPTIONS / f'{target}.txt').read_text(encoding='utf-8'), values)
    return ' '.join(text.split())


# A text that YAML would not read back unchanged as a plain value: it starts with an indicator or a
# space, contains ": " or " #", ends in ":" or a space, or contains a control character
YAML_UNSAFE = re.compile(r'^[\s\-?:,\[\]{}#&*!|>\'"%@`]|: |\s#|:$|\s$|[\x00-\x1f\x7f]')
YAML_SCALAR = re.compile(r'[-+.\d:eE_]+|true|false|yes|no|on|off|null|~', re.I)


def frontmatter_value(text):
    """A text as a value in the SKILL.md frontmatter: unchanged if YAML reads it as plain text, else
    double-quoted (a JSON string is a valid YAML string), e.g. for a course "Physics: Mechanics"."""
    if YAML_UNSAFE.search(text) or YAML_SCALAR.fullmatch(text):
        return json.dumps(text, ensure_ascii=False)
    return text


def claude_description(cfg, values):
    """Description of the Claude skill; stops if the name or the description exceeds the limits of claude.ai."""
    if len(cfg['slug']) > CLAUDE_MAX_NAME:
        sys.exit(f'slug "{cfg["slug"]}" has {len(cfg["slug"])} characters: a Claude skill name may have at most '
                 f'{CLAUDE_MAX_NAME} (shorten the slug or leave "claude" out of "targets")')
    description = skill_description('claude', values)
    if len(description) > CLAUDE_MAX_DESCRIPTION:
        sys.exit(f'the description of the Claude skill has {len(description)} characters, at most '
                 f'{CLAUDE_MAX_DESCRIPTION} are allowed (shorten "course" or "author", or the text in '
                 f'template/skill-description/claude.txt): {description}')
    return description


def gemini_description(cfg, values):
    """Description of the Gemini skill; stops if the name or the description breaks the rules of Gemini."""
    name = cfg['slug']
    if len(name) > GEMINI_MAX_NAME or not GEMINI_NAME_RE.fullmatch(name):
        sys.exit(f'slug "{name}" has {len(name)} characters: a Gemini skill name may have at most {GEMINI_MAX_NAME} '
                 f'lower-case letters, digits and hyphens (shorten the slug or leave "gemini" out of "targets")')
    description = skill_description('gemini', values)
    if len(description) > GEMINI_MAX_DESCRIPTION:
        sys.exit(f'the description of the Gemini skill has {len(description)} characters, at most '
                 f'{GEMINI_MAX_DESCRIPTION} are allowed (shorten "course" or "author", or the text in '
                 f'template/skill-description/gemini.txt)')
    return description


def gemini_limits(files, size, at_least=False):
    """Stop if a Gemini skill of this many files and bytes (uncompressed) exceeds what Gemini accepts."""
    if files > GEMINI_MAX_FILES or size > GEMINI_MAX_BYTES:
        sys.exit(f'the Gemini skill would have {"at least " if at_least else ""}{files} files and {size / 1e6:.1f} MB, '
                 f'Gemini accepts at most {GEMINI_MAX_FILES} files and {GEMINI_MAX_BYTES / 1e6:.0f} MB per skill: '
                 f'build the tutor with fewer or smaller documents, or leave "gemini" out of "targets" '
                 f'(no ZIP was written)')


def gemini_file_types(names):
    """Stop if a Gemini skill would contain a file of a type that Gemini does not accept."""
    bad = sorted(n for n in names if not n.lower().endswith(GEMINI_FILE_TYPES) or '__pycache__' in n.split('/'))
    if bad:
        sys.exit(f'the Gemini skill would contain files that Gemini does not accept ({", ".join(bad[:5])}); '
                 f'accepted are {", ".join(GEMINI_FILE_TYPES)}')


def zip_name(slug, version, target):
    """File name of the ZIP of a target in dist/ (of the persona file for Chat AI); version may end in -dry-run."""
    return f'{slug}-{version}{TARGET_SUFFIX[target]}{TARGET_EXTENSION[target]}'


def reserved_name_warnings(slug):
    """Warnings for words of the slug that the Agent Skills rules reserve in a skill name."""
    return [f'slug contains "{word}": claude.ai may reject a skill of that name'
            for word in CLAUDE_RESERVED_WORDS if word in slug]


def write_guide(cfg, values, target, zip_file):
    """Render the students' installation guide of a target to dist/INSTALL-<slug><suffix>.md; the
    placeholder {{zip_name}} (only here) is the file name zip_file of the ZIP of that target (of the persona file
    for Chat AI)."""
    src = TEMPLATE / f'{GUIDES[target]}.{values["language"]}.md'
    DIST.mkdir(exist_ok=True)
    install = DIST / f'INSTALL-{cfg["slug"]}{TARGET_SUFFIX[target]}.md'
    install.write_text(render(src.read_text(encoding='utf-8'), {**values, 'zip_name': zip_file}), encoding='utf-8')
    return install


def render_template(cfg, values, config_dir=HERE):
    """Copy template/ to build/<slug>/<slug>/ (the ChatGPT plugin; its skill folder is also the source of
    the Claude skill) with all placeholders replaced, taking the language variants of values['language'].
    Leaves out the installation guides (write_guide writes them to dist/ next to the ZIPs), the texts of the
    Chat AI persona and the skill descriptions (SKILL.md gets the ChatGPT description here, render_claude the
    Claude one); keeps the parts of the "skill" variant (select_variant)."""
    root = BUILD / cfg['slug']
    shutil.rmtree(root, ignore_errors=True)
    plugin = root / cfg['slug']
    values = {**LAYOUT_TEXT['pages'], **values,
              'skill_description': frontmatter_value(skill_description('chatgpt', values))}
    guides = {f'{name}.md' for name in GUIDES.values()} | {f'{PERSONA}.json'}
    for src in sorted(TEMPLATE.rglob('*')):
        if not src.is_file() or src.name == '.DS_Store' or '__pycache__' in src.parts:
            continue
        if DESCRIPTIONS in src.parents:
            continue
        rel = template_name(src.relative_to(TEMPLATE), values['language'])
        if rel is None or rel.as_posix() in guides:
            continue
        dst = plugin / render(rel.as_posix(), values)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEXT_SUFFIXES:
            dst.write_text(render(select_variant(src.read_text(encoding='utf-8'), 'skill'), values), encoding='utf-8')
        else:
            shutil.copyfile(src, dst)
    if cfg.get('icon'):
        icon = config_dir / cfg['icon']
        if not icon.is_file():
            sys.exit(f'icon {icon} not found (the path is relative to the course configuration)')
        shutil.copyfile(icon, plugin / 'assets' / 'icon.svg')
    return plugin


def render_claude(cfg, values, skill, description):
    """The skill for claude.ai in build/<slug>/claude.ai/<slug>/ (no slug contains a dot, so it cannot clash
    with the ChatGPT plugin in build/<slug>/<slug>/): the finished skill folder of the ChatGPT plugin
    without the ChatGPT interface (agents/), with SKILL.md rendered with the short description.
    Call it after the page extracts are written."""
    folder = BUILD / cfg['slug'] / 'claude.ai' / cfg['slug']
    shutil.rmtree(folder.parent, ignore_errors=True)
    folder.parent.mkdir(parents=True)

    def leave_out(directory, names):
        top = Path(directory) == skill
        return [n for n in names if n in ('__pycache__', '.DS_Store') or (top and n == 'agents')]
    shutil.copytree(skill, folder, ignore=leave_out)
    (folder / 'SKILL.md').write_text(render(skill_template('skill'),
                                            {**LAYOUT_TEXT['pages'], **values,
                                             'skill_description': frontmatter_value(description)}),
                                     encoding='utf-8')
    return folder


def render_gemini(cfg, values, skill, description, docs, data, corpus):
    """The skill for Gemini in build/<slug>/gemini.skill/ (the dot keeps it apart from the ChatGPT plugin, as
    for Claude): the finished skill folder of the ChatGPT plugin without agents/, with the page extracts of
    every document in one file references/<id>.md (Gemini takes at most GEMINI_MAX_FILES files), the
    corpus and the source index pointing there, and SKILL.md with the Gemini description and that layout.
    Call it after the page extracts are written. Returns the folder and its corpus."""
    folder = BUILD / cfg['slug'] / 'gemini.skill'
    shutil.rmtree(folder, ignore_errors=True)
    folder.parent.mkdir(parents=True, exist_ok=True)

    def leave_out(directory, names):
        if Path(directory) == skill / 'references':
            return names  # page extracts, corpus and index are written below
        top = Path(directory) == skill
        return [n for n in names if n in ('__pycache__', '.DS_Store') or (top and n == 'agents')]
    shutil.copytree(skill, folder, ignore=leave_out)
    pages = [{**item, 'path': bundled_path(item)} for item in corpus['pages']]
    refs = folder / 'references'
    for doc in docs:
        (refs / f'{doc["id"]}.md').write_text(
            bundle(skill, doc, data[doc['id']], [p for p in corpus['pages'] if p['doc'] == doc['id']]),
            encoding='utf-8')
    gemini_corpus = {**corpus, 'pages': pages}
    write_references(refs, gemini_corpus, source_index(cfg, docs, data, pages))
    (folder / 'SKILL.md').write_text(render(skill_template('skill'),
                                            {**LAYOUT_TEXT['bundled'], **values,
                                             'skill_description': frontmatter_value(description)}),
                                     encoding='utf-8')
    return folder, gemini_corpus


def chatai_values(cfg):
    """Placeholders of the Chat AI settings, available to every template: empty without the key "chatai"."""
    chatai = cfg.get('chatai')
    if not chatai:
        return {'chatai_arcana': '', 'chatai_model_name': ''}
    return {'chatai_arcana': chatai.get('arcana', ''),
            'chatai_model_name': chatai.get('model_name', CHATAI_DEFAULTS['model_name'])}


def chatai_document_line(doc, data):
    """A document in the list of approved sources of the Chat AI instructions: the file as it lies in the collection."""
    n = len(data['texts'])
    return f'- `{doc["pdf_name"]}`: {doc["title"]}, Stand {data["date"]}, {n} PDF-{"Seite" if n == 1 else "Seiten"}'


def chatai_instructions(values, docs, data):
    """The tutor's instructions for Chat AI (the system prompt): SKILL.md in the variant "chatai", without
    frontmatter, with the documents as files of the collection. Stops if a word of the skill or a marker is left."""
    listing = '\n'.join(chatai_document_line(d, data[d['id']]) for d in docs)
    text = render(skill_template('chatai'), {**values, 'documents': listing})
    found = [word for word in CHATAI_FORBIDDEN if word in text]
    if found:
        sys.exit(f'the instructions for Chat AI still name {", ".join(found)}, which exist only in the skill: mark '
                 f'that part of template/skills/{{{{slug}}}}/SKILL.md with "<!-- only: skill -->"')
    if '<!-- only:' in text or VARIANT_END in text:
        sys.exit('the instructions for Chat AI still contain a marker line of template/skills/{{slug}}/SKILL.md')
    return text, listing


def persona_texts(values):
    """Subtitle and greeting of the Chat AI persona in the language of the course, placeholders replaced."""
    src = TEMPLATE / f'{PERSONA}.{values["language"]}.json'
    texts = json.loads(src.read_text(encoding='utf-8'))
    if not isinstance(texts, dict) or set(texts) != {'subtitle', 'info'} or not all(
            isinstance(v, str) for v in texts.values()):
        sys.exit(f'{src.relative_to(HERE)} must hold exactly the texts "subtitle" and "info"')
    return {key: render(value, values) for key, value in texts.items()}


def chatai_persona(cfg, values, instructions):
    """The persona of Chat AI (the format of GWDG's persona files): model, tools, the collection and the
    instructions as system prompt, followed by the greeting the students see."""
    chatai = {**CHATAI_DEFAULTS, **cfg['chatai']}
    texts = persona_texts(values)
    return {'title': cfg['display_name'], 'subtitle': texts['subtitle'], 'model-name': chatai['model_name'],
            'model': chatai['model'], 'temperature': 0.2, 'top_p': 0.5, 'enable_tools': True,
            'tools': {tool: tool in CHATAI_TOOLS_ON for tool in CHATAI_TOOLS},
            'arcana': {'id': chatai['arcana']},
            'messages': [{'role': 'system', 'content': instructions}, {'role': 'info', 'content': texts['info']}]}


def write_persona(cfg, values, docs, data, path):
    """Write the Chat AI persona to path (the instructions also to build/<slug>/chatai/system-prompt.md for
    reading) and check it; returns the length of the system prompt in characters."""
    instructions, listing = chatai_instructions(values, docs, data)
    folder = BUILD / cfg['slug'] / 'chatai'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    (folder / 'system-prompt.md').write_text(instructions, encoding='utf-8')
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(chatai_persona(cfg, values, instructions), ensure_ascii=False, indent=2) + '\n',
                    encoding='utf-8')
    return check_persona(path, cfg['chatai']['arcana'], listing)


def check_persona(path, arcana, listing):
    """Check a written persona: it loads, has the keys of a persona, the collection, a system prompt with the
    document list and a greeting. Returns the length of the system prompt in characters."""
    try:
        persona = json.loads(path.read_text(encoding='utf-8'))
    except ValueError as e:
        sys.exit(f'check failed: {path.name} is not valid JSON ({e})')
    keys = ('title', 'subtitle', 'model-name', 'model', 'temperature', 'top_p', 'enable_tools', 'tools', 'arcana',
            'messages')
    missing = [key for key in keys if key not in persona]
    if missing:
        sys.exit(f'check failed: {path.name} lacks {", ".join(missing)}')
    if persona['arcana'] != {'id': arcana} or not persona['tools'].get('arcana_tools'):
        sys.exit(f'check failed: {path.name} does not search the collection {arcana}')
    roles = [m.get('role') for m in persona['messages']]
    if roles != ['system', 'info'] or not all(m.get('content', '').strip() for m in persona['messages']):
        sys.exit(f'check failed: {path.name} needs a system prompt and a greeting')
    prompt = persona['messages'][0]['content']
    if listing not in prompt:
        sys.exit(f'check failed: the system prompt in {path.name} lacks the list of documents')
    return len(prompt)


def skill_in_zip(cfg, target):
    """Path of the skill folder inside the ZIP of a target; empty for Gemini, whose skill is the root of its ZIP."""
    return {'chatgpt': f'{cfg["slug"]}/skills/{cfg["slug"]}', 'claude': cfg['slug'], 'gemini': ''}[target]


def in_zip(prefix, path):
    """Name in a ZIP of the file path of the skill folder <prefix> (empty: the root)."""
    return f'{prefix}/{path}' if prefix else path


def pdf_in_zip(prefix, doc):
    return in_zip(prefix, f'assets/{doc["pdf_name"]}')


def zip_files(folder, prefix, docs, data):
    """Files of the ZIP (name -> path): folder as its root folder (its content as the root if prefix is empty)
    and the PDFs in <prefix>/assets/ (prefix: path of the skill folder inside the ZIP)."""
    top = folder.name if prefix else ''
    files = {in_zip(top, p.relative_to(folder).as_posix()): p for p in folder.rglob('*')
             if p.is_file() and '__pycache__' not in p.parts}
    for doc in docs:
        files[pdf_in_zip(prefix, doc)] = data[doc['id']]['pdf']
    return files


def build_zip(zip_path, folder, prefix, docs, data):
    """Write the ZIP zip_path with the files of zip_files."""
    files = zip_files(folder, prefix, docs, data)
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo.from_file(files[name], name)
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, files[name].read_bytes())
    return zip_path, len(files)


def check_gemini(files):
    """Stop if the files (name -> path) of a Gemini skill break Gemini's rules, before any ZIP is written."""
    gemini_file_types(files)
    gemini_limits(len(files), sum(path.stat().st_size for path in files.values()))


# --- checks ----------------------------------------------------------------------------------

def load_search(skill):
    spec = importlib.util.spec_from_file_location('search_notes', skill / 'scripts' / 'search_notes.py')
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


def check_zip(zip_path, prefix, corpus, bodies=None):
    """Check a built ZIP: one root folder (none if prefix is empty: then the rules of Gemini), SKILL.md, every
    page extract and every PDF with its hash in the skill folder <prefix>. With bodies (the page texts the
    search reads in the build), also that the packed search script reads the same texts from the packed skill."""
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        if prefix:
            root = prefix.split('/')[0] + '/'
            if any(not name.startswith(root) for name in names):
                sys.exit(f'check failed: {zip_path.name} has files outside its root folder {root}')
        else:
            gemini_file_types(names)
            gemini_limits(len(names), sum(info.file_size for info in z.infolist()))
        if in_zip(prefix, 'SKILL.md') not in names:
            sys.exit(f'check failed: {in_zip(prefix, "SKILL.md")} missing in {zip_path.name}')
        missing = [p['path'] for p in corpus['pages'] if in_zip(prefix, p['path'].split('#')[0]) not in names]
        for doc in corpus['documents']:
            name = pdf_in_zip(prefix, doc)
            if name not in names:
                sys.exit(f'check failed: {name} missing in {zip_path.name}')
            if hashlib.sha256(z.read(name)).hexdigest() != doc['sha256']:
                sys.exit(f'check failed: {doc["pdf_name"]} in {zip_path.name} does not match its hash')
        if missing:
            sys.exit(f'check failed: {len(missing)} page extracts missing in {zip_path.name}')
        if bodies is not None:
            with tempfile.TemporaryDirectory() as tmp:
                z.extractall(tmp)
                skill = Path(tmp) / prefix
                _, pages = load_search(skill).load(skill)
                if [p['body'] for p in pages] != bodies:
                    sys.exit(f'check failed: the search in {zip_path.name} does not read the page extracts '
                             f'of the build')


GERMAN_HINTS = {'der', 'die', 'und', 'ist', 'nicht', 'mit', 'eine', 'wird'}
ENGLISH_HINTS = {'the', 'and', 'is', 'of', 'with', 'are', 'this', 'which'}


def language(texts):
    """'de' or 'en': the language of the first 60 page texts, from frequent function words."""
    sample = Counter(w for text in texts[:60] for w in re.findall(r'\w+', text.lower()))
    return 'de' if sum(sample[w] for w in GERMAN_HINTS) > sum(sample[w] for w in ENGLISH_HINTS) else 'en'


def plural(word, lang):
    """A plural form of the word, as a student might type it."""
    w = word.lower()
    if lang == 'de':
        return word + ('en' if w.endswith(('ung', 'heit', 'keit', 'schaft')) else 'n' if w.endswith('e')
                       else '' if w.endswith(('er', 'el', 'en')) else 'e')
    return word[:-1] + 'ies' if w.endswith('y') and w[-2:-1] not in 'aeiou' else word + (
        'es' if w.endswith(('s', 'x', 'ch', 'sh')) else 's')


def variants(title, lang, k):
    """A realistic rewording of a title: as a question, in the plural, or with a word left out."""
    parts = title.split()
    mode = k % 3
    if mode == 1 and parts[-1].isalpha():
        return ' '.join(parts[:-1] + [plural(parts[-1], lang)])
    if mode == 2 and len(parts) >= 3:
        return ' '.join(parts[:-1])
    return (f'Was ist {title}?' if lang == 'de' else f'What is {title}?')


def index_entries(search, corpus, pages):
    """Entries of the documents' own subject index (term, dot leaders, printed pages):
    an independent check, since the author chose the pages."""
    cases = {}
    for doc in corpus['documents']:
        by_printed = {str(p['item']['printed_page']): p['item']['pdf_page'] for p in pages
                      if p['item']['doc'] == doc['id'] and p['item']['printed_page']}
        listing = [p for p in pages if p['item']['doc'] == doc['id'] and p['item']['role'] == 'navigation'
                   and p['item']['pdf_page'] > doc['page_count'] / 2]
        for page in listing:
            for line in page['body'].splitlines():
                for chunk in re.split(r'\s{3,}(?=\D)', line.strip()):
                    m = re.match(r'^([^\W\d_][^.\d]{2,60}?)\s*(?:\.\s?){2,}\s*(\d[\d ,f.–-]*)$', chunk)
                    if not m or not search.query_terms(m.group(1)):
                        continue
                    want = set()
                    for number, more in re.findall(r'(\d+)\s*(ff?\.)?', m.group(2)):
                        n = by_printed.get(number)
                        if n:
                            want |= {(doc['id'], n + d) for d in range(3 if more == 'ff.' else 2 if more else 1)}
                    if want:
                        cases[('index', f'{doc["id"]}:{m.group(1).lower()}')] = (m.group(1).strip(), want)
    return cases


def test_queries(search, corpus, pages):
    """Queries generated from the materials, each with the pages that answer it:
    titles of objects (definitions, examples, exercises ...) and sections, the same
    titles reworded as a student would ask, numbers ("Definition 2.12", "Section 4.2"),
    page headings of documents without sections, the subject index where there is one,
    and three rare words of a page (a check of the text extraction)."""
    lang = language([page['body'] for page in pages])
    cases, titles = {}, []
    for page in pages:
        item = page['item']
        if item['role'] != 'content':
            continue
        for label, _, number, _ in page['objs']:
            where = {(item['doc'], item['pdf_page'])}
            m = re.search(r'\(([^)]+)\)', label)
            if m and search.query_terms(m.group(1)):
                titles.append((m.group(1), where))
            if number:
                word = label.split()[0]
                cases.setdefault(('number', f'{word} {number}'.lower()), (f'{word} {number}', set()))[1].update(where)
    for doc in corpus['documents']:
        for sec in doc['sections']:
            number, title = search.split_title(sec['title'])
            if is_navigation_title(sec['title']) or not search.query_terms(title):
                continue
            where = {(doc['id'], sec['pdf_page']), (doc['id'], sec['pdf_page'] + 1)}
            titles.append((title, where))
            if number and '.' in number:
                word = 'Abschnitt' if lang == 'de' else 'Section'
                cases.setdefault(('number', f'{word} {number}'.lower()), (f'{word} {number}', set()))[1].update(where)
        if not doc['sections']:
            headings = {}
            for page in pages:
                item = page['item']
                if item['doc'] == doc['id'] and item['role'] == 'content' and item['heading']:
                    headings.setdefault(item['heading'].lower(), []).append(item)
            for key, items in headings.items():
                if len(items) <= 3 and len(search.query_terms(items[0]['heading'])) >= 2:
                    titles.append((items[0]['heading'], {(i['doc'], i['pdf_page']) for i in items}))
    for k, (title, where) in enumerate(titles):
        cases.setdefault(('title', title.lower()), (title, set()))[1].update(where)
        reworded = variants(title, lang, k)
        cases.setdefault(('reworded', reworded.lower()), (reworded, set()))[1].update(where)
    cases.update(index_entries(search, corpus, pages))
    df = Counter()
    for page in pages:
        df.update(set(page['tokens']))
    recurring = Counter()
    for page in pages:
        recurring.update(page_keys(page['body']))
    for page in pages[::max(1, len(pages) // 150)]:
        item = page['item']
        if item['role'] != 'content':
            continue
        lines = [l for l in page['body'].splitlines() if len(l.split()) >= 6 and recurring[line_key(l)] <= 2]
        if not lines:
            continue
        line = unicodedata.normalize('NFKC', max(lines, key=len))
        rare = [w for w in re.findall(r'[^\W\d_]{4,}', line) if w.lower() not in search.STOPWORDS]
        ranked = sorted(dict.fromkeys(rare), key=lambda w: df.get(search.stem(w.lower()), 0))[:3]
        if len(ranked) < 3:
            continue
        stems = {search.stem(w.lower()) for w in ranked}
        want = {(p['item']['doc'], p['item']['pdf_page']) for p in pages if stems <= set(p['tokens'])}
        cases[('passage', f'{item["doc"]}:{item["pdf_page"]}')] = (' '.join(ranked), want)
    return cases


# Query kinds, their names in the report and the share that must be among the first three hits
KINDS = {'title': ('titles of objects and sections', 0.7), 'reworded': ('reworded titles', 0.6),
         'number': ('numbers ("Definition 2.12")', 0.7), 'index': ("entries of the documents' index", 0.5),
         'passage': ('rare words of a page (text extraction)', 0.9)}
MIN_QUERIES = 10


def measure(search, corpus, pages, limit=300):
    cases = test_queries(search, corpus, pages)
    by_kind = {}
    for key in sorted(cases):
        by_kind.setdefault(key[0], []).append(key)
    stats, failures = {}, {}
    for kind, keys in by_kind.items():
        if len(keys) > limit:
            step = len(keys) / limit
            keys = [keys[int(i * step)] for i in range(limit)]
        n = top1 = top3 = 0
        for key in keys:
            query, want = cases[key]
            found = [(h['doc'], h['pdf_page']) for h in search.search(corpus, pages, query, 3)]
            rank = next((i + 1 for i, f in enumerate(found) if f in want), None)
            n += 1
            top1 += rank == 1
            top3 += rank is not None
            if rank is None:
                failures.setdefault(kind, []).append(query)
        stats[kind] = (n, top1, top3)
    return stats, failures


# --- configuration ---------------------------------------------------------------------------

def load_config(path):
    cfg = json.loads(path.read_text(encoding='utf-8'))
    missing = [key for key in REQUIRED if not cfg.get(key)]
    if missing:
        sys.exit(f'{path}: missing {", ".join(missing)}')
    if not ID_RE.fullmatch(cfg['slug']):
        sys.exit(f'{path}: slug must be lowercase words joined by hyphens')
    for key in QUOTED_FIELDS:
        if not isinstance(cfg[key], str) or re.search(r'["\\\x00-\x1f\x7f]', cfg[key]):
            sys.exit(f'{path}: {key} must be text on one line without " and \\ (it is written into the JSON '
                     f'and YAML files of the tutor); use typographic quotes such as \u201c\u201d instead')
    cfg = {**DEFAULTS, **cfg}
    if ('documents' in cfg) == bool(cfg.get('pdf_name')):
        sys.exit(f'{path}: give either "documents" or "pdf_name"')
    if 'documents' not in cfg:
        cfg['documents'] = [{'id': 'notes', 'title': 'Lecture notes', 'pdf_name': cfg['pdf_name']}]
    if (not isinstance(cfg['documents'], list) or not cfg['documents']
            or not all(isinstance(doc, dict) for doc in cfg['documents'])):
        sys.exit(f'{path}: "documents" must be a non-empty list of documents')
    for key in ('toc_heading', 'index_heading', 'check_query', 'icon'):
        if cfg[key] is not None and not isinstance(cfg[key], str):
            sys.exit(f'{path}: {key} must be text')
    if cfg['icon'] is not None and not cfg['icon'].lower().endswith('.svg'):
        sys.exit(f'{path}: icon must be the path of an SVG file')
    if cfg['language'] is not None and cfg['language'] not in LANGUAGES:
        sys.exit(f'{path}: language must be one of {", ".join(LANGUAGES)} (or left out: language of the materials)')
    if not re.fullmatch(r'\d+\.\d+\.\d+', str(cfg['plugin_version'])):
        sys.exit(f'{path}: plugin_version must be X.Y.Z')
    targets = cfg['targets']
    if not isinstance(targets, list) or not targets:
        sys.exit(f'{path}: targets must be a non-empty list out of {", ".join(TARGETS)} '
                 f'(or left out: {" and ".join(DEFAULT_TARGETS)})')
    for target in targets:
        if target not in TARGETS:
            sys.exit(f'{path}: unknown target "{target}", targets are {", ".join(TARGETS)}')
        if targets.count(target) > 1:
            sys.exit(f'{path}: target "{target}" is given twice')
    cfg['targets'] = list(targets)
    chatai = cfg['chatai']
    if chatai is not None:
        if not isinstance(chatai, dict):
            sys.exit(f'{path}: "chatai" must be an object with {", ".join(CHATAI_KEYS)}')
        unknown = [key for key in chatai if key not in CHATAI_KEYS]
        if unknown:
            sys.exit(f'{path}: unknown key "{unknown[0]}" in "chatai", keys are {", ".join(CHATAI_KEYS)}')
        for key, value in chatai.items():
            if not isinstance(value, str) or not value.strip() or re.search(r'[\x00-\x1f\x7f]', value):
                sys.exit(f'{path}: chatai.{key} must be text on one line')
        if 'arcana' in chatai and not ARCANA_RE.fullmatch(chatai['arcana']):
            sys.exit(f'{path}: chatai.arcana must be the collection of Chat AI as <owner>/<name>, without spaces '
                     f'(e.g. jdoe/vorlesungx)')
    if 'chatai' in targets and not (chatai or {}).get('arcana'):
        sys.exit(f'{path}: target "chatai" needs the collection of the materials in Chat AI: "chatai": '
                 f'{{"arcana": "<owner>/<name>"}} (see README.md)')
    seen, names = set(), set()
    for doc in cfg['documents']:
        if 'path' in doc and not isinstance(doc['path'], str):
            sys.exit(f'{path}: "path" of a document must be a file path relative to the configuration')
        for key in ('id', 'title', 'pdf_name'):
            if not doc.get(key):
                sys.exit(f'{path}: every document needs "{key}"')
        if not ID_RE.fullmatch(doc['id']) or doc['id'] in seen:
            sys.exit(f'{path}: document id "{doc["id"]}" must be unique, lowercase words joined by hyphens')
        if not doc['pdf_name'].lower().endswith('.pdf') or '/' in doc['pdf_name']:
            sys.exit(f'{path}: pdf_name "{doc["pdf_name"]}" must be a file name ending in .pdf')
        if doc['pdf_name'].lower() in names:
            sys.exit(f'{path}: pdf_name "{doc["pdf_name"]}" is used twice')
        seen.add(doc['id'])
        names.add(doc['pdf_name'].lower())
    return cfg


def previous_sources(cfg):
    """Version record of the last build per document id (also reads the old single-document form)."""
    source = cfg.get('source') or {}
    if 'sha256' in source:
        return {cfg['documents'][0]['id']: source}
    return source


def pdf_arguments(cfg, given, config_path):
    """PDF of every document: from --pdf, else from the document's "path" (relative to the
    course configuration), else for a single document from $TUTOR_PDF."""
    docs = cfg['documents']
    if not given and len(docs) == 1 and not docs[0].get('path') and os.environ.get('TUTOR_PDF'):
        given = [os.environ['TUTOR_PDF']]
    paths = {}
    for doc in docs:
        if doc.get('path'):
            paths[doc['id']] = (config_path.parent / doc['path']).resolve()
    for arg in given:
        if '=' in arg and arg.split('=', 1)[0] in {d['id'] for d in docs}:
            doc_id, file = arg.split('=', 1)
        elif len(docs) == 1 and len(given) == 1:
            doc_id, file = docs[0]['id'], arg
        else:
            sys.exit(f'--pdf {arg}: use <id>=<file>, ids: {", ".join(d["id"] for d in docs)}')
        paths[doc_id] = Path(file).expanduser().resolve()
    missing = [d['id'] for d in docs if d['id'] not in paths]
    if missing:
        sys.exit(f'no PDF for {", ".join(missing)}: give "path" in the course configuration or pass '
                 f'--pdf <id>=<file> (one document: --pdf <file>), see README.md')
    for doc_id, pdf in paths.items():
        if not pdf.is_file():
            sys.exit(f'{doc_id}: {pdf} not found (check the path or build the PDF first)')
    return paths


def generator_version():
    """Commit of this generator, so that the course records which version built its tutor."""
    def git(*args):
        try:
            return subprocess.run(['git', '-C', str(HERE), *args], capture_output=True, text=True,
                                  check=True).stdout.strip()
        except Exception:
            return None
    commit = git('rev-parse', 'HEAD')
    if not commit:
        return None
    url = git('remote', 'get-url', 'origin') or ''
    url = re.sub(r'https://[^@/]*@', 'https://', url)  # never record credentials
    return {'repository': url or None, 'commit': commit,
            'modified': bool(git('status', '--porcelain', '--', 'build_tutor.py', 'template'))}


def creation_date(pdf):
    from pypdf import PdfReader
    try:
        created = PdfReader(str(pdf)).metadata.creation_date
    except Exception:
        created = None
    return (created or datetime.datetime.now()).strftime('%d.%m.%Y')


def date_key(date):
    d, m, y = date.split('.')
    return (int(y), int(m), int(d))


# --- main ------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('course', type=Path,
                        help='course configuration, kept with the course materials, e.g. '
                             '../my-course/tutor/tutor.json')
    parser.add_argument('--pdf', action='append', default=[],
                        help='<id>=<file> (one document: <file>); overrides the "path" of the document in the '
                             'configuration (default for one document without path: $TUTOR_PDF)')
    parser.add_argument('--date', help='version date DD.MM.YYYY for all documents (default: creation date of each PDF)')
    parser.add_argument('--plugin-version',
                        help='version X.Y.Z of the tutor, the same for all targets, recorded as plugin_version in '
                             'the course configuration (default: next patch version if a PDF changed, else '
                             'unchanged)')
    parser.add_argument('--dry-run', action='store_true',
                        help='build and check, but leave the version record in the course configuration unchanged')
    args = parser.parse_args()
    cfg = load_config(args.course)
    paths = pdf_arguments(cfg, args.pdf, args.course.resolve())
    if 'gemini' in cfg['targets']:  # every document gives at least its PDF and the file of its page extracts
        gemini_limits(2 * len(cfg['documents']), sum(paths[d['id']].stat().st_size for d in cfg['documents']),
                      at_least=True)
    if shutil.which('pdftotext') is None:
        sys.exit('pdftotext not found: install poppler (brew install poppler)')
    if importlib.util.find_spec('pypdf') is None:
        sys.exit('pypdf not found: install it (python3 -m pip install pypdf)')

    if args.plugin_version and not re.fullmatch(r'\d+\.\d+\.\d+', args.plugin_version):
        sys.exit('--plugin-version must be X.Y.Z')
    if args.date:
        try:
            datetime.datetime.strptime(args.date, '%d.%m.%Y')
        except ValueError:
            sys.exit('--date must be DD.MM.YYYY')

    warnings = []
    docs = cfg['documents']
    # lines that recur across the documents of the course, e.g. the letterhead of every exercise sheet
    course_keys = Counter()
    if len(docs) > 1:
        for d in docs:
            course_keys.update(set().union(*(page_keys(t) for t in page_texts(paths[d['id']]))))
    data = {d['id']: read_document(cfg, d, paths[d['id']], args.date or creation_date(paths[d['id']]), warnings,
                                   course_keys) for d in docs}
    previous = previous_sources(cfg)
    changed = [d['id'] for d in docs if data[d['id']]['sha256'] != (previous.get(d['id']) or {}).get('sha256')]
    removed = [i for i in previous if i not in data]
    if args.plugin_version:
        plugin_version = args.plugin_version
    elif (changed or removed) and previous:
        plugin_version = bump(cfg['plugin_version'])
    else:
        plugin_version = cfg['plugin_version']

    newest = max((data[d['id']]['date'] for d in docs), key=date_key)
    total = sum(len(data[d['id']]['texts']) for d in docs)
    listing = '\n'.join(document_line(d, data[d['id']], 'de') for d in docs)
    texts = [t for d in docs for t in data[d['id']]['texts']]
    course_language = cfg['language'] or language(texts)
    values = {key: cfg[key] for key in ('slug', 'course', 'display_name', 'author')}
    values.update(date=newest, page_count=total, plugin_version=plugin_version, documents=listing,
                  document_count=len(docs), language=course_language, **chatai_values(cfg))
    targets = cfg['targets']
    description = claude_description(cfg, values) if 'claude' in targets else None
    gemini = gemini_description(cfg, values) if 'gemini' in targets else None
    if 'claude' in targets:
        warnings += reserved_name_warnings(cfg['slug'])
    plugin = render_template(cfg, values, args.course.resolve().parent)
    skill = plugin / 'skills' / cfg['slug']

    pages, documents = [], []
    for doc in docs:
        d = data[doc['id']]
        pages += write_document(skill, doc, d)
        documents.append({'id': doc['id'], 'title': doc['title'], 'pdf_name': doc['pdf_name'], 'version': d['date'],
                          'sha256': d['sha256'], 'page_count': len(d['texts']), 'sections': d['sections']})
    corpus = {'course': cfg['course'], 'author': cfg['author'], 'documents': documents, 'pages': pages}
    write_references(skill / 'references', corpus, source_index(cfg, docs, data, pages))
    search = load_search(skill)
    loaded_corpus, loaded_pages = search.load(skill)
    bodies = [p['body'] for p in loaded_pages]

    version = plugin_version + ('-dry-run' if args.dry_run else '')
    folders, corpora, built = {'chatgpt': plugin}, {}, []
    if 'claude' in targets:
        folders['claude'] = render_claude(cfg, values, skill, description)
    if 'gemini' in targets:
        folders['gemini'], corpora['gemini'] = render_gemini(cfg, values, skill, gemini, docs, data, corpus)
        check_gemini(zip_files(folders['gemini'], skill_in_zip(cfg, 'gemini'), docs, data))
    for target in targets:
        DIST.mkdir(exist_ok=True)
        if target == 'chatai':  # no ZIP: one persona file, the PDFs go into the collection on the service
            persona = DIST / zip_name(cfg['slug'], version, target)
            length = write_persona(cfg, values, docs, data, persona)
            built.append((target, persona, length, write_guide(cfg, values, target, persona.name)))
            continue
        prefix = skill_in_zip(cfg, target)
        zip_path, count = build_zip(DIST / zip_name(cfg['slug'], version, target), folders[target], prefix, docs,
                                    data)
        check_zip(zip_path, prefix, corpora.get(target, corpus), bodies)
        built.append((target, zip_path, count, write_guide(cfg, values, target, zip_path.name)))
    hit = None
    if cfg['check_query']:
        hits = search.search(loaded_corpus, loaded_pages, cfg['check_query'], 1)
        if not hits:
            sys.exit(f'check failed: the search finds nothing for "{cfg["check_query"]}"')
        hit = hits[0]
    stats, failures = measure(search, loaded_corpus, loaded_pages)

    if not args.dry_run:
        raw = json.loads(args.course.read_text(encoding='utf-8'))
        raw['plugin_version'] = plugin_version
        raw['source'] = {d['id']: {'date': data[d['id']]['date'], 'pages': len(data[d['id']]['texts']),
                                   'sha256': data[d['id']]['sha256']} for d in docs}
        generator = generator_version()
        if generator:
            raw['generator'] = generator
            if generator['modified']:
                warnings.append('build_tutor.py or template/ has uncommitted changes: the recorded generator '
                                'commit does not fully describe this build')
        args.course.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    for target, zip_path, count, install in built:
        if target == 'chatai':
            print(f'{zip_path.relative_to(HERE)}: {TARGET_NAMES[target]} for the collection '
                  f'{cfg["chatai"]["arcana"]}, system prompt of {count} characters (no PDFs: upload them to the '
                  f'collection)')
        else:
            print(f'{zip_path.relative_to(HERE)}: {TARGET_NAMES[target]}, {count} files, '
                  f'{zip_path.stat().st_size / 1e6:.1f} MB')
        print(f'{install.relative_to(HERE)}: installation guide for the students ({TARGET_NAMES[target]})')
    origin = 'set in the configuration' if cfg['language'] else 'language of the materials; set "language" to change'
    print(f'texts for the students: {course_language} ({origin})')
    for doc in docs:
        d = data[doc['id']]
        source = ('numbered page headings' if any(x.get('derived') for x in d['sections']) else 'bookmarks')
        sections = f'{len(d["sections"])} sections from {source}' if d['sections'] else 'no sections (page headings only)'
        print(f'  {doc["id"]}: {doc["pdf_name"]} of {d["date"]}, {len(d["texts"])} pages, {sections}'
              f'{"" if doc["id"] in changed else " (unchanged)"}')
    for i in removed:
        print(f'  {i}: removed since the last build')
    zips = sum(target != 'chatai' for target in targets)
    parts = ([] if not zips else ['the ZIP'] if zips == 1 else ['the ZIPs']) + (
        ['the persona file'] if 'chatai' in targets else [])
    marked = f' (dry run: {" and ".join(parts)} {"is" if len(built) == 1 else "are"} marked -dry-run)'
    print(f'tutor version {plugin_version}{marked if args.dry_run else ""}')
    if hit:
        print(f'search check: "{cfg["check_query"]}" -> {hit["doc"]}, PDF page {hit["pdf_page"]} '
              f'(printed {hit["printed_page"] or "unnumbered"})')
    for kind, (name, minimum) in KINDS.items():
        if kind not in stats:
            continue
        n, top1, top3 = stats[kind]
        print(f'search quality, {name}: {n} queries, top 1 {top1 / n:.0%}, top 3 {top3 / n:.0%}'
              f'{" (too few to judge)" if n < MIN_QUERIES else ""}')
        if n >= MIN_QUERIES and top3 / n < minimum:
            warnings.append(f'search: only {top3 / n:.0%} of the {name} among the first three hits (expected '
                            f'{minimum:.0%}), e.g. {"; ".join(failures.get(kind, [])[:4])}')
    if not any(stats.get(k, (0,))[0] >= MIN_QUERIES for k in ('title', 'reworded', 'number', 'index')):
        warnings.append('search: too few test queries (the materials have no detectable objects, sections or '
                        'headings); test the tutor by hand with typical questions')
    for w in warnings:
        print(f'warning: {w}')


if __name__ == '__main__':
    main()
