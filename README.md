# AI-Tutor

*English · [Deutsch](README.de.md)*

<img src="docs/logos/ai-tutor-avatar.png" alt="Owl reading a book, the AI-Tutor logo" width="96" align="right">

A generator for document-bound course tutors: from the materials of any course (lecture notes, slide decks, exercise sheets, manuals: any PDF with text) it builds a ChatGPT plugin that answers the students' questions **only from these materials and cites document, section and page**. It adds no examples, proofs or facts of its own, and it says so when the materials give no answer. Every student installs a private copy from a ZIP file, which the lecturer distributes through the course's learning platform (Stud.IP, Moodle, …).

The repository holds no course materials, nothing extracted from them and no course data. Each course describes its tutor in a small configuration file, `tutor.json`, that lives **with the course materials**, wherever the lecturer keeps them: best in the course's own Git repository, but any folder works. The build reads it and the PDFs it names, writes the ZIP here into `dist/` and records in that file which version was built from which PDFs with which generator commit. So the course shows that its tutor comes from here, and every delivery can be traced there.

**Guide for lecturers:** a slide deck in the ITL design (16:9, 16 slides) that shows step by step how to create the tutor for another course and how the students set it up, in English ([docs/guide.html](docs/guide.html), [docs/guide.pdf](docs/guide.pdf)) and German ([docs/anleitung.html](docs/anleitung.html), [docs/anleitung.pdf](docs/anleitung.pdf)). In the browser the arrow keys, the space bar or the buttons bottom right move between the slides. `python3 docs/build_docs.py` builds all four files from `docs/src/guide.html`, `docs/src/anleitung.html` and the logo in `docs/logos/`.

## Quick start

1. **Get access.** The repository is private: ask its maintainers (ITL, TU Braunschweig) for an invitation. The role *Reporter* is enough to build tutors; *Developer* is needed to contribute changes (see *Developing and adapting*).
2. **Clone it and install the requirements** (see *Requirements*):

   ```bash
   git clone <address of the repository>
   ```

   The address comes with the invitation.

   ```bash
   cd ai-tutor && python3 -m pip install pypdf
   ```

3. **Describe your course:** copy [courses/example.json](courses/example.json) as `tutor.json` next to your course materials and fill it in (see *Adding a course*).
4. **Try it without changing anything:**

   ```bash
   python3 build_tutor.py <your course>/tutor/tutor.json --dry-run
   ```

   Read the warnings, then build for real, test the ZIP in your own ChatGPT account and hand it out (see *Building a tutor*).

## Contents

| Path | Content |
|---|---|
| `template/` | The plugin with placeholders such as `{{course}}`, `{{author}}` and `{{date}}`, including in file names (`skills/{{slug}}/`) |
| `template/plugin.de.json`, `plugin.en.json` | Manifest in German and English: name, version, descriptions, example prompts (the build takes the one of the course's language, see `language`) |
| `template/assets/icon.svg` | Default icon, the owl of the project avatar (a course can bring its own one) |
| `template/skills/{{slug}}/SKILL.md` | The tutor's instructions (German): the approved materials are the only source, answers cite document, section and page, and the tutor gives no examples, proofs, solutions or interpretations of its own; its texts fit any subject. They also cover exercises, gaps, contradictions between documents and questions about the exam |
| `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | Display name and default prompt, German and English |
| `template/skills/{{slug}}/scripts/search_notes.py` | Offline search over the page extracts, used by the tutor (see *How the tutor finds things*) |
| `template/INSTALL.de.md`, `INSTALL.en.md` | Installation guide for the students, German and English, rendered next to the ZIP |
| `courses/example.json` | Example of a course configuration (the real ones live with the course materials) |
| `build_tutor.py` | Builds a tutor from a course configuration and the PDFs |
| `publish_github.py` | Publishes a release baseline to a GitHub mirror, see *Publishing a release to GitHub* |
| `docs/` | Slide deck for lecturers in English (`guide.html`, `guide.pdf`) and German (`anleitung.html`, `anleitung.pdf`), built from `src/` by `build_docs.py`; the ITL logo and the project avatar (`logos/ai-tutor-avatar.svg`, `.png`) |
| `README.md`, `README.de.md` | This guide in English and German |
| `tests/` | Unit tests of search and build on made-up data: `python3 -m unittest discover tests` (own tests for a particular course are recommended, see *Developing and adapting*) |
| `.env.example` | Template for `.env`: local paths for working on the repository, such as the file with the GitLab token. Copy it to `.env` (gitignored) and set your own paths, see *Local settings*; not needed for building tutors |
| `build/`, `dist/` | Build output: the rendered plugin and the ZIP with the installation guide (gitignored, as they contain the course materials) |

## Requirements

- Python 3.9 or newer
- `pdftotext` from poppler: on macOS `brew install poppler`, on Debian or Ubuntu `sudo apt install poppler-utils`; on Windows the simplest way is WSL with the Linux commands
- pypdf (`python3 -m pip install pypdf`)
- for testing a tutor: a ChatGPT account in which the "Plugin Creator" is available
- only for the PDF of the slide deck: Chrome or Chromium

## Adding a course

Create a `tutor.json` next to your course materials, for example by copying [courses/example.json](courses/example.json). Any folder works, for example a folder `tutor/` in the course repository; all paths in the file are relative to it. If the materials are in a Git repository, add a short `README.md` next to the file that points here, so that others see where the tutor comes from.

**Rights to the materials:** the ZIP contains the complete PDFs, and every student uploads them into their own ChatGPT account. Include only materials that you may pass on in this way and that you hand out to the students anyway.

```json
{
  "slug": "vorlesungx-tutor",
  "course": "VorlesungX",
  "display_name": "VorlesungX Tutor",
  "author": "Jane Doe",
  "documents": [
    {"id": "notes", "title": "Lecture notes", "pdf_name": "vorlesungx.pdf", "path": "../notes/vorlesungx.pdf"},
    {"id": "slides", "title": "Slides of all units", "pdf_name": "vorlesungx-slides.pdf", "path": "../slides/all-units.pdf"},
    {"id": "exercises", "title": "Exercise sheets with solutions", "pdf_name": "vorlesungx-exercises.pdf", "path": "../exercises/all-sheets.pdf"}
  ],
  "check_query": "TermX",
  "plugin_version": "0.1.0",
  "source": null
}
```

| Key | Meaning |
|---|---|
| `slug` | Name of the plugin and the skill: lowercase words joined by hyphens |
| `course`, `display_name`, `author` | Used in the instructions, the manifest and the installation guide |
| `documents` | The approved materials: `id` (lowercase words joined by hyphens, used in `--pdf` and by the tutor), `title` (how the tutor names it), `pdf_name` (file name in the plugin, `assets/<pdf_name>`), `path` (optional: where the built PDF lies, relative to the configuration file). A course with one PDF may give `"pdf_name": "<file>.pdf"` instead |
| `check_query` | Optional: a term that has to be found after the build (smoke test) |
| `toc_heading`, `index_heading` | Optional fallbacks for PDFs without bookmarks: first line of the table of contents page (copied literally into `source-index.md`) and running head of the subject index (from there on, pages count as navigation) |
| `language` | Optional: `de` or `en`, the language of the texts the students see (description and example prompts in ChatGPT, installation guide). Without it the build takes the language of the materials and says which one. The tutor's instructions stay German; it answers in the language of the question |
| `icon` | Optional: path of an SVG icon relative to the configuration file |
| `plugin_version`, `source`, `generator` | Version record, written by the build: plugin version; per document date, page count and SHA-256 of the PDF of the last build; repository and commit of this generator |

**What the build needs from a PDF**, and what it does without:

- **Text.** A scanned PDF stops the build with a hint to run OCR first (`ocrmypdf --language deu+eng in.pdf out.pdf`). Single pages without text (figures, blank pages) are reported.
- **Bookmarks** give every page its section; LaTeX (`hyperref`), Word and PowerPoint export them. Without bookmarks the sections are derived from numbered page headings ("4.2 Stability"); slide decks get the slide title of every page as its heading. Head and foot lines that recur on many pages are ignored for this.
- **Page labels** give the printed page numbers (LaTeX: `\frontmatter`/`\mainmatter` with `hyperref`). Without them the build reads the numbers from head and foot lines ("Seite 12", "Folie 12", "12 / 40", a number alone at the bottom); a number only counts if its offset to the PDF page is confirmed by neighbouring pages, so restarting numbering is followed and formulas are not mistaken for page numbers. Pages without a confirmed number are marked unnumbered and cited by their PDF page. Printed numbers that occur twice are reported; the tutor then cites the PDF page as well.
- **Objects** such as definitions, theorems, examples, exercises ("Aufgabe 3", "Exercise 2.3") and solutions are recognized at the start of a line, numbered or not, in English and German.
- **Two-column pages** are a known limit: `pdftotext -layout` interleaves the columns, which weakens phrase matching and the page heading, not the word search.
- Front and back matter (contents, lists, bibliography, glossary, index, in English or German) count as navigation and rank lower in the search.

## Building a tutor

1. Produce the PDFs in the version that is released to the students, and update this repository (`git pull`).
2. Run the build here, with the path of your course's `tutor.json`:

   ```bash
   python3 build_tutor.py <your course>/tutor/tutor.json
   ```

   The PDFs are taken from the `path` of each document. `--pdf <id>=<file>` (one document: `--pdf <file>`) overrides it, e.g. for a PDF elsewhere; a single document without `path` also takes the environment variable `TUTOR_PDF`. More options:
   - `--date DD.MM.YYYY` sets the version date of all documents (default: the creation date of each PDF).
   - `--plugin-version X.Y.Z` sets the plugin version. Default: the next patch version if a PDF differs from the last build, otherwise the current one. Pass it when only the template changed, so that the students can tell the versions apart.
   - `--dry-run` builds and checks, but leaves the version record in the course configuration unchanged.

   The script
   - renders `template/` into `build/<slug>/<slug>/`, with the German or English texts for the students (`language`, else the language of the materials);
   - extracts every page with `pdftotext -layout`, reads page labels and bookmarks with pypdf and finds section and heading of every page;
   - writes the page extracts (`references/<id>/pdf-NNN.md`), `corpus.json` (documents with sections and hashes; printed page, role, section and heading of every page) and `source-index.md` (sections, table of contents and page map per document);
   - writes `dist/<slug>-<version>.zip` with the PDFs and `dist/INSTALL-<slug>.md`, and checks the ZIP: every page extract is in it, every PDF matches its hash, and the search finds `check_query`;
   - **measures the search** with queries generated from the materials themselves and warns for every kind of query (with at least 10 queries) that misses its threshold: titles of objects and sections (70 % among the first three hits), the same titles reworded as a student would ask, as a question, in the plural or with a word left out (60 %), numbers such as "Definition 2.12" or "Abschnitt 4.2" (70 %), the entries of the documents' own subject index, chosen by the author and therefore an independent check (50 %), and three rare words of a page, a check of the text extraction (90 %). If no kind has enough queries, it says so: test the tutor by hand then;
   - updates `plugin_version`, `source` and `generator` in the course configuration (warning if `build_tutor.py` or `template/` have uncommitted changes, because the recorded commit would not describe the build).

   Read the warnings: pages without text, duplicate page numbers and a weak search are signs that the PDF needs bookmarks, page labels or OCR.
3. Test the ZIP: install it in your own ChatGPT account as described in the installation guide, ask a question and compare the cited page with the PDF.
4. Keep the record of the delivery with the course:
   - **Course materials in Git:** commit the changed `tutor.json` and tag that commit (an annotated tag such as `Baseline-Tutor-<YYYY-MM-DD>`; message: plugin version, generator commit, file name, size and SHA-256 of the ZIP). Never move or delete such a tag.
   - **Without Git:** keep a copy of the `tutor.json` of the build together with the delivered ZIP, so that you can later tell which PDFs and which generator version a file came from.

   The ZIP and the build folder stay here, gitignored. They contain your materials: delete them (`rm -rf build dist`) once the ZIP is handed out; the record kept in this step still tells which PDFs and which generator version it came from.
5. Upload the ZIP and the installation guide to your course's learning platform (for example Stud.IP or Moodle) and tell the students to install the new version. Their private copies are not updated automatically.

## How the tutor finds things

`search_notes.py` runs offline in the student's ChatGPT sandbox (Python standard library only):

- `docs`, `toc [--doc ID]`: documents and their sections;
- `search --query TEXT [--doc ID]`: pages ranked with BM25. Words are matched in their stem form: English and German plurals and endings (Strömungen/Strömung, matrices/matrix), umlaut plurals and spellings (Zustände/Zustaende/Zustand). A word the materials never contain is split into known words or matched as their beginning (Bernoulligleichung finds Bernoulli-Gleichung). Filler words such as "what is" or "erkläre … definiert" are dropped, words typed in capitals (AND, OR, IT) are kept. Pages on which an object with the term in its title begins, on which a section about it starts, or whose heading (slide title) names it rank first; a number in the query ("Definition 2.12", "Aufgabe 3", "Abschnitt 4.2") leads to that object or section; navigation pages rank lower. Every hit gives document, printed page, section path, heading and the objects of the page;
- `page --doc ID (--pdf-page N | --printed-page P) [--context K]`: a page with its neighbours.

The search and the build were reviewed independently (17.11.2026) and tested on twelve different materials: English and German lecture notes with and without bookmarks and page labels (up to 647 pages), slide decks, a manual, exercise sheets with solutions, a course of three exercise decks and a scanned PDF (stops with the OCR hint). Every kind of generated query reaches its threshold on all of them; reworded titles are among the first three hits for 93 to 100 %. On English lecture notes of 204 pages the first hit is the defining page for 99 % of the definition titles, also as a question or in the plural (before: 73, 57 and 52 %), and 88 % of the entries of the notes' own subject index are among the first three hits.

## Known limits

- **ChatGPT only.** Students need a ChatGPT account in which the "Plugin Creator" is available; without it the tutor cannot be installed. There is no version for other assistants.
- **Private copies.** Every student installs a copy of their own; new versions are not delivered automatically.
- **Languages.** The search knows German and English (word stems, filler words, objects such as "Definition" or "Aufgabe"); materials in other languages are matched by plain words only. The tutor's instructions are German, the texts the students see are German or English (`language`); the tutor answers in the language of the question.
- **Text extraction.** Scanned PDFs need OCR first. Pages that are only figures have no text and cannot be found by the search. Formulas, tables and figures come out of `pdftotext` imperfectly, and the tutor is told to check them in the PDF. On two-column pages the columns get interleaved (see *What the build needs from a PDF* above).
- **Mistakes.** The tutor can be wrong; students are told to check every answer against the cited page.

## Developing and adapting

### What to change where

| Goal | File | Applies to |
|---|---|---|
| How the tutor reads, cites and answers, and its limits | `template/skills/{{slug}}/SKILL.md` (German) | all courses |
| Description and example prompts shown in ChatGPT | `template/plugin.de.json`, `template/plugin.en.json` | all courses of that language |
| Default prompt of the skill | `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | all courses of that language |
| Installation guide for the students | `template/INSTALL.de.md`, `template/INSTALL.en.md` | all courses of that language |
| Language of these texts | `language` in the course's `tutor.json` | one course |
| Icon | `template/assets/icon.svg`; for one course `icon` in its `tutor.json` | all courses or one |
| Name, author, documents, smoke test | the course's `tutor.json` | one course |
| Reading the PDFs, sections, page numbers, search measurement | `build_tutor.py` | all courses |
| The search the tutor runs | `template/skills/{{slug}}/scripts/search_notes.py` | all courses |
| Guide for lecturers | `docs/src/guide.html` (English) and `docs/src/anleitung.html` (German), then `python3 docs/build_docs.py` | – |
| This guide | `README.md` (English) and `README.de.md` (German) | – |

Placeholders in the template are written as `{{name}}`, also in file names; available are `slug`, `course`, `display_name`, `author`, `date` (newest document), `page_count` (all documents), `documents` (Markdown list of the documents with version and pages), `document_count`, `plugin_version` and `language` (`de` or `en`). An unknown placeholder stops the build; a new one needs a value in `build_tutor.py` (the dictionary `values` in `main`). Text files (`.md .json .yaml .py .svg .txt`) are rendered, other files are copied.

**Language variants:** a template file named `<name>.de.<ext>` or `<name>.en.<ext>` is used only for courses of that language and is renamed to `<name>.<ext>`; files without a language part are used for all courses. Change both variants together; a unit test checks that every variant exists in both languages. Another language needs a variant of every such file and its code in `LANGUAGES` in `build_tutor.py`; the search knows only German and English, though.

A course can set only the keys of its `tutor.json`; the instructions are the same for all courses. If a course needs something of its own, open an issue: a new configuration key is better than a second template.

### Rules

- Nothing in the template, the code, the tests or the documentation may be specific to one course, one subject or one kind of material; examples use the made-up course VorlesungX.
- No course materials and nothing extracted from them (page extracts, `corpus.json`, `source-index.md`) go into the repository, not even into tests.
- `search_notes.py` runs in the students' ChatGPT sandbox: Python standard library only, and it must keep reading the `corpus.json` of older builds.
- The tutor's instructions are German; the texts the students see, the README and the slide deck exist in German and English and are changed together; code and commit messages are English.

### Testing a change

1. Run the unit tests: `python3 -m unittest discover tests`.
2. Build several different materials with `--dry-run`, with configurations and PDFs kept outside the repository: English and German lecture notes with and without bookmarks and page labels, a long script of several hundred pages, slide decks, a manual with restarting page numbers, exercise sheets with solutions as several documents of one course, and a scanned PDF (must stop with the OCR hint). Compare the search measurement with the previous version: no kind of query may miss its threshold, and every new warning needs a reason. If the output should not change at all, build the previous commit in a temporary folder (`git archive`) and compare the two `build/` folders.
3. Delete `build/` and `dist/` afterwards: they contain other people's materials.
4. After a change of `template/`, rebuild every course with a new `--plugin-version`, so that the students can tell the versions apart.

**Tests:** the unit tests in `tests/` check search and build on small made-up data that belong to no course, so that the repository needs no course materials. They do not show how well the tutor works for a particular course. It is a good idea, though not required, to write your own tests for your course, for example a list of terms, definitions and pages the tutor should find in your materials, and to keep them with the materials, not here. Without them, the search measurement and `check_query` of the build (see *Building a tutor*) and the questions in your own account give a first check.

### Contributing

Open an issue, work in a branch `<issue number>-<short-name>` from `main` and finish with a merge request. `main` is protected: only maintainers push and merge there, so Developers change it through merge requests. Commit `build_tutor.py` and `template/` before you build a tutor for delivery: the build records the generator commit in the course's `tutor.json` and warns if there are uncommitted changes. For pushing with an access token see *Local settings*.

### Publishing a release to GitHub

GitLab is the main repository. Selected states can be published to a GitHub mirror, without the history between them:

1. Mark the release on GitLab: an annotated tag `release-<YYYY-MM-DD>` on a commit of `main`, pushed to GitLab.

   ```bash
   git tag -a release-2026-12-09 -m "Release 2026-12-09: <what changed>"
   ```

2. Set `AI_TUTOR_GITHUB_REPO`, `AI_TUTOR_GITHUB_TOKEN_FILE` and, if you like, `AI_TUTOR_GITHUB_EMAIL` in `.env` (see *Local settings*).
3. Try it, then publish:

   ```bash
   python3 publish_github.py release-2026-12-09 --dry-run
   ```

   ```bash
   python3 publish_github.py release-2026-12-09
   ```

The script makes one commit on `main` of the GitHub repository with exactly the files of the tag; its only parent is the previous baseline there, and it carries the same tag. The commits between two releases stay on GitLab. It refuses a tag that is not annotated, not named `release-<YYYY-MM-DD>` or not on `origin/main`, a tag that is already on GitHub, and a release whose files equal the last baseline; it never force-pushes. Change the GitHub repository only through this script: anything changed there directly blocks the next publish.

### Your own copy

The MIT license allows you to copy and change the generator, for example for another institute or another learning platform. In your copy:

- Point the Git remote `origin` at your repository. Every build records `origin` (without credentials) and the commit in `generator` of the course's `tutor.json`, so deliveries stay traceable to your copy.
- Keep the MIT license text and add your own copyright line for your changes.
- Replace the ITL design and the ITL logo in `docs/` with your own, or do not use the slide deck.
- Set the addresses of your repository in your `.env` (`AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API`, see *Local settings*), and change the maintainer-specific parts of `CLAUDE.md`. No file of the repository contains its address.
- To take over later improvements, add this repository as a second remote and merge its `main`:

  ```bash
  git remote add upstream <address of this repository>
  ```

## Local settings (`.env`)

Only needed for working on the repository itself (pushing, merge requests, rebuilding the slide deck), not for building tutors. Paths that belong to one machine live in a file `.env` in the repository folder. Git ignores it, so it never reaches the repository; [.env.example](.env.example) is its template.

1. Copy the template:

   ```bash
   cp .env.example .env
   ```

2. Set your own values in `.env`:

   | Entry | Content |
   |---|---|
   | `AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API` | HTTPS address of the GitLab repository (as in the invitation) and the API address of the project (`https://<host>/api/v4/projects/<id>`, the id is shown on the project page) |
   | `AI_TUTOR_GITLAB_TOKEN_FILE` | Path of a file that holds your GitLab access token for this repository (personal or project access token with the scopes `api` and `write_repository`). Put only the path here, never the token itself, and make the file readable for you alone (`chmod 600 <file>`) |
   | `AI_TUTOR_DESIGN_SKILL` | Optional: folder of the skill `itl-design-system`, for changes of the slide deck |
   | `AI_TUTOR_GITHUB_REPO`, `AI_TUTOR_GITHUB_TOKEN_FILE`, `AI_TUTOR_GITHUB_EMAIL` | Optional, for *Publishing a release to GitHub*: the mirror as `<owner>/<name>`, the path of a file with a fine-grained token that may write its contents (only that repository, "Contents: Read and write"), and the author address of the baselines (default `<owner>@users.noreply.github.com`) |
   | `AI_TUTOR_CHROME` | Optional: Chrome or Chromium for the PDF of the slide deck. Empty: the usual places (`/Applications/Google Chrome.app` on macOS, `google-chrome` or `chromium` on the path) |

   Write your home folder as `$HOME`, not `~`: the shell does not expand `~` inside quotes.

3. Check that Git ignores the file. The command prints `.gitignore:…  .env`; if it prints nothing, do not commit and add `.env` to `.gitignore`:

   ```bash
   git check-ignore -v .env
   ```

4. Load it in a shell before commands that need the token. The token is passed only in the command, never stored in `.git/config`:

   ```bash
   set -a; . ./.env; set +a
   git push "https://oauth2:$(cat "$AI_TUTOR_GITLAB_TOKEN_FILE")@${AI_TUTOR_GITLAB_URL#https://}" <branch>
   ```

   `python3 docs/build_docs.py` reads `AI_TUTOR_CHROME` from `.env` by itself. Claude Code takes the paths from `.env` as well (see `CLAUDE.md`).

## License

[MIT](LICENSE). The license covers the generator and the template, not the course materials that a built tutor contains.
