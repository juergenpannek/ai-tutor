#!/usr/bin/env python3
"""Build the slide decks for lecturers: German from docs/src/anleitung.html, English from
docs/src/guide.html.

Embeds the logos from docs/logos/ as data URIs, fills in the footers, turns
every non-ASCII character into an HTML entity (ITL design system: single
files are pure ASCII) and prints the PDF with headless Chrome:

    python3 docs/build_docs.py

Writes docs/<name>.html (self-contained) and docs/<name>.pdf for each. Chrome is taken from
AI_TUTOR_CHROME (environment or .env), else from its usual places.
"""
import base64
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
DECKS = ('anleitung', 'guide')  # German, English: docs/src/<name>.html -> docs/<name>.html, .pdf
MAC_CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
ITL_ALT = 'ITL'


def local_setting(name):
    """A local setting from the environment or from .env in the repository (gitignored)."""
    if os.environ.get(name):
        return os.path.expanduser(os.path.expandvars(os.environ[name]))
    env = DOCS.parent / '.env'
    for line in env.read_text(encoding='utf-8').splitlines() if env.is_file() else []:
        key, sep, value = line.strip().partition('=')
        if sep and key == name and value.strip().strip('"\''):
            return os.path.expanduser(os.path.expandvars(value.strip().strip('"\'')))
    return None


def data_uri(name):
    path = DOCS / 'logos' / name
    mime = 'image/png' if path.suffix == '.png' else 'image/jpeg'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def foot(itl_logo):
    return ('<span class="txt"></span>'
            f'<img class="itl" src="{data_uri(itl_logo)}" alt="{ITL_ALT}">')


def to_ascii(html):
    """Non-ASCII characters as numeric entities; style and script must be ASCII already."""
    for block in re.findall(r'<(?:style|script)>(.*?)</(?:style|script)>', html, re.S):
        bad = sorted({c for c in block if ord(c) > 127})
        if bad:
            sys.exit(f'non-ASCII characters in <style> or <script>: {"".join(bad)} (put language-specific text in HTML '
                     f'attributes such as data-foot and data-of)')
    return html.encode('ascii', 'xmlcharrefreplace').decode('ascii')


def find_chrome():
    """Chrome from AI_TUTOR_CHROME, else from its usual places; None if there is none."""
    setting = local_setting('AI_TUTOR_CHROME')
    if setting:
        found = setting if Path(setting).is_file() else shutil.which(setting)
        if not found:
            sys.exit(f'Chrome not found: AI_TUTOR_CHROME is {setting}, which does not exist')
        return found
    return ((MAC_CHROME if Path(MAC_CHROME).exists() else None)
            or shutil.which('google-chrome') or shutil.which('chromium'))


def main():
    chrome = find_chrome()
    for name in DECKS:
        src, html_path, pdf_path = DOCS / 'src' / f'{name}.html', DOCS / f'{name}.html', DOCS / f'{name}.pdf'
        html = src.read_text(encoding='utf-8')
        html = html.replace('{{FOOT}}', foot('itl-logo-farbig.png'))
        html = html.replace('{{FOOT_DARK}}', foot('itl-logo-weiss.png'))
        html_path.write_text(to_ascii(html), encoding='ascii')
        print(f'{html_path.relative_to(DOCS.parent)}: {html_path.stat().st_size / 1e3:.0f} kB')
        if not chrome:
            print('Chrome not found: the HTML is built, the PDF is not')
            continue
        try:
            subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                            f'--print-to-pdf={pdf_path}', html_path.as_uri()], check=True, capture_output=True,
                           text=True)
        except (OSError, subprocess.CalledProcessError) as e:
            sys.exit(f'Chrome failed for {pdf_path.name}: {(getattr(e, "stderr", None) or str(e)).strip()}')
        print(f'{pdf_path.relative_to(DOCS.parent)}: {pdf_path.stat().st_size / 1e3:.0f} kB')


if __name__ == '__main__':
    main()
