# Changelog

What changed in the generator, per release. A release is a tag `release-<YYYY-MM-DD>`; the public repository on GitHub holds one commit per release. The version of a tutor (`plugin_version` in a course's `tutor.json`) is counted per course and is not listed here.

A note "new tutor version" marks releases that change the tutor's instructions, the search or the texts the students see: build every course again with a new `--plugin-version` to hand them out.

## release-2026-12-18

New tutor version.

- New: Chat AI of the Academic Cloud as a fourth target (`chatai` in `targets` and a `chatai` object in `tutor.json`, opt-in): the build writes a persona file (JSON) from the same instructions, with the parts marked for a service without the search script, and an installation guide in German and English; the lecturer uploads the PDFs to a collection (Arcana) on the service.
- New: Gemini as a third target (`gemini` in `targets` of `tutor.json`, opt-in; the default stays ChatGPT and Claude): a Gemini skill ZIP and installation guide in German and English; its page extracts are bundled per document because of Gemini's limit of 100 files.
- The search recognizes numbered objects whose title follows the number without a mark or after a dash ("Aufgabe 3 Berechnen Sie …", "Exercise 2.3 – Limits") and reads their numbers whole ("Satz 4.1 Sei …" was read as Satz 4); references in running text at the start of a line are no longer taken for objects. English plurals in "-ues" share the stem of their singular (values, techniques, queues).
- The build now also runs the packed search script of every ZIP and compares the page text it reads with that of the build.
- The description of a Claude skill may have 1,024 characters, as the help of claude.ai names now (before: 200), so `course` and `author` are no longer limited to 68 characters together. The tutors themselves do not change.
- All installation guides point to the versions for the other assistants.
- Chat AI: README, slide decks and guide say that the PDFs lie in the collection under their `pdf_name`, as the tutor's instructions name them; the guide names the tools menu of the service.
- README and slide decks count and name the same eight steps from getting the repository to handing out the tutor, also for Chat AI; the example configuration is the same in README, `courses/example.json` and slide decks (shortened on the slide, translated in the German versions). Statements that differed from the code are corrected, among them two messages quoted in the troubleshooting slide, the tools the Chat AI persona switches on, what a trial run rewrites (the installation guides), when `toc_heading` is used and how objects such as definitions are recognized.
- README and slide decks are written for readers of the public repository: the address on GitHub, no account needed to build tutors, where to send errors and proposed changes.
- README: `dist/` keeps the files of earlier builds; hand out only the files the build has just named.
- New: this changelog and `CITATION.cff`.

## release-2026-12-16

New tutor version.

- The tutor is built for two assistants from one skill folder: a ChatGPT plugin and a Claude skill (key `targets` in `tutor.json`, default both).
- ZIP files and installation guides of both assistants are named alike: `<slug>-<version>-chatgpt.zip` and `-claude.zip`, `INSTALL-<slug>-chatgpt.md` and `-claude.md`. The guides name the ZIP file to download.
- The tutor's instructions name no assistant; texts for students and lecturers say what the tutor is instructed to do.
- The configuration is checked more strictly (`documents`, `icon`, headings, names without `"` and `\`, length limits of a Claude skill), with clear messages instead of Python error traces.
- `references/source-index.md` lists the documents in English, like the rest of that file.
- `search_notes.py`: help texts for all options; `--printed-page None` no longer finds unnumbered pages.
- `publish_github.py` stops when `origin/main` is not known locally; the rulesets that protect the public repository and how to withdraw a release are described in the README.
- README, `CLAUDE.md` and both slide decks agree with the code and with each other.

## release-2026-12-09

First release.

- Generator for document-bound course tutors: `build_tutor.py` builds a ChatGPT plugin from a template, a course configuration (`tutor.json`, kept with the course materials) and the course's PDFs.
- Courses with several documents; search over the pages with BM25, word stems for German and English, and a search measurement printed by every build.
- Instructions for the tutor that fit any subject and any kind of material.
- Texts for the students in German or English (`language`, else the language of the materials).
- README and a slide deck for lecturers in German and English.
- `publish_github.py` publishes a release as one commit to the public repository.
