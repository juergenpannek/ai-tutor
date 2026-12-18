#!/usr/bin/env python3
"""Offline retrieval of literal excerpts from the approved course materials.

Commands:
  docs                              the approved documents with their ids
  search --query TEXT [--doc ID] [--limit N]
                                    ranked pages with excerpt, section, page heading
                                    and the numbered objects (definitions, theorems, ...)
  page [--doc ID] (--pdf-page N | --printed-page P) [--context K]
                                    full text of a page (and K neighbours)
  toc [--doc ID]                    sections (from bookmarks or numbered headings) with pages
"""
import argparse
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STOPWORDS = set("""
a an the of in on at to for from by with without and or not no is are was were be been being it its this that
these those what which who whom whose how why when where does do did can could should would will shall may might
must there here than then as into about between under over also only such some any each every all both other
me my i we our you your please explain explanation define defined definition tell describe give show called
understand understood
der die das den dem des ein eine einer eines einem einen und oder nicht kein keine ist sind war waren sein wird
werden wurde wurden was wer wie warum wann wo welche welcher welches im in am an auf aus bei mit nach von vom zu
zum zur fuer für über ueber unter um es sich auch nur noch so dass daß bitte erklär erkläre erklaere erklaerung
erklärung bedeutet bedeutung beschreibe heisst heißt gib zeige mir mich ich wir uns du dir definiert definieren
lautet versteht verstehe versteh gemeint bezeichnet nennt
""".split())

# Words that name a numbered object or a part of the document; with a number in the query they point to it
OBJECT_KINDS = ('Definition|Theorem|Lemma|Corollary|Proposition|Algorithm|Remark|Example|Assumption|Problem|'
                'Exercise|Task|Question|Solution|Proof|Satz|Korollar|Folgerung|Bemerkung|Beispiel|Annahme|'
                'Algorithmus|Übungsaufgabe|Aufgabe|Übung|Lösung|Beweis|Frage|Merke')
SECTION_WORDS = {'section', 'sectio', 'chapter', 'kapitel', 'abschnitt', 'unterabschnitt', 'part', 'teil'}
# Kind, optional number, then a title in parentheses or after a colon, or nothing else on the line;
# after a number also a title after white space and an optional dash (parse_objects keeps it only if
# it starts with a capital: 'Satz 4.1 Sei x', not 'Satz 4.1 folgt'). The number is taken whole or not at
# all, so that backtracking cannot read 'Satz 4.1' as 'Satz 4' with the title '1'.
OBJECT_RE = re.compile(r'^[ \t]*(' + OBJECT_KINDS + r')\b(?:[ \t]+(\d+(?:\.\d+)*[a-z]?)(?!\w|\.\d))?[ \t]*'
                       r'(?:\(([^)\n]{1,90})\)|[:.][ \t]*([^\n]{0,90})|(?=\n|$)'
                       r'|(?(2)(?<=[ \t])(?:[-–—][ \t]+)?([^\W\d_][^\n]{0,89})|(?!)))', re.M | re.I)
# A title that begins with a kind and a number: the line is a row of labels (table head, figure), no heading
LABEL_RE = re.compile(r'(?:' + OBJECT_KINDS + r')[ \t]+\d', re.I)
NUMBER_RE = re.compile(r'^\d+(?:\.\d+)*[a-z]?$')
TITLE_NUMBER_RE = re.compile(r'^\s*(\d+(?:\.\d+)*|[IVXLC]{2,}|[IVXLC](?=\.)|[A-H](?=\.?\s))\.?\s+(.*)$')

IRREGULAR = {'analyses': 'analysis', 'hypotheses': 'hypothesis', 'theses': 'thesis', 'criteria': 'criterion',
             'phenomena': 'phenomenon', 'matrices': 'matrix', 'vertices': 'vertex', 'indices': 'index',
             'appendices': 'appendix', 'axes': 'axis', 'children': 'child', 'men': 'man', 'women': 'woman'}

# BM25 parameters
K1 = 1.2
B = 0.75


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    return ' '.join(text.split())


def fold(token):
    """Umlauts and their ASCII spellings to the base vowel, sharp s to ss: Zustände,
    Zustaende and Zustand meet."""
    token = token.replace('ä', 'a').replace('ö', 'o').replace('ü', 'u').replace('ß', 'ss')
    return token.replace('ae', 'a').replace('oe', 'o').replace('ue', 'u')


def strip_once(token):
    for suffix, repl in (('ungen', 'ung'), ('heiten', 'heit'), ('keiten', 'keit'), ('schaften', 'schaft'),
                         ('ies', 'y'), ('sses', 'ss'), ('xes', 'x'), ('ches', 'ch'), ('shes', 'sh')):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[:-len(suffix)] + repl
    if token.endswith('s') and not token.endswith(('ss', 'us', 'is')) and len(token) >= 4:
        return token[:-1]
    for suffix, keep in (('en', 4), ('er', 4), ('e', 3), ('n', 4)):
        if token.endswith(suffix) and len(token) - len(suffix) >= keep and not token.endswith(('ung', 'heit', 'keit')):
            return token[:-len(suffix)]
    return token


def stem(token):
    """Light suffix stripping for English and German, enough to match plurals and
    common inflections (engines/engine, Strömungen/Strömung, Zustände/Zustand, matrices/matrix).
    Applied until nothing changes, so that every inflected form of a word ends in
    the same stem (configurations -> configuration -> configuratio)."""
    token = IRREGULAR.get(token, token)
    if token.endswith('ues') and len(token) > 3:
        token = token[:-1]  # values -> value before fold() hides the 'ue' and the 'us' rule keeps the 's'
    token = fold(token)
    if len(token) <= 3 or NUMBER_RE.match(token):
        return token
    for _ in range(3):
        shorter = strip_once(token)
        if shorter == token:
            break
        token = shorter
    return token


WORD_RE = re.compile(r'\d+(?:\.\d+)+|\w+')


def tokens(text):
    """Words and section numbers such as 2.4.1, normalized and stemmed."""
    return [stem(t) for t in WORD_RE.findall(normalize(text))]


def raw_words(query):
    return WORD_RE.findall(unicodedata.normalize('NFKC', query))


def query_terms(query):
    """Stems of the query without filler words. Words typed in capitals (AND, OR, IT)
    are kept: they are acronyms, not filler."""
    raw = raw_words(query)
    kept = [t for t in raw if t.casefold() not in STOPWORDS or (t.isupper() and len(t) >= 2)]
    kept = kept or raw
    return list(dict.fromkeys(stem(t.casefold()) for t in kept))


def query_numbers(query):
    """Numbers in the query and whether a section or object word names them:
    'Definition 2.12' -> ({'2.12'}, {'definition'}, False), 'Kapitel 3' -> ({'3'}, set(), True)."""
    raw = [t.casefold() for t in raw_words(query)]
    numbers = {t for t in raw if NUMBER_RE.match(t)}
    kinds = {stem(t) for t in raw if re.fullmatch(OBJECT_KINDS, t, re.I)}
    section = any(t in SECTION_WORDS or stem(t) in SECTION_WORDS for t in raw)
    return numbers, kinds, section


# Where the page extracts of a document are bundled in one file (references/<id>.md, path in the corpus
# references/<id>.md#pdf-NNN), every page begins with this line
PAGE_MARK = re.compile(r'\n<a id="(pdf-\d+)"></a>\n')


def read_extract(root, path, bundles):
    """Text of the page extract at path: a file of its own (references/<id>/pdf-NNN.md), or a page in the
    bundle of its document (references/<id>.md#pdf-NNN). bundles caches the bundles read so far."""
    file, _, page = path.partition('#')
    if not page:
        return (root / file).read_text(encoding='utf-8')
    if file not in bundles:
        parts = PAGE_MARK.split((root / file).read_text(encoding='utf-8'))
        bundles[file] = {}
        for name, text in zip(parts[1::2], parts[2::2]):
            bundles[file].setdefault(name, text[:-1] if text.endswith('\n') else text)
    return bundles[file][page]


def body_of(raw):
    return raw.split('<!-- SOURCE TEXT -->\n', 1)[1] if '<!-- SOURCE TEXT -->\n' in raw else raw


def parse_objects(body):
    """Objects that start on this page: definitions, theorems, examples, exercises,
    solutions ..., numbered or not: [(label, kind stem, number, title stems)]."""
    found, seen = [], set()
    for kind, number, paren, after, run_on in OBJECT_RE.findall(body):
        if run_on:
            # not a reference in running text ('Theorem 4.1 and Lemma 3.2 show ...') and not a row of
            # labels from a table or figure ('Task 1   Task 2   Task 3')
            if not run_on[0].isupper() or LABEL_RE.match(run_on):
                continue
            after = run_on
        title = (paren or after or '').strip(' .:')
        if not number and not title and not re.fullmatch(r'\w+', kind):
            continue
        label = kind + (f' {number}' if number else '') + (f' ({title})' if title else '')
        if label in seen:
            continue
        seen.add(label)
        found.append((label, stem(kind.casefold()), number.casefold() if number else None,
                      set(tokens(title)) if paren or (after and len(title) <= 60) else set()))
    return found


def contains_sequence(haystack, needle):
    if not needle or len(needle) > len(haystack):
        return False
    first = needle[0]
    for i, token in enumerate(haystack[:len(haystack) - len(needle) + 1]):
        if token == first and haystack[i:i + len(needle)] == needle:
            return True
    return False


def load(root=ROOT):
    corpus = read_corpus(root)
    pages, bundles = [], {}
    for item in corpus['pages']:
        body = body_of(read_extract(root, item['path'], bundles))
        toks = tokens(body)
        objs = parse_objects(body)
        pages.append({'item': item, 'body': body, 'tokens': toks, 'counts': Counter(toks), 'objs': objs,
                      'objects': [o[0] for o in objs], 'heading': set(tokens(item.get('heading') or ''))})
    return corpus, pages


def read_corpus(root=ROOT):
    corpus = json.loads((root / 'references/corpus.json').read_text(encoding='utf-8'))
    if 'documents' not in corpus:  # corpus of a single document (older builds)
        doc = {'id': 'notes', 'title': corpus.get('document'), 'pdf_name': corpus.get('document'),
               'version': corpus.get('version'), 'sections': corpus.get('sections', []),
               'page_count': len(corpus['pages'])}
        corpus = {**corpus, 'documents': [doc]}
        for item in corpus['pages']:
            item.setdefault('doc', 'notes')
    return corpus


def document(corpus, doc_id):
    return next(d for d in corpus['documents'] if d['id'] == doc_id)


def split_title(title):
    """'2.4 Heat Exchangers' -> ('2.4', 'Heat Exchangers'); titles without a number keep it all."""
    m = TITLE_NUMBER_RE.match(title)
    return (m.group(1).casefold(), m.group(2)) if m and m.group(2) else (None, title)


def section_starts(corpus):
    """(doc, pdf_page) -> [(number, title stems)] of the sections that start there."""
    starts = {}
    for doc in corpus['documents']:
        for sec in doc.get('sections', []):
            number, title = split_title(sec['title'])
            starts.setdefault((doc['id'], sec['pdf_page']), []).append((number, set(tokens(title))))
    return starts


def vocabulary(pages):
    vocab = Counter()
    for page in pages:
        vocab.update(page['counts'].keys())
    return vocab


def expand(terms, vocab):
    """Query terms as groups of alternative stems. A term the materials never contain is
    split into two known words (Bernoulligleichung -> bernoulli + gleichung) or matched as the
    beginning of known words (Wärmeleit -> warmeleitung...)."""
    groups = []
    for term in terms:
        if vocab.get(term) or NUMBER_RE.match(term) or len(term) < 5:
            groups.append((term, {term}))
            continue
        split = None
        for i in range(len(term) - 3, 2, -1):
            left, right = term[:i], term[i:]
            for r in (right, stem(right), right.lstrip('s'), stem(right.lstrip('s'))):
                if vocab.get(left) and len(r) >= 3 and vocab.get(r):
                    split = (left, r)
                    break
            if split:
                break
        if split:
            groups += [(split[0], {split[0]}), (split[1], {split[1]})]
            continue
        prefixed = {w for w in vocab if w.startswith(term)} or {w for w in vocab if len(w) >= 5 and term.startswith(w)}
        groups.append((term, set(sorted(prefixed, key=lambda w: -vocab[w])[:5]) or {term}))
    return groups


def search(corpus, pages, query, limit, doc=None):
    terms = query_terms(query)
    if not terms:
        return []
    if doc:
        pages = [p for p in pages if p['item']['doc'] == doc]
    n = len(pages)
    if not n:
        return []
    groups = expand(terms, vocabulary(pages))
    numbers, kinds, section_word = query_numbers(query)
    avg = sum(len(p['tokens']) for p in pages) / n
    df = {g: sum(any(a in p['counts'] for a in alts) for p in pages) for g, alts in groups}
    idf = {g: math.log(1 + (n - df[g] + 0.5) / (df[g] + 0.5)) for g, _ in groups}
    plain = [g for g, _ in groups if not NUMBER_RE.match(g)]
    starts = section_starts(corpus)
    results = []
    for page in pages:
        cnt = page['counts']
        counts = {g: sum(cnt[a] for a in alts) for g, alts in groups}
        coverage = sum(c > 0 for c in counts.values()) / len(groups)
        bonus = 0.0
        # a number in the query names an object or a section on this page: "Definition 2.12", "Aufgabe 3", "2.4.2"
        for _, kind, number, _ in page['objs']:
            if number and number in numbers and (kind in kinds or '.' in number):
                bonus = max(bonus, 6.0 if kind in kinds else 4.0)
        for number, _ in starts.get((page['item']['doc'], page['item']['pdf_page']), []):
            if number and number in numbers and ('.' in number or section_word):
                bonus = max(bonus, 5.0)
        if not coverage and not bonus:
            continue
        score = sum(idf[g] * c * (K1 + 1) / (c + K1 * (1 - B + B * len(page['tokens']) / avg))
                    for g, c in counts.items() if c)
        score = score * coverage ** 2 if coverage else 1.0
        if len(plain) > 1 and contains_sequence(page['tokens'], plain):
            score *= 1.5
        # the page defines or states the term: definition, theorem, ... with the term in its title
        for _, _, _, title_tokens in page['objs']:
            if plain and title_tokens and all(g in title_tokens for g in plain):
                bonus = max(bonus, 3.0 if title_tokens == set(plain) else 2.0)
        # a section about the term starts on this page
        for _, title_tokens in starts.get((page['item']['doc'], page['item']['pdf_page']), []):
            if plain and title_tokens and all(g in title_tokens for g in plain):
                bonus = max(bonus, 2.0)
        # the page heading (slide title, running head) names the term
        if plain and page['heading'] and all(g in page['heading'] for g in plain):
            bonus = max(bonus, 1.5 if page['heading'] == set(plain) else 1.0)
        score *= 1 + bonus
        if page['item']['role'] == 'navigation':
            score *= 0.15
        needles = sorted((alts for g, alts in groups if counts[g]), key=lambda alts: min(df.get(a, 0) for a in alts))
        results.append((score, page, needles[0] if needles else set()))
    results.sort(key=lambda r: (-r[0], r[1]['item']['doc'], r[1]['item']['pdf_page']))
    out = []
    for score, page, needle in results[:limit]:
        item, body = page['item'], page['body']
        start = max(0, excerpt_position(body, needle) - 180)
        out.append({'doc': item['doc'], 'document': document(corpus, item['doc'])['pdf_name'],
                    'pdf_page': item['pdf_page'], 'printed_page': item['printed_page'],
                    'section': item.get('section_path') or item.get('section'), 'heading': item.get('heading'),
                    'objects': page['objects'], 'path': item['path'], 'role': item['role'],
                    'score': round(score, 3), 'excerpt': body[start:start + 1000]})
    return out


def excerpt_position(body, needle):
    """Position of the first word of the page whose stem is one of the needle stems."""
    for m in re.finditer(r'\w+', body):
        if stem(normalize(m.group())) in needle:
            return m.start()
    return 0


def show_pages(corpus, root, doc, center, context):
    items = [it for it in corpus['pages'] if it['doc'] == doc]
    parts, bundles = [], {}
    for n in range(max(1, center - context), min(len(items), center + context) + 1):
        parts.append(read_extract(root, items[n - 1]['path'], bundles))
    return '\n\n'.join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('docs', help='the approved documents')
    s = sub.add_parser('search', help='ranked pages for a query')
    s.add_argument('--query', required=True, help='search words')
    s.add_argument('--doc', help='only this document (id from "docs")')
    s.add_argument('--limit', type=int, default=6, help='number of hits, 1 to 20 (default 6)')
    p = sub.add_parser('page', help='full text of a page')
    p.add_argument('--doc', help='document id (needed if there is more than one document)')
    which = p.add_mutually_exclusive_group(required=True)
    which.add_argument('--pdf-page', type=int, help='position of the page in the PDF, from 1')
    which.add_argument('--printed-page', help='page number as printed on the page')
    p.add_argument('--context', type=int, default=0, help='also print this many pages before and after (0 to 3)')
    t = sub.add_parser('toc', help='sections from bookmarks or numbered headings')
    t.add_argument('--doc', help='only this document')
    args = parser.parse_args()

    corpus = read_corpus()
    ids = [d['id'] for d in corpus['documents']]
    if getattr(args, 'doc', None) and args.doc not in ids:
        parser.error(f'unknown document {args.doc}; documents: {", ".join(ids)}')
    if args.command == 'docs':
        for d in corpus['documents']:
            print(f'{d["id"]}: {d["title"]} (assets/{d["pdf_name"]}, version {d["version"]}, '
                  f'{d["page_count"]} PDF pages, {len(d.get("sections", []))} sections)')
        return
    if args.command == 'toc':
        for d in corpus['documents']:
            if args.doc and d['id'] != args.doc:
                continue
            print(f'# {d["title"]} ({d["id"]}, assets/{d["pdf_name"]})')
            if not d.get('sections'):
                print('No sections found. Use the page headings in references/source-index.md.')
            for sec in d.get('sections', []):
                printed = sec.get('printed_page') or 'unnumbered'
                print(f'{"  " * sec["level"]}{sec["title"]}  (PDF page {sec["pdf_page"]}, printed {printed})')
        return
    if args.command == 'page':
        doc = args.doc or (ids[0] if len(ids) == 1 else None)
        if doc is None:
            parser.error(f'several documents: pass --doc ({", ".join(ids)})')
        items = [it for it in corpus['pages'] if it['doc'] == doc]
        if args.printed_page is not None:
            hits = [it['pdf_page'] for it in items
                    if it['printed_page'] is not None and str(it['printed_page']) == args.printed_page]
            if not hits:
                parser.error(f'no page of {doc} is printed as {args.printed_page}')
            if len(hits) > 1:
                parser.error(f'printed page {args.printed_page} occurs on PDF pages {", ".join(map(str, hits))}: '
                             f'use --pdf-page')
            center = hits[0]
        else:
            center = args.pdf_page
        if not 1 <= center <= len(items):
            parser.error('PDF page outside approved document')
        if not 0 <= args.context <= 3:
            parser.error('--context must be between 0 and 3')
        print(show_pages(corpus, ROOT, doc, center, args.context))
        return
    if not query_terms(args.query) or not 1 <= args.limit <= 20:
        parser.error('supply a nonempty query and a limit between 1 and 20')
    corpus, pages = load()
    results = search(corpus, pages, args.query, args.limit, args.doc)
    print(json.dumps({'documents': ids, 'query': args.query, 'terms': query_terms(args.query), 'results': results,
                      'notice': 'Read the full source page and context before answering. Extracted equations and '
                                'diagrams require visual verification in the original PDF.'},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
