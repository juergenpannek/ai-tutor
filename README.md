# AI-Tutor

*English · [Deutsch](README.de.md)*

<img src="docs/logos/ai-tutor-avatar.png" alt="Owl reading a book, the AI-Tutor logo" width="96" align="right">

A generator for document-bound course tutors: from the materials of any course (lecture notes, slide decks, exercise sheets, manuals: any PDF with text) it builds a tutor for ChatGPT (a plugin), for Claude (a skill) and, if you ask for it, for Gemini (a skill) and for Chat AI of the Academic Cloud (a persona that searches a collection of the PDFs on the service) that is instructed to answer the students' questions **only from these materials and to cite document, section and page**. It is instructed to add no examples, proofs or facts of its own, and to say so when the materials give no answer. Every student installs a private copy in the assistant they use, from a ZIP file per assistant (for Chat AI a JSON file and a collection of the PDFs that the lecturer sets up), which the lecturer distributes through the course's learning platform (Stud.IP, Moodle, …).

The repository holds no course materials, nothing extracted from them and no course data. Each course describes its tutor in a small configuration file, `tutor.json`, that lives **with the course materials**, wherever the lecturer keeps them: best in the course's own Git repository, but any folder works. The build reads it and the PDFs it names, writes the ZIP files (for Chat AI a JSON file) here into `dist/` and records in that file which version was built from which PDFs with which generator commit. So the course shows that its tutor comes from here, and every delivery can be traced there.

**Guide for lecturers:** a slide deck in the ITL design (16:9, 16 slides) that shows step by step how to create the tutor for another course and how the students set it up, in English ([docs/guide.html](docs/guide.html), [docs/guide.pdf](docs/guide.pdf)) and German ([docs/anleitung.html](docs/anleitung.html), [docs/anleitung.pdf](docs/anleitung.pdf)). In the browser the arrow keys, the space bar or the buttons bottom right move between the slides. `python3 docs/build_docs.py` builds all four files from `docs/src/guide.html`, `docs/src/anleitung.html` and the logos in `docs/logos/`.

## Quick start

Eight steps lead from the materials to the students; the sections named below give the details. The result of the build is one tutor file per assistant: a ZIP file, for Chat AI a JSON file.

1. **Get the repository.** It is public on GitHub at <https://github.com/juergenpannek/ai-tutor>. Building tutors needs no account and no invitation; to contribute changes, see *Contributing*. Clone it and install the requirements (see *Requirements*):

   ```bash
   git clone https://github.com/juergenpannek/ai-tutor.git
   ```

   ```bash
   cd ai-tutor && python3 -m pip install pypdf
   ```

2. **Check the materials.** Every PDF needs text; bookmarks and page labels help (see *Adding a course*, *What the build needs from a PDF*). For Chat AI, also upload the same PDFs to a collection on the service (see *Chat AI: the collection*).
3. **Create the course configuration.** Copy [courses/example.json](courses/example.json) as `tutor.json` next to your course materials and fill it in (see *Adding a course*).
4. **Trial run.** Builds and checks everything without changing the course configuration (see *Building a tutor*):

   ```bash
   python3 build_tutor.py <your-course>/tutor/tutor.json --dry-run
   ```

5. **Build the tutor.** The same command without `--dry-run` writes the tutor files into `dist/` (see *Building a tutor*):

   ```bash
   python3 build_tutor.py <your-course>/tutor/tutor.json
   ```

6. **Test in your own accounts.** Install each tutor file in your own account of that assistant, ask questions and compare the cited pages with the PDFs (see *Building a tutor*).
7. **Record the delivery.** Commit the changed `tutor.json` and tag it, or keep a copy of it with the files (see *Building a tutor*).
8. **Hand it out to the students.** Upload the tutor files and the installation guides to the learning platform (see *Building a tutor*). For Chat AI, also share the collection (see *Chat AI: the collection*).

For a new version of the materials, repeat steps 4 to 8.

## Contents

| Path | Content |
|---|---|
| `template/` | The tutor (one skill folder for all assistants, plus the ChatGPT plugin manifest) with placeholders such as `{{course}}`, `{{author}}` and `{{date}}`, including in file names (`skills/{{slug}}/`) |
| `template/plugin.de.json`, `plugin.en.json` | Manifest in German and English: name, version, descriptions, example prompts (the build takes the one of the course's language, see `language`) |
| `template/assets/icon.svg` | Default icon, the owl of the project avatar (a course can bring its own one) |
| `template/skills/{{slug}}/SKILL.md` | The tutor's instructions (German): the approved materials are the only source, answers cite document, section and page, and the tutor is instructed to give no examples, proofs, solutions or interpretations of its own; its texts fit any subject. They also cover exercises, gaps, contradictions between documents and questions about the exam |
| `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | Display name and default prompt for ChatGPT, German and English |
| `template/skill-description/chatgpt.txt`, `claude.txt`, `gemini.txt`, `layout-*.txt` | The `description` in the skill's frontmatter, one text per assistant: Claude and Gemini allow 1,024 characters at most, which the build checks; the one for Claude is short, as it was written for an earlier limit of 200. `layout-pages.txt` and `layout-bundled.txt` hold the two sentences of the instructions that describe the page extracts: one file per page (ChatGPT, Claude) or bundled per document (Gemini) |
| `template/skills/{{slug}}/scripts/search_notes.py` | Offline search over the page extracts, used by the tutor (see *How the tutor finds things*) |
| `template/INSTALL-chatgpt.de.md`, `INSTALL-chatgpt.en.md` | Installation guide for the students in ChatGPT, German and English, rendered next to the ZIP; it names the ZIP file to download (placeholder `{{zip_name}}`) |
| `template/INSTALL-claude.de.md`, `INSTALL-claude.en.md` | Installation guide for the students in Claude, German and English, rendered next to the Claude ZIP; it names the ZIP file to download (placeholder `{{zip_name}}`) |
| `template/INSTALL-gemini.de.md`, `INSTALL-gemini.en.md` | Installation guide for the students in Gemini, German and English, rendered next to the Gemini ZIP; it names the ZIP file to download (placeholder `{{zip_name}}`) |
| `template/INSTALL-chatai.de.md`, `INSTALL-chatai.en.md` | Installation guide for the students in Chat AI, German and English, rendered next to the persona file; it names the file to download (placeholder `{{zip_name}}`, here the JSON file) and the collection (`{{chatai_arcana}}`) |
| `template/chatai-persona.de.json`, `chatai-persona.en.json` | Subtitle and greeting the students see in the Chat AI persona, German and English (the build takes the one of the course's language); the instructions of the persona come from the same `SKILL.md`, with the parts marked there for Chat AI |
| `courses/example.json` | Example of a course configuration (the real ones live with the course materials) |
| `build_tutor.py` | Builds a tutor from a course configuration and the PDFs |
| `publish_github.py` | Publishes a release baseline to the public GitHub repository (for maintainers), see *Publishing a release to GitHub* |
| `docs/` | Slide deck for lecturers in English (`guide.html`, `guide.pdf`) and German (`anleitung.html`, `anleitung.pdf`), built from `src/` by `build_docs.py`; the ITL logo and the project avatar (`logos/ai-tutor-avatar.svg`, `.png`) |
| `README.md`, `README.de.md` | This guide in English and German |
| `CLAUDE.md` | Rules for working on the repository with Claude Code (the maintainers' instructions) |
| `LICENSE` | MIT license |
| `tests/` | Unit tests of search, build and publishing on made-up data: `python3 -m unittest discover tests` (own tests for a particular course are recommended, see *Developing and adapting*) |
| `.env.example` | Template for `.env`: local settings that only people who maintain the repository need. Copy it to `.env` (gitignored) and set your own values, see *Local settings*; not needed for building tutors |
| `CHANGELOG.md`, `CITATION.cff` | What changed per release, and how to cite the generator (GitHub shows it as "Cite this repository") |
| `build/`, `dist/` | Build output: in `build/` the rendered plugin, the rendered Claude and Gemini skills and the instructions for Chat AI (`build/<slug>/chatai/system-prompt.md`), in `dist/` one ZIP file (for Chat AI the persona, a JSON file) and one installation guide per assistant (gitignored, as they contain the course materials) |

## Requirements

- Git, to get the repository and its updates. A downloaded ZIP file of the repository works too, but only a build in a Git clone records the generator commit (`generator`) in the course configuration
- Python 3.9 or newer
- `pdftotext` from poppler: on macOS `brew install poppler`, on Debian or Ubuntu `sudo apt install poppler-utils`; on Windows the simplest way is WSL with the Linux commands
- pypdf (`python3 -m pip install pypdf`)
- for testing a tutor: an account of each assistant you deliver for (see `targets`): for ChatGPT one in which the "Plugin Creator" is available, for Claude one at claude.ai (any plan, including Free) with "Code execution and file creation" switched on (Claude may show these labels in your language), for Gemini one of a person aged 18 or over with the "Skills" page (whether free accounts and work or school accounts have it may depend on the account), for Chat AI an Academic Cloud account of a university that offers it (<https://chat-ai.academiccloud.de>)
- only for the PDF of the slide deck: Chrome or Chromium

## Adding a course

This section covers steps 2 and 3 of the *Quick start*: checking the materials and creating the course configuration.

Create a `tutor.json` next to your course materials, for example by copying [courses/example.json](courses/example.json). Any folder works, for example a folder `tutor/` in the course repository; all paths in the file are relative to it. If the materials are in a Git repository, add a short `README.md` next to the file that points here, so that others see where the tutor comes from.

**Rights to the materials:** the ZIP files contain the complete PDFs, and every student uploads them into their own ChatGPT, Claude or Gemini account. For Chat AI the lecturer uploads the PDFs to a collection on the service (see *Chat AI: the collection*); if it is "publicly readable", it is readable for every signed-in user of the service, not only for the course. Include only materials that you may pass on in this way and that you hand out to the students anyway.

```json
{
  "slug": "vorlesungx-tutor",
  "course": "VorlesungX",
  "display_name": "VorlesungX Tutor",
  "author": "Jane Doe",
  "documents": [
    {"id": "notes", "title": "Lecture notes", "pdf_name": "vorlesungx-notes.pdf", "path": "../notes/vorlesungx.pdf"},
    {"id": "slides", "title": "Slides", "pdf_name": "vorlesungx-slides.pdf", "path": "../slides/all.pdf"},
    {"id": "exercises", "title": "Exercise sheets with solutions", "pdf_name": "vorlesungx-exercises.pdf", "path": "../exercises/all.pdf"}
  ],
  "check_query": "TermX",
  "targets": ["chatgpt", "claude"],
  "plugin_version": "0.1.0",
  "source": null
}
```

Required: `slug`, `course`, `display_name`, `author`, `plugin_version` and `documents` (or, for a single PDF, `pdf_name`); all other keys are optional.

| Key | Meaning |
|---|---|
| `slug` | Name of the plugin and the skill (at most 64 characters for Claude): lowercase words joined by hyphens. If `claude` is a target, avoid "claude" and "anthropic" in it: the build warns, as Agent Skills reserve these words in skill names |
| `course`, `display_name`, `author` | Used in the instructions, the manifest and the installation guide; one line each, without `"` and `\` (typographic quotes, a colon or `#` are fine) |
| `documents` | A non-empty list of the approved materials: `id` (lowercase words joined by hyphens, used in `--pdf` and by the tutor), `title` (how the tutor names it), `pdf_name` (file name of the PDF in the ZIP, `assets/<pdf_name>`, and the name it must have in the Chat AI collection), `path` (optional: where the built PDF lies, relative to the configuration file). A course with one PDF may give a top-level `"pdf_name": "<file>.pdf"` instead of `documents`: the document then has the id `notes`, the title "Lecture notes" and no `path`, so pass the PDF with `--pdf <file>` or `TUTOR_PDF`; for a path or a title of your own use `documents` with one entry. Both together stop the build |
| `check_query` | Optional: a term (text) that has to be found after the build (smoke test) |
| `targets` | Optional: the assistants to build for, a list out of `chatgpt` (plugin ZIP), `claude` (skill ZIP), `gemini` (skill ZIP) and `chatai` (persona file for Chat AI, no ZIP); default `["chatgpt", "claude"]`: Gemini and Chat AI are opt-in, for example `"targets": ["chatgpt", "claude", "gemini"]`. If `gemini` is a target, the build stops when the slug is not lower-case letters, digits and hyphens up to 64 characters, when the Gemini description is longer than 1,024 characters, or when the skill would have more than 100 files, exceed 100 MB or contain a file of a type Gemini does not accept. If `claude` is a target, the build stops when the slug is longer than 64 characters or the Claude description, rendered with course and author, is longer than 1,024 characters |
| `chatai` | Required if `chatai` is a target; otherwise not used for the build, but still checked: an object with `arcana` (the collection the lecturer has set up, `<owner>/<name>`, owner = user name of the person who created it), optional `model` (default `qwen3-30b-a3b-instruct-2507`) and `model_name` (the name the students see, default `Qwen 3 30B A3B Instruct 2507`). Example: `"targets": ["chatgpt", "claude", "chatai"], "chatai": {"arcana": "jdoe/vorlesungx"}` |
| `toc_heading`, `index_heading` | Optional (text). `toc_heading`: the exact first line of the table of contents page; the contents are then copied literally into `source-index.md`. It is used only if the page labels of the PDF number the front matter in roman numerals. `index_heading`: the first line (running head) of the pages of the subject index; from the first such page on, pages count as navigation |
| `language` | Optional: `de` or `en`, the language of the texts the students see (description and example prompts in ChatGPT, installation guides, subtitle and greeting of the Chat AI persona). Without it the build takes the language of the materials and says which one. The tutor's instructions stay German; it answers in the language of the question |
| `icon` | Optional: path of an SVG file relative to the configuration file |
| `plugin_version`, `source`, `generator` | Version record, written by the build: tutor version (`plugin_version` must be present from the start, e.g. `0.1.0`; the build then updates it); per document date, page count and SHA-256 of the PDF of the last build; repository, commit and whether `build_tutor.py` or `template/` had uncommitted changes (including new files not yet committed) |

**What the build needs from a PDF**, and what it does without:

- **Text.** A scanned PDF stops the build with a hint to run OCR first (`ocrmypdf --language deu+eng in.pdf out.pdf`). Single pages without text (figures, blank pages) are reported. A PDF that cannot be read, or a missing `pypdf`, stops the build with a clear message.
- **Bookmarks** give every page its section; LaTeX (`hyperref`), Word and PowerPoint export them. Without bookmarks the sections are derived from numbered page headings ("4.2 Stability"); slide decks get the slide title of every page as its heading. Head and foot lines that recur on many pages are ignored for this.
- **Page labels** give the printed page numbers (LaTeX: `\frontmatter`/`\mainmatter` with `hyperref`). Without them the build reads the numbers from head and foot lines ("Seite 12", "Folie 12", "12 / 40", a number alone at the bottom); a number only counts if its offset to the PDF page is confirmed by neighbouring pages, so restarting numbering is followed and formulas are not mistaken for page numbers. Pages without a confirmed number are marked unnumbered and cited by their PDF page. Printed numbers that occur twice are reported; the tutor is instructed to cite the PDF page as well then.
- **Objects** such as definitions, theorems, examples, exercises ("Aufgabe 3", "Exercise 2.3") and solutions are recognized at the start of a line, numbered or not, in English and German, when the title follows in parentheses or after a colon or full stop, or when nothing else stands on the line ("Definition 2.12 (Stability)", "Exercise 2.3: …", "Lösung"). With a number, the title may also follow directly or after a dash, if it starts with a capital letter ("Aufgabe 3 Berechnen Sie …", "Exercise 2.3 – Limits"); a reference in running text that happens to start a line ("Theorem 4.1 and Lemma 3.2 show …") is not taken for an object.
- **Two-column pages** are a known limit: `pdftotext -layout` interleaves the columns, which weakens phrase matching and the page heading, not the word search.
- Front and back matter (contents, lists, bibliography, glossary, index, in English or German) count as navigation and rank lower in the search. The build knows them from bookmarks or numbered headings with such a title, from roman page labels, from `index_heading`, or because a page looks like a listing (lines ending in page numbers).

## Building a tutor

This section covers steps 4 to 8 of the *Quick start*; steps 2 and 3 are in *Adding a course*, step 1 in the *Quick start*.

4. **Trial run.** Produce the PDFs in the version that is released to the students, and update this repository (`git pull`). Then run the build here with `--dry-run` and the path of your course's `tutor.json`:

   ```bash
   python3 build_tutor.py <your-course>/tutor/tutor.json --dry-run
   ```

   It builds and checks everything but leaves the version record in the course configuration unchanged; the tutor files in `dist/` carry `-dry-run-` in their names. The installation guides keep their names and then name these trial files: the build of step 5 writes them anew. Read the warnings: pages without text, duplicate page numbers and a weak search are signs that the PDF needs bookmarks, page labels or OCR. Go on when no warning about the search appears and you understand every other warning.
5. **Build the tutor.** Run the build without `--dry-run`:

   ```bash
   python3 build_tutor.py <your-course>/tutor/tutor.json
   ```

   The PDFs are taken from the `path` of each document. `--pdf <id>=<file>` (one document: `--pdf <file>`) overrides it, e.g. for a PDF elsewhere; a single document without `path` also takes the environment variable `TUTOR_PDF`. More options:
   - `--date DD.MM.YYYY` sets the version date of all documents (default: the creation date of each PDF, or today if it has none).
   - `--plugin-version X.Y.Z` sets the version of the tutor (`plugin_version`), the same for all assistants. Default: the next patch version if a PDF differs from the last build or a document was added or removed, otherwise the current one (also for the first build). Pass it when only the template changed, so that the students can tell the versions apart.
   - `--dry-run` builds and checks, but leaves the version record in the course configuration unchanged.

   The script
   - renders `template/` into `build/<slug>/<slug>/` and, for Claude and Gemini, the skills into `build/<slug>/claude.ai/<slug>/` and `build/<slug>/gemini.skill/`, for Chat AI the instructions into `build/<slug>/chatai/system-prompt.md`, with the German or English texts for the students (`language`, else the language of the materials);
   - extracts every page with `pdftotext -layout`, reads page labels and bookmarks with pypdf and finds section and heading of every page;
   - writes the page extracts (`references/<id>/pdf-NNN.md`, for Gemini bundled as `references/<id>.md`), `corpus.json` (documents with sections and hashes; printed page, role, section and heading of every page) and `source-index.md` (sections, table of contents and page map per document);
   - writes one tutor file and one installation guide per target in `targets` into `dist/`. All ZIP files hold the same instructions, the same search and the same page text; only the `description` in the frontmatter differs and, for Gemini, the two sentences of the instructions that describe where the page extracts lie. The ChatGPT and Claude ZIPs keep one page extract per page; as Gemini allows at most 100 files per skill, the Gemini skill bundles the page extracts per document, so that their number does not grow with the number of pages. Each installation guide names the file the students download. With `--dry-run` the names of the tutor files carry `-dry-run-` after the version; the guides keep their names.

     | Assistant | Tutor file | Contents | Guide |
     |---|---|---|---|
     | ChatGPT | `dist/<slug>-<version>-chatgpt.zip` (`<slug>-<version>-dry-run-chatgpt.zip`) | the ChatGPT plugin | `dist/INSTALL-<slug>-chatgpt.md` |
     | Claude | `dist/<slug>-<version>-claude.zip` (`<slug>-<version>-dry-run-claude.zip`) | the Claude skill, the folder `<slug>/` as its root with `SKILL.md`, `scripts/search_notes.py`, `references/` and `assets/<pdf>`, without `plugin.json`, `openai.yaml` and icon | `dist/INSTALL-<slug>-claude.md` |
     | Gemini, only if `gemini` is a target | `dist/<slug>-<version>-gemini.zip` (`<slug>-<version>-dry-run-gemini.zip`) | the Gemini skill, with `SKILL.md`, `scripts/`, `references/` and `assets/<pdf>` directly in the ZIP's root, no folder around them, without `plugin.json`, `agents/` and icon | `dist/INSTALL-<slug>-gemini.md` |
     | Chat AI, only if `chatai` is a target | `dist/<slug>-<version>-chatai.json` (`<slug>-<version>-dry-run-chatai.json`) | the persona: the same instructions in the variant for a service without the search script, which searches the collection and cites file and page as the collection names them; the model, the temperature, and the tools: Arcana Tools and the browser storage on, all others (web search among them) off | `dist/INSTALL-<slug>-chatai.md` |

     For Chat AI there is no ZIP and there are no PDFs, as the lecturer uploads the PDFs to the collection. The build still reads the PDFs, measures the search of the other targets and records the version.
   - checks every ZIP: every page extract is in it, every PDF matches its hash, the packed search script reads the same page text from the unpacked ZIP as the build; checks that the search finds `check_query`; for Chat AI it checks the persona file (its keys, the collection, the list of documents in the instructions) and that the instructions name neither the search script nor the skill's folders;
   - **measures the search** with queries generated from the materials themselves and warns for every kind of query (with at least 10 queries) that misses its threshold: titles of objects and sections (70 % among the first three hits), the same titles reworded as a student would ask, as a question, in the plural or with a word left out (60 %), numbers such as "Definition 2.12" or "Abschnitt 4.2" (70 %), the entries of the documents' own subject index, chosen by the author and therefore an independent check (50 %), and three rare words of a page, a check of the text extraction (90 %). If none of the first four kinds has enough queries, it says so: test the tutor by hand then;
   - updates `plugin_version`, `source` and `generator` in the course configuration (warning if `build_tutor.py` or `template/` have uncommitted changes, because the recorded commit would not describe the build).

   Afterwards `dist/` holds the tutor file and its installation guide for each assistant.
6. **Test in your own accounts.** Test each tutor file (for Chat AI the persona file, with the collection set up): install it in your own account of that assistant as described in its installation guide, ask a question and compare the cited page with the PDF.
7. **Record the delivery.** Keep the record of the delivery with the course:
   - **Course materials in Git:** commit the changed `tutor.json` and tag that commit (an annotated tag such as `Baseline-Tutor-<YYYY-MM-DD>`; message: tutor version, generator commit, and file name, size and SHA-256 of each ZIP or JSON file). Never move or delete such a tag.
   - **Without Git:** keep a copy of the `tutor.json` of the build together with the delivered ZIP and JSON files, so that you can later tell which PDFs and which generator version a file came from.
8. **Hand it out to the students.** Upload each ZIP file (for Chat AI the JSON file) and its installation guide to your course's learning platform (for example Stud.IP or Moodle), so that every student takes the one for the assistant they use, and tell them to install the new version. Their private copies are not updated automatically. Hand out only the files the build has just named: `dist/` keeps the files of earlier builds (see *Known limits*).

   The tutor files and the build folder stay here, gitignored. They contain your materials: delete them (`rm -rf build dist`) once the files are handed out; the record kept in step 7 still tells which PDFs and which generator version they came from.

## Chat AI: the collection

Chat AI of the Academic Cloud (GWDG, <https://chat-ai.academiccloud.de>) is offered by many universities. It cannot run code, so the tutor's own search script does not run there: the materials lie in an "Arcana", a collection of documents on the service that the model searches with the tool "Arcana Tools". A collection is addressed as `<owner>/<name>`. The settings are handed out as a persona, a JSON file. As a lecturer, you add this to the steps of the *Quick start*:

- **With step 2 (check the materials):** sign in at Chat AI with your Academic Cloud account. Create an Arcana (see the GWDG documentation "Arcana" at docs.ai.gwdg.de; section "Arcanas" in the sidebar) and upload the same PDFs the tutor is built from, each under its `pdf_name` from `tutor.json`: the instructions name the documents by these file names. Wait until they are indexed.
- **With step 3 (create the course configuration):** enter `<owner>/<name>` as `arcana` under `chatai` in `tutor.json` (see the table above) and add `chatai` to `targets`.
- **With step 6 (test):** import the persona in your own account, switch on Arcana Tools with the collection, ask questions and compare the cited page with the PDF.
- **With step 8 (hand it out):** share the collection: with single members by user name or e-mail, or as "publicly readable". Publicly readable means readable for every signed-in user of the service, not only for your course: a matter of the rights to the materials, decide with care. Hand out the JSON file and the installation guide on the learning platform.

After new materials, replace the PDFs in the collection **and** repeat steps 4 to 8, so that the version record fits.

## How the tutor finds things

`search_notes.py` runs offline in the sandbox of the student's assistant, ChatGPT, Claude or Gemini (Python standard library only; not in Chat AI, see *Known limits*):

- `docs`, `toc [--doc ID]`: documents and their sections;
- `search --query TEXT [--doc ID] [--limit N]`: `N` hits (1 to 20, default 6), pages ranked with BM25. Words are matched in their stem form: English and German plurals and endings (Strömungen/Strömung, matrices/matrix), umlaut plurals and spellings (Zustände/Zustaende/Zustand). A word the materials never contain is split into known words or matched as their beginning (Bernoulligleichung finds Bernoulli-Gleichung). Filler words such as "what is" or "erkläre … definiert" are dropped, words typed in capitals (AND, OR, IT) are kept. Pages on which an object with the term in its title begins, on which a section about it starts, or whose heading (slide title) names it rank first; a number in the query ("Definition 2.12", "Aufgabe 3", "Abschnitt 4.2") leads to that object or section; navigation pages rank lower. Every hit gives document, printed page, section path, heading and the objects of the page;
- `page [--doc ID] (--pdf-page N | --printed-page P) [--context K]`: a page, with `K` pages before and after it (0 to 3, default 0).

The search and the build were reviewed independently (17 November 2026) and tested on twelve different materials: English and German lecture notes with and without bookmarks and page labels (up to 647 pages), slide decks, a manual, exercise sheets with solutions, a course of three exercise decks and a scanned PDF (stops with the OCR hint). Every kind of generated query reaches its threshold on all of them; reworded titles are among the first three hits for 93 to 100 %. On English lecture notes of 204 pages the first hit is the defining page for 99 % of the definition titles, also as a question or in the plural (before: 73, 57 and 52 %), and 88 % of the entries of the notes' own subject index are among the first three hits.

## Known limits

- **Four assistants.** The generator builds for ChatGPT (plugin), Claude (skill), Gemini (skill) and Chat AI (persona with a collection); there is no version for other assistants. ChatGPT needs an account in which the "Plugin Creator" is available. Claude needs claude.ai (all plans, including Free) with "Code execution and file creation" switched on, and the upload under "Plugins > Add > Upload plugin" (in the newer layout the switch is called "Create and edit files" and the upload is under "Customize > Skills", see the installation guide); in Team and Enterprise organizations an administrator can switch uploads off. Gemini needs an account with the "Skills" page (Gemini web app, Mac app or mobile app; the user must be 18 or over) and the upload of the ZIP file there; Google does not state whether free accounts and work or school accounts have skills, so that may depend on the account. Chat AI needs an Academic Cloud account of an institution that takes part, so students of others cannot use it. Labels in the interface may differ from those in the installation guides.
- **Limits for Chat AI.** There is no search of the tutor's own: the quality depends on the service's search in the collection, and the search measurement of the build says nothing about it. The page numbers come from the service. A link with settings is limited by the service to about 8,000 characters, which is why a persona file is used. The open-weight models run in the GWDG data centre and differ in how closely they follow instructions. Conversations are stored in the student's browser, not in the account.
- **Limits for Gemini.** At most 100 files and 100 MB per skill, a name of lower-case letters, digits and hyphens up to 64 characters, a description of at most 1,024 characters; one skill per upload. The build checks all of these and stops (see `targets`). Scripts in a skill cannot access the internet; the search is offline anyway.
- **Limits for Claude.** A skill name of at most 64 characters and a description of at most 1,024; the build checks both and stops (see `targets`). For the largest ZIP file it accepts, the help names no figure: test the ZIP file with your own materials. Agent Skills reserve the words "claude" and "anthropic" in skill names; the build warns if the slug contains one.
- **Old files in `dist/`.** The build writes into `dist/` without emptying it: after a build with fewer `targets`, another version or another course, the ZIPs and guides of earlier builds are still there. Hand out only the files the build has just named, or delete `dist/` before a delivery build.
- **Private copies.** Every student installs a copy of their own; new versions are not delivered automatically.
- **Languages.** The search knows German and English (word stems, filler words, objects such as "Definition" or "Aufgabe"); materials in other languages are matched by plain words only. The tutor's instructions are German, the texts the students see are German or English (`language`); the tutor answers in the language of the question.
- **Text extraction.** Scanned PDFs need OCR first. Pages that are only figures have no text and cannot be found by the search. Formulas, tables and figures come out of `pdftotext` imperfectly, and the tutor is told to check them in the PDF (in Chat AI: to name this limit and to point to the page in the original). On two-column pages the columns get interleaved (see *What the build needs from a PDF* above).
- **Mistakes.** The tutor can be wrong; students are told to check every answer against the cited page.

## Developing and adapting

### What to change where

| Goal | File | Applies to |
|---|---|---|
| How the tutor reads, cites and answers, and its limits | `template/skills/{{slug}}/SKILL.md` (German) | all courses |
| Description and example prompts shown in ChatGPT | `template/plugin.de.json`, `template/plugin.en.json` | all courses of that language |
| The `description` in the skill's frontmatter, per assistant (Claude and Gemini: at most 1,024 characters), and the sentences of the instructions on the page extracts | `template/skill-description/chatgpt.txt`, `claude.txt`, `gemini.txt`; `layout-pages.txt`, `layout-bundled.txt` | all courses |
| The parts of the instructions that differ for Chat AI | the marked parts in `template/skills/{{slug}}/SKILL.md` | all courses |
| Subtitle and greeting of the Chat AI persona | `template/chatai-persona.de.json`, `template/chatai-persona.en.json` | all courses of that language |
| Default prompt of the skill in ChatGPT | `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | all courses of that language |
| Installation guide for the students | `template/INSTALL-chatgpt.de.md`, `template/INSTALL-chatgpt.en.md` (ChatGPT), `template/INSTALL-claude.de.md`, `template/INSTALL-claude.en.md` (Claude), `template/INSTALL-gemini.de.md`, `template/INSTALL-gemini.en.md` (Gemini), `template/INSTALL-chatai.de.md`, `template/INSTALL-chatai.en.md` (Chat AI) | all courses of that language |
| Language of these texts | `language` in the course's `tutor.json` | one course |
| Icon | `template/assets/icon.svg`; for one course `icon` in its `tutor.json` | all courses or one |
| Name, author, documents, smoke test, assistants (`targets`), collection and model for Chat AI (`chatai`) | the course's `tutor.json` | one course |
| Reading the PDFs, sections, page numbers, search measurement | `build_tutor.py` | all courses |
| The search the tutor runs | `template/skills/{{slug}}/scripts/search_notes.py` | all courses, all assistants |
| Guide for lecturers | `docs/src/guide.html` (English) and `docs/src/anleitung.html` (German), then `python3 docs/build_docs.py` | – |
| This guide | `README.md` (English) and `README.de.md` (German) | – |

Placeholders in the template are written as `{{name}}`, also in file names; available are `slug`, `course`, `display_name`, `author`, `date` (newest document), `page_count` (all documents), `documents` (Markdown list of the documents with version and pages, in German as in the instructions), `document_count`, `plugin_version`, `language` (`de` or `en`); only in `SKILL.md`, filled by the build, `skill_description` (the description for each assistant, from `template/skill-description/`), `references_layout` and `references_hint` (the sentences on the page extracts, from `template/skill-description/layout-*.txt`); in the installation guides only, also `zip_name` (file name of that assistant's tutor file: the ZIP, for Chat AI the JSON file); `chatai_arcana` (the collection `<owner>/<name>`) and `chatai_model_name` (filled for every template, empty unless `chatai` is configured; used in the Chat AI texts). An unknown placeholder stops the build; a new one needs a value in `build_tutor.py` (the dictionary `values` in `main`). Text files (`.md .json .yaml .py .svg .txt`) are rendered, other files are copied.

**Marked parts of the instructions:** in `SKILL.md`, the lines between `<!-- only: skill -->` and `<!-- end -->` go only into the plugin and the skills, the lines between `<!-- only: chatai -->` and `<!-- end -->` only into the Chat AI persona; everything else is shared. The marker lines themselves are removed, and blocks cannot be nested. A unit test holds a checksum of the instructions of the skills: it fails when their text changes, so that a change made for Chat AI does not alter them by accident; after an intended change, update the checksum in `tests/test_build.py`.

**Language variants:** a template file named `<name>.de.<ext>` or `<name>.en.<ext>` is used only for courses of that language and is renamed to `<name>.<ext>`; files without a language part are used for all courses. Change both variants together; a unit test checks that every variant exists in both languages. Another language needs a variant of every such file and its code in `LANGUAGES` in `build_tutor.py`, and courses must then set it with `language`, as the build recognizes only German and English in the materials; the search knows only German and English, too.

A course can set only the keys of its `tutor.json`; the instructions are the same for all courses. If a course needs something of its own, send the wish to the maintainers (see *Contributing*): a new configuration key is better than a second template.

### Rules

- Nothing in the template, the code, the tests or the documentation may be specific to one course, one subject or one kind of material; examples use the made-up course VorlesungX.
- No course materials and nothing extracted from them (page extracts, `corpus.json`, `source-index.md`) go into the repository, not even into tests.
- `search_notes.py` runs in the students' ChatGPT, Claude and Gemini sandboxes (not in Chat AI): Python standard library only, and it must keep reading the `corpus.json` of older builds.
- All assistants share one skill folder; Chat AI is the exception only in form: no ZIP, but a persona file made from the same `SKILL.md`, whose marked parts differ for Chat AI; never a second copy of the instructions, and the SKILL.md rendered for the three skill targets stays unchanged when only those parts change. Anything that differs by assistant belongs in `template/skill-description/` and in the installation guides, not in a second copy of the instructions. Work that concerns only one assistant must not change the contents of the ZIPs of the others. The limits of Claude (name 64, description 1,024 characters) and Gemini (name 64, description 1,024 characters, 100 files, 100 MB) are checked by the build.
- The tutor's instructions are German; the texts the students see, the README and the slide deck exist in German and English and are changed together; code and commit messages are English. Texts say what the tutor is instructed to do, never that it cannot do otherwise.
- Do not assume a particular folder structure, Git or learning platform: Git and Stud.IP are recommendations and examples. Course configurations, local paths (`.env`) and the address of the maintainers' working repository never go into tracked files.
- Use `--dry-run` for tests with a PDF that is not released. Baselines (delivery tags of a course, `release-*` tags) are never moved or deleted; publish to the public repository only when the maintainers ask for it.
- `course`, `display_name` and `author` stay one line without `"` and `\`, as the build writes them into JSON and YAML files.

### Testing a change

1. Run the unit tests: `python3 -m unittest discover tests`.
2. Build several different materials with `--dry-run`, with configurations and PDFs kept outside the repository: English and German lecture notes with and without bookmarks and page labels, a long script of several hundred pages, slide decks, a manual with restarting page numbers, exercise sheets with solutions as several documents of one course, and a scanned PDF (must stop with the OCR hint). Compare the search measurement with the previous version: no kind of query may miss its threshold, and every new warning needs a reason. If the output should not change at all, build the previous commit in a temporary folder (`git archive`) and compare the two `build/` folders.
3. Delete `build/` and `dist/` afterwards: they contain other people's materials.
4. After a change of `template/`, rebuild every course with a new `--plugin-version`, so that the students can tell the versions apart.

**Tests:** the unit tests in `tests/` check search and build on small made-up data that belong to no course, so that the repository needs no course materials. They do not show how well the tutor works for a particular course. It is a good idea, though not required, to write your own tests for your course, for example a list of terms, definitions and pages the tutor should find in your materials, and to keep them with the materials, not here. Without them, the search measurement and `check_query` of the build (see *Building a tutor*) and the questions in your own account give a first check.

### Contributing

The public repository on GitHub receives releases only, one commit per release (see *Publishing a release to GitHub*); issues and pull requests there are not looked after. Send errors, wishes and proposed changes to the maintainers (ITL, TU Braunschweig); what is taken over arrives in the public repository with the next release.

For maintainers: open an issue, work in a branch `<issue number>-<short-name>` from `main` and finish with a merge request; `main` is protected. Commit `build_tutor.py` and `template/` before you build a tutor for delivery: the build records the generator commit in the course's `tutor.json` and warns if there are uncommitted changes. For pushing with an access token see *Local settings*.

### Publishing a release to GitHub

This section is for maintainers only. The maintainers work in a separate repository (GitLab) and publish selected states from there to the public GitHub repository, without the history between them:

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

The script makes one commit on `main` of the GitHub repository with exactly the files of the tag; its only parent is the tip of `main` there, which is the previous baseline as long as nobody has changed the mirror, and it carries the same tag. The commits between two releases stay on GitLab. It refuses a tag that is not annotated, not named `release-<YYYY-MM-DD>` or not on `origin/main` (it also stops if `origin/main` is not known locally: fetch `main` first), a tag that is already on GitHub, and a release whose files equal the last baseline; it never force-pushes. Change the GitHub repository only through this script: a commit made there directly would become the parent of the next baseline and stay in the public history.

**Protecting the mirror:** a public mirror should have two rulesets without exceptions (Settings → Rules → Rulesets): the default branch cannot be deleted or force-pushed, and tags `release-*` cannot be deleted, force-pushed or moved. The script still works, as every baseline follows the previous one and every release is a new tag. To withdraw a published release, lift both rulesets, replace the release (for a mirror whose old commits must not stay reachable: delete the GitHub repository, create it again and publish anew) and set the rulesets again.

### Your own copy

The MIT license allows you to copy and change the generator, for example for another institute or another learning platform. In your copy:

- Point the Git remote `origin` at your repository. Every build without `--dry-run` records `origin` (without credentials) and the commit in `generator` of the course's `tutor.json`, so deliveries stay traceable to your copy.
- Keep the MIT license text and add your own copyright line for your changes.
- Replace the ITL design and the ITL logo in `docs/` with your own, or do not use the slide deck.
- Set the addresses of your repository in your `.env` (`AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API`, see *Local settings*), and change the maintainer-specific parts of `CLAUDE.md`. Apart from the public address in `README.md`, `README.de.md` and `CITATION.cff` (`repository-code`), no file of the repository contains a repository address; replace it by yours in all three.
- To take over later improvements, add this repository as a second remote and merge its `main`:

  ```bash
  git remote add upstream https://github.com/juergenpannek/ai-tutor.git
  ```

## Local settings (`.env`)

Only for people who maintain the repository (pushing, merge requests, releases, rebuilding the slide deck); never needed for building tutors. Paths that belong to one machine live in a file `.env` in the repository folder. Git ignores it, so it never reaches the repository; [.env.example](.env.example) is its template.

1. Copy the template:

   ```bash
   cp .env.example .env
   ```

2. Set your own values in `.env`:

   | Entry | Content |
   |---|---|
   | `AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API` | HTTPS address of the GitLab repository and the API address of the project (`https://<host>/api/v4/projects/<id>`, the id is shown on the project page) |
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
