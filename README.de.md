# AI-Tutor

*[English](README.md) · Deutsch*

<img src="docs/logos/ai-tutor-avatar.png" alt="Eule, die ein Buch liest, das Logo des AI-Tutors" width="96" align="right">

Ein Generator für dokumentgebundene Kurs-Tutoren: Aus den Unterlagen einer beliebigen Lehrveranstaltung (Skript, Foliensätze, Übungsblätter, Handbücher: jedes PDF mit Text) baut er einen Tutor für ChatGPT (ein Plugin) und für Claude (einen Skill), der angewiesen ist, die Fragen der Studierenden **nur aus diesen Unterlagen zu beantworten und Dokument, Abschnitt und Seite zu nennen**. Er ist angewiesen, keine eigenen Beispiele, Beweise oder Fakten zu ergänzen und es zu sagen, wenn die Unterlagen keine Antwort geben. Jede und jeder Studierende installiert eine private Kopie im genutzten Assistenten, aus einer ZIP-Datei je Assistent, die die Lehrenden über die Lernplattform des Kurses verteilen (Stud.IP, Moodle, …).

Das Repository enthält keine Kursunterlagen, nichts daraus Extrahiertes und keine Kursdaten. Jeder Kurs beschreibt seinen Tutor in einer kleinen Konfigurationsdatei, `tutor.json`, die **bei den Kursunterlagen** liegt, wo immer die Lehrenden sie aufbewahren: am besten im Git-Repository des Kurses, aber jeder Ordner geht. Der Build liest sie und die darin genannten PDFs, schreibt die ZIP-Dateien hier nach `dist/` und hält in der Datei fest, welche Version aus welchen PDFs mit welchem Generator-Commit gebaut wurde. So zeigt der Kurs, dass sein Tutor von hier stammt, und jede Auslieferung lässt sich dort nachvollziehen.

**Anleitung für Lehrende:** ein Foliensatz im ITL-Design (16:9, 16 Folien), der Schritt für Schritt zeigt, wie ihr den Tutor für einen weiteren Kurs erstellt und wie die Studierenden ihn einrichten, auf Deutsch ([docs/anleitung.html](docs/anleitung.html), [docs/anleitung.pdf](docs/anleitung.pdf)) und Englisch ([docs/guide.html](docs/guide.html), [docs/guide.pdf](docs/guide.pdf)). Im Browser blättern Pfeiltasten, Leertaste oder die Knöpfe unten rechts. `python3 docs/build_docs.py` baut alle vier Dateien aus `docs/src/anleitung.html`, `docs/src/guide.html` und dem Logo in `docs/logos/`.

## Schnellstart

1. **Zugang bekommen.** Das Repository ist privat: Fragt die Maintainer (ITL, TU Braunschweig) nach einer Einladung. Die Rolle *Reporter* reicht, um Tutoren zu bauen; um Änderungen beizutragen, braucht ihr *Developer* (siehe *Weiterentwickeln und anpassen*).
2. **Klonen und Voraussetzungen installieren** (siehe *Voraussetzungen*):

   ```bash
   git clone <adresse des repositorys>
   ```

   Die Adresse kommt mit der Einladung.

   ```bash
   cd ai-tutor && python3 -m pip install pypdf
   ```

3. **Den Kurs beschreiben:** [courses/example.json](courses/example.json) als `tutor.json` neben eure Kursunterlagen kopieren und ausfüllen (das Beispiel unten ist übersetzt, die Datei ist englisch; siehe *Einen Kurs hinzufügen*).
4. **Ausprobieren, ohne etwas zu verändern:**

   ```bash
   python3 build_tutor.py <euer-kurs>/tutor/tutor.json --dry-run
   ```

   Lest die Warnungen, baut dann richtig, testet jede ZIP-Datei, jede im eigenen Konto des Assistenten, und verteilt sie (siehe *Einen Tutor bauen*).

## Inhalt

| Pfad | Inhalt |
|---|---|
| `template/` | Der Tutor (ein Skill-Ordner für beide Assistenten, dazu das ChatGPT-Plugin-Manifest) mit Platzhaltern wie `{{course}}`, `{{author}}` und `{{date}}`, auch in Dateinamen (`skills/{{slug}}/`) |
| `template/plugin.de.json`, `plugin.en.json` | Manifest auf Deutsch und Englisch: Name, Version, Beschreibungen, Beispiel-Prompts (der Build nimmt das in der Sprache des Kurses, siehe `language`) |
| `template/assets/icon.svg` | Standard-Icon, die Eule des Projekt-Avatars (ein Kurs kann ein eigenes mitbringen) |
| `template/skills/{{slug}}/SKILL.md` | Die Anweisungen des Tutors (deutsch): Die freigegebenen Unterlagen sind die einzige Quelle, Antworten nennen Dokument, Abschnitt und Seite, und der Tutor ist angewiesen, keine eigenen Beispiele, Beweise, Lösungen oder Deutungen zu liefern; die Texte passen zu jedem Fach. Sie behandeln auch Übungsaufgaben, Lücken, Widersprüche zwischen Dokumenten und Fragen zur Prüfung |
| `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | Anzeigename und Standard-Prompt für ChatGPT, deutsch und englisch |
| `template/skill-description/chatgpt.txt`, `claude.txt` | Die `description` im Frontmatter des Skills, ein Text je Assistent: Der für Claude ist kürzer, weil claude.ai höchstens 200 Zeichen erlaubt |
| `template/skills/{{slug}}/scripts/search_notes.py` | Offline-Suche über die Seitenauszüge, die der Tutor nutzt (siehe *Wie der Tutor sucht*) |
| `template/INSTALL-chatgpt.de.md`, `INSTALL-chatgpt.en.md` | Installationsanleitung für die Studierenden in ChatGPT, deutsch und englisch, wird neben die ZIP-Datei geschrieben; sie nennt die herunterzuladende ZIP-Datei (Platzhalter `{{zip_name}}`) |
| `template/INSTALL-claude.de.md`, `INSTALL-claude.en.md` | Installationsanleitung für die Studierenden in Claude, deutsch und englisch, wird neben die Claude-ZIP-Datei geschrieben; sie nennt die herunterzuladende ZIP-Datei (Platzhalter `{{zip_name}}`) |
| `courses/example.json` | Beispiel einer Kurskonfiguration (die echten liegen bei den Kursunterlagen) |
| `build_tutor.py` | Baut einen Tutor aus einer Kurskonfiguration und den PDFs |
| `publish_github.py` | Veröffentlicht eine Release-Baseline in einem GitHub-Spiegel, siehe *Ein Release auf GitHub veröffentlichen* |
| `docs/` | Foliensatz für Lehrende auf Deutsch (`anleitung.html`, `anleitung.pdf`) und Englisch (`guide.html`, `guide.pdf`), von `build_docs.py` aus `src/` gebaut; das ITL-Logo und der Projekt-Avatar (`logos/ai-tutor-avatar.svg`, `.png`) |
| `README.md`, `README.de.md` | Diese Anleitung auf Englisch und Deutsch |
| `CLAUDE.md` | Regeln für die Arbeit am Repository mit Claude Code (Anweisungen der Maintainer) |
| `LICENSE` | MIT-Lizenz |
| `tests/` | Unit-Tests von Suche, Build und Veröffentlichung an erfundenen Daten: `python3 -m unittest discover tests` (eigene Tests für einen Kurs sind empfohlen, siehe *Weiterentwickeln und anpassen*) |
| `.env.example` | Vorlage für `.env`: lokale Pfade für die Arbeit am Repository, etwa die Datei mit dem GitLab-Token. Nach `.env` kopieren (von Git ignoriert) und eigene Pfade eintragen, siehe *Lokale Einstellungen*; zum Bauen von Tutoren nicht nötig |
| `build/`, `dist/` | Ergebnis des Builds: in `build/` das gerenderte Plugin und der gerenderte Claude-Skill, in `dist/` je Assistent eine ZIP-Datei und eine Installationsanleitung (von Git ignoriert, weil sie die Kursunterlagen enthalten) |

## Voraussetzungen

- Python 3.9 oder neuer
- `pdftotext` aus poppler: unter macOS `brew install poppler`, unter Debian oder Ubuntu `sudo apt install poppler-utils`; unter Windows am einfachsten WSL mit den Linux-Befehlen
- pypdf (`python3 -m pip install pypdf`)
- zum Testen eines Tutors: ein Konto jedes Assistenten, für den ihr ausliefert (siehe `targets`): für ChatGPT eines, in dem der „Plugin Creator“ verfügbar ist, für Claude eines bei claude.ai (jeder Tarif, auch Free) mit eingeschaltetem „Code execution and file creation“ (Claude zeigt die Bezeichnungen möglicherweise in eurer Sprache)
- nur für das PDF des Foliensatzes: Chrome oder Chromium

## Einen Kurs hinzufügen

Legt eine `tutor.json` neben eure Kursunterlagen, zum Beispiel als Kopie von [courses/example.json](courses/example.json). Jeder Ordner geht, etwa ein Ordner `tutor/` im Kurs-Repository; alle Pfade in der Datei sind relativ zu ihr. Liegen die Unterlagen in einem Git-Repository, legt neben die Datei eine kurze `README.md`, die hierher verweist, damit andere sehen, woher der Tutor stammt.

**Rechte an den Unterlagen:** Die ZIP-Dateien enthalten die vollständigen PDFs, und jede und jeder Studierende lädt sie in das eigene ChatGPT- oder Claude-Konto hoch. Nehmt nur Unterlagen, die ihr so weitergeben dürft und die ihr den Studierenden ohnehin gebt.

```json
{
  "slug": "vorlesungx-tutor",
  "course": "VorlesungX",
  "display_name": "VorlesungX Tutor",
  "author": "Erika Mustermann",
  "documents": [
    {"id": "skript", "title": "Skript", "pdf_name": "vorlesungx.pdf", "path": "../skript/vorlesungx.pdf"},
    {"id": "folien", "title": "Folien aller Einheiten", "pdf_name": "vorlesungx-folien.pdf", "path": "../folien/alle-einheiten.pdf"},
    {"id": "uebungen", "title": "Übungsblätter mit Lösungen", "pdf_name": "vorlesungx-uebungen.pdf", "path": "../uebungen/alle-blaetter.pdf"}
  ],
  "check_query": "BegriffX",
  "targets": ["chatgpt", "claude"],
  "plugin_version": "0.1.0",
  "source": null
}
```

Pflicht: `slug`, `course`, `display_name`, `author`, `plugin_version` und `documents`; alle anderen Schlüssel sind optional.

| Schlüssel | Bedeutung |
|---|---|
| `slug` | Name von Plugin und Skill (für Claude höchstens 64 Zeichen): Wörter in Kleinbuchstaben, mit Bindestrichen verbunden. Ist `claude` ein Ziel, solltet ihr „claude“ und „anthropic“ darin vermeiden: Der Build warnt, weil Agent Skills diese Wörter in Skill-Namen reservieren (für Uploads nach claude.ai nicht geprüft) |
| `course`, `display_name`, `author` | Stehen in den Anweisungen, im Manifest und in der Installationsanleitung; je eine Zeile, ohne `"` und `\` (typografische Anführungszeichen, ein Doppelpunkt oder `#` sind erlaubt) |
| `documents` | Eine nicht leere Liste der freigegebenen Unterlagen: `id` (Wörter in Kleinbuchstaben mit Bindestrichen, genutzt in `--pdf` und vom Tutor), `title` (so nennt der Tutor das Dokument), `pdf_name` (Dateiname in der ZIP-Datei, `assets/<pdf_name>`), `path` (optional: wo das gebaute PDF liegt, relativ zur Konfigurationsdatei). Ein Kurs mit einem PDF kann statt `documents` ein `"pdf_name": "<datei>.pdf"` auf oberster Ebene angeben; beides zusammen bricht den Build ab |
| `check_query` | Optional: ein Begriff (Text), der nach dem Build gefunden werden muss (Selbsttest) |
| `targets` | Optional: die Assistenten, für die gebaut wird, eine Liste aus `chatgpt` (Plugin-ZIP) und `claude` (Skill-ZIP); Standard beide. Ist `claude` ein Ziel, bricht der Build ab, wenn der Slug länger als 64 Zeichen oder die mit Kurs und Autor gerenderte Claude-Beschreibung länger als 200 ist (der feste Text braucht 132, Kurs und Autor dürfen zusammen also höchstens 68 haben) |
| `toc_heading`, `index_heading` | Optional (Text): Notlösung für PDFs ohne Lesezeichen: erste Zeile der Inhaltsverzeichnis-Seite (wörtlich in `source-index.md` übernommen) und Kopfzeile des Stichwortverzeichnisses (ab dort zählen Seiten als Navigation) |
| `language` | Optional: `de` oder `en`, die Sprache der Texte, die die Studierenden sehen (Beschreibung und Beispiel-Prompts in ChatGPT, Installationsanleitungen). Ohne den Schlüssel nimmt der Build die Sprache der Unterlagen und gibt aus, welche. Die Anweisungen des Tutors bleiben deutsch; er antwortet in der Sprache der Frage |
| `icon` | Optional: Pfad einer SVG-Datei, relativ zur Konfigurationsdatei |
| `plugin_version`, `source`, `generator` | Versionsvermerk, vom Build geschrieben: Version des Tutors (`plugin_version` muss von Anfang an vorhanden sein, z. B. `0.1.0`; der Build aktualisiert sie dann); je Dokument Datum, Seitenzahl und SHA-256 des PDFs beim letzten Build; Repository, Commit und ob `build_tutor.py` oder `template/` nicht committete Änderungen hatten (auch neue, noch nicht committete Dateien) |

**Was der Build von einem PDF braucht**, und was er ohne macht:

- **Text.** Ein gescanntes PDF stoppt den Build mit dem Hinweis, zuerst OCR laufen zu lassen (`ocrmypdf --language deu+eng in.pdf out.pdf`). Einzelne Seiten ohne Text (Abbildungen, leere Seiten) werden gemeldet. Ein PDF, das sich nicht lesen lässt, oder ein fehlendes `pypdf` stoppt den Build mit einer klaren Meldung.
- **Lesezeichen** geben jeder Seite ihren Abschnitt; LaTeX (`hyperref`), Word und PowerPoint exportieren sie. Ohne Lesezeichen werden die Abschnitte aus nummerierten Seitenüberschriften abgeleitet („4.2 Stabilität“); Foliensätze bekommen den Folientitel jeder Seite als Überschrift. Kopf- und Fußzeilen, die auf vielen Seiten wiederkehren, werden dabei ignoriert.
- **Seitenbezeichnungen** liefern die gedruckten Seitenzahlen (LaTeX: `\frontmatter`/`\mainmatter` mit `hyperref`). Ohne sie liest der Build die Zahlen aus Kopf- und Fußzeilen („Seite 12“, „Folie 12“, „12 / 40“, eine Zahl allein unten auf der Seite); eine Zahl zählt nur, wenn Nachbarseiten ihren Abstand zur PDF-Seite bestätigen. So wird neu beginnende Nummerierung erkannt, und Formeln werden nicht für Seitenzahlen gehalten. Seiten ohne bestätigte Zahl gelten als unnummeriert und werden mit ihrer PDF-Seite zitiert. Doppelt vorkommende gedruckte Seitenzahlen werden gemeldet; der Tutor nennt dann zusätzlich die PDF-Seite.
- **Objekte** wie Definitionen, Sätze, Beispiele, Aufgaben („Aufgabe 3“, „Exercise 2.3“) und Lösungen werden am Zeilenanfang erkannt, nummeriert oder nicht, auf Deutsch und Englisch.
- **Zweispaltige Seiten** sind eine bekannte Grenze: `pdftotext -layout` verschränkt die Spalten. Das schwächt die Phrasensuche und die Seitenüberschrift, nicht die Wortsuche.
- Vor- und Nachspann (Inhaltsverzeichnis, Verzeichnisse, Literatur, Glossar, Stichwortverzeichnis, deutsch oder englisch) zählen als Navigation und stehen in der Suche weiter hinten.

## Einen Tutor bauen

1. Die PDFs in der Version erzeugen, die die Studierenden bekommen, und dieses Repository aktualisieren (`git pull`).
2. Den Build hier starten, mit dem Pfad der `tutor.json` eures Kurses:

   ```bash
   python3 build_tutor.py <euer-kurs>/tutor/tutor.json
   ```

   Die PDFs kommen aus dem `path` jedes Dokuments. `--pdf <id>=<datei>` (bei einem Dokument: `--pdf <datei>`) überschreibt ihn, etwa für ein PDF an anderer Stelle; ein einzelnes Dokument ohne `path` nimmt auch die Umgebungsvariable `TUTOR_PDF`. Weitere Optionen:
   - `--date TT.MM.JJJJ` setzt das Versionsdatum aller Dokumente (Standard: das Erstellungsdatum jedes PDFs).
   - `--plugin-version X.Y.Z` setzt die Version des Tutors (`plugin_version`), für beide Assistenten gleich. Standard: die nächste Patch-Version, wenn sich ein PDF seit dem letzten Build geändert hat oder ein Dokument entfallen ist, sonst die bisherige (auch beim ersten Build). Gebt sie an, wenn sich nur die Vorlage geändert hat, damit die Studierenden die Versionen unterscheiden können.
   - `--dry-run` baut und prüft alles, lässt aber den Versionsvermerk in der Kurskonfiguration unverändert.

   Der Build
   - rendert `template/` nach `build/<slug>/<slug>/` und, für Claude, den Skill nach `build/<slug>/claude.ai/<slug>/`, mit den deutschen oder englischen Texten für die Studierenden (`language`, sonst die Sprache der Unterlagen);
   - liest jede Seite mit `pdftotext -layout` aus, liest Seitenbezeichnungen und Lesezeichen mit pypdf und bestimmt Abschnitt und Überschrift jeder Seite;
   - schreibt die Seitenauszüge (`references/<id>/pdf-NNN.md`), `corpus.json` (Dokumente mit Abschnitten und Prüfsummen; gedruckte Seite, Rolle, Abschnitt und Überschrift jeder Seite) und `source-index.md` (Abschnitte, Inhaltsverzeichnis und Seitenübersicht je Dokument);
   - schreibt für jedes Ziel in `targets`: `dist/<slug>-<version>-chatgpt.zip` (ChatGPT-Plugin) mit `dist/INSTALL-<slug>-chatgpt.md` und `dist/<slug>-<version>-claude.zip` (Claude-Skill, der Ordner `<slug>/` als Wurzel mit `SKILL.md`, `scripts/search_notes.py`, `references/` und `assets/<pdf>`, ohne `plugin.json`, `openai.yaml` und Icon) mit `dist/INSTALL-<slug>-claude.md`. Jede Installationsanleitung nennt die ZIP-Datei, die die Studierenden herunterladen. Beide enthalten dieselben Anweisungen, dieselbe Suche und dieselben Seitenauszüge; nur die `description` im Frontmatter unterscheidet sich. Mit `--dry-run` heißen sie `<slug>-<version>-dry-run-chatgpt.zip` und `<slug>-<version>-dry-run-claude.zip`. Der Build prüft jede ZIP-Datei: Jeder Seitenauszug ist darin, jedes PDF passt zu seiner Prüfsumme, und die Suche findet `check_query`;
   - **misst die Suche** mit Anfragen, die aus den Unterlagen selbst erzeugt werden, und warnt für jede Art von Anfrage (mit mindestens 10 Anfragen), die ihre Schwelle verfehlt: Titel von Objekten und Abschnitten (70 % unter den ersten drei Treffern), dieselben Titel so umformuliert, wie Studierende fragen würden, als Frage, im Plural oder mit einem fehlenden Wort (60 %), Nummern wie „Definition 2.12“ oder „Abschnitt 4.2“ (70 %), die Einträge des Stichwortverzeichnisses der Unterlagen, vom Autor gewählt und daher eine unabhängige Prüfung (50 %), und drei seltene Wörter einer Seite, eine Prüfung der Textextraktion (90 %). Hat keine Art genug Anfragen, sagt der Build es: Dann den Tutor von Hand testen;
   - aktualisiert `plugin_version`, `source` und `generator` in der Kurskonfiguration (mit Warnung, wenn `build_tutor.py` oder `template/` nicht committete Änderungen haben, denn dann beschreibt der festgehaltene Commit den Build nicht).

   Lest die Warnungen: Seiten ohne Text, doppelte Seitenzahlen und eine schwache Suche zeigen, dass das PDF Lesezeichen, Seitenbezeichnungen oder OCR braucht.
3. Jede ZIP-Datei testen: im eigenen Konto des jeweiligen Assistenten installieren, wie dessen Installationsanleitung beschreibt, eine Frage stellen und die genannte Seite mit dem PDF vergleichen.
4. Die Auslieferung beim Kurs festhalten:
   - **Kursunterlagen in Git:** die geänderte `tutor.json` committen und diesen Commit taggen (ein annotiertes Tag wie `Baseline-Tutor-<JJJJ-MM-TT>`; Nachricht: Version des Tutors, Generator-Commit sowie Dateiname, Größe und SHA-256 jeder ZIP-Datei). Ein solches Tag wird nie verschoben oder gelöscht.
   - **Ohne Git:** eine Kopie der `tutor.json` des Builds zusammen mit den ausgelieferten ZIP-Dateien aufbewahren, damit sich später sagen lässt, aus welchen PDFs und mit welcher Generator-Version eine Datei stammt.

   Die ZIP-Dateien und der Build-Ordner bleiben hier, von Git ignoriert. Sie enthalten eure Unterlagen: Löscht sie (`rm -rf build dist`), sobald die ZIP-Dateien verteilt sind; der Vermerk aus diesem Schritt zeigt weiter, aus welchen PDFs und mit welcher Generator-Version sie stammt.
5. Jede ZIP-Datei und ihre Installationsanleitung auf die Lernplattform des Kurses hochladen (zum Beispiel Stud.IP oder Moodle), damit jede und jeder die für den genutzten Assistenten nimmt, und den Studierenden sagen, dass sie die neue Version installieren sollen. Ihre privaten Kopien werden nicht automatisch aktualisiert.

## Wie der Tutor sucht

`search_notes.py` läuft offline in der Sandbox des Assistenten der Studierenden, ChatGPT oder Claude (nur Python-Standardbibliothek):

- `docs`, `toc [--doc ID]`: Dokumente und ihre Abschnitte;
- `search --query TEXT [--doc ID] [--limit N]`: `N` Treffer (1 bis 20, Standard 6), Seiten, nach BM25 geordnet. Wörter werden in ihrer Stammform verglichen: englische und deutsche Plurale und Endungen (Strömungen/Strömung, matrices/matrix), Umlaut-Plurale und Schreibweisen (Zustände/Zustaende/Zustand). Ein Wort, das in den Unterlagen nicht vorkommt, wird in bekannte Wörter zerlegt oder als deren Anfang gesucht (Bernoulligleichung findet Bernoulli-Gleichung). Füllwörter wie „what is“ oder „erkläre … definiert“ entfallen, in Großbuchstaben getippte Wörter (AND, OR, IT) bleiben. Seiten, auf denen ein Objekt mit dem Begriff im Titel beginnt, ein Abschnitt dazu beginnt oder deren Überschrift (Folientitel) ihn nennt, stehen vorn; eine Nummer in der Anfrage („Definition 2.12“, „Aufgabe 3“, „Abschnitt 4.2“) führt zu diesem Objekt oder Abschnitt; Navigationsseiten stehen weiter hinten. Jeder Treffer nennt Dokument, gedruckte Seite, Abschnittspfad, Überschrift und die Objekte der Seite;
- `page [--doc ID] (--pdf-page N | --printed-page P) [--context K]`: eine Seite mit ihren Nachbarseiten.

Suche und Build wurden unabhängig geprüft (17.11.2026) und an zwölf verschiedenen Unterlagen getestet: deutsche und englische Skripte mit und ohne Lesezeichen und Seitenbezeichnungen (bis 647 Seiten), Foliensätze, ein Handbuch, Übungsblätter mit Lösungen, ein Kurs aus drei Übungsfoliensätzen und ein gescanntes PDF (stoppt mit dem OCR-Hinweis). Jede Art erzeugter Anfragen erreicht bei allen ihre Schwelle; umformulierte Titel stehen zu 93 bis 100 % unter den ersten drei Treffern. Bei einem englischen Skript mit 204 Seiten ist der erste Treffer für 99 % der Definitionstitel die definierende Seite, auch als Frage oder im Plural (vorher: 73, 57 und 52 %), und 88 % der Einträge des eigenen Stichwortverzeichnisses stehen unter den ersten drei Treffern.

## Bekannte Grenzen

- **Zwei Assistenten.** Der Generator baut für ChatGPT (Plugin) und Claude (Skill); eine Fassung für andere Assistenten gibt es nicht. ChatGPT braucht ein Konto, in dem der „Plugin Creator“ verfügbar ist. Claude braucht claude.ai (alle Tarife, auch Free) mit eingeschaltetem „Code execution and file creation“ und den Upload unter „Plugins > Add > Upload plugin“ (in der neueren Oberfläche heißt der Schalter „Create and edit files“ und der Upload liegt unter „Customize > Skills“, siehe Installationsanleitung); in Team- und Enterprise-Organisationen können Administratoren Uploads abschalten.
- **Claude noch nicht geprüft.** Der Claude-Skill ist noch nicht in einem echten Claude-Konto getestet: Die Größengrenze für einen Upload ist nicht dokumentiert, es ist also offen, ob die ZIP-Datei mit allen PDFs eines großen Kurses angenommen wird, und offen, ob Claude eine PDF-Seite ansehen kann, um Formeln zu lesen. Testet sie, bevor ihr sie verteilt, und sagt in eurem Kurs, mit welchem Assistenten es ausprobiert wurde.
- **Längengrenzen für Claude.** Der Skill-Name hat höchstens 64 Zeichen, die Beschreibung höchstens 200; der Build prüft beides und bricht ab (siehe `targets`). Agent Skills reservieren die Wörter „claude“ und „anthropic“ in Skill-Namen; der Build warnt, wenn der Slug eines enthält (für Uploads nach claude.ai nicht geprüft).
- **Private Kopien.** Jede und jeder Studierende installiert eine eigene Kopie; neue Versionen kommen nicht automatisch an.
- **Sprachen.** Die Suche kennt Deutsch und Englisch (Wortstämme, Füllwörter, Objekte wie „Definition“ oder „Aufgabe“); Unterlagen in anderen Sprachen werden nur über die einfachen Wörter gefunden. Die Anweisungen des Tutors sind deutsch, die Texte für die Studierenden deutsch oder englisch (`language`); der Tutor antwortet in der Sprache der Frage.
- **Textextraktion.** Gescannte PDFs brauchen zuerst OCR. Seiten, die nur aus Abbildungen bestehen, haben keinen Text und werden von der Suche nicht gefunden. Formeln, Tabellen und Abbildungen kommen aus `pdftotext` unvollkommen heraus, und der Tutor ist angewiesen, sie im PDF zu prüfen. Auf zweispaltigen Seiten werden die Spalten verschränkt (siehe oben *Was der Build von einem PDF braucht*).
- **Fehler.** Der Tutor kann sich irren; die Studierenden sollen jede Antwort an der genannten Seite prüfen.

## Weiterentwickeln und anpassen

### Was ändert man wo

| Ziel | Datei | Gilt für |
|---|---|---|
| Wie der Tutor liest, zitiert und antwortet, und seine Grenzen | `template/skills/{{slug}}/SKILL.md` (deutsch) | alle Kurse |
| Beschreibung und Beispiel-Prompts in ChatGPT | `template/plugin.de.json`, `template/plugin.en.json` | alle Kurse dieser Sprache |
| Die `description` im Frontmatter des Skills, je Assistent (Claude: höchstens 200 Zeichen) | `template/skill-description/chatgpt.txt`, `claude.txt` | alle Kurse |
| Standard-Prompt des Skills in ChatGPT | `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | alle Kurse dieser Sprache |
| Installationsanleitung für die Studierenden | `template/INSTALL-chatgpt.de.md`, `template/INSTALL-chatgpt.en.md` (ChatGPT), `template/INSTALL-claude.de.md`, `template/INSTALL-claude.en.md` (Claude) | alle Kurse dieser Sprache |
| Sprache dieser Texte | `language` in der `tutor.json` des Kurses | ein Kurs |
| Icon | `template/assets/icon.svg`; für einen Kurs `icon` in dessen `tutor.json` | alle Kurse oder einer |
| Name, Autor, Dokumente, Selbsttest, Assistenten (`targets`) | die `tutor.json` des Kurses | ein Kurs |
| Auslesen der PDFs, Abschnitte, Seitenzahlen, Suchmessung | `build_tutor.py` | alle Kurse |
| Die Suche des Tutors | `template/skills/{{slug}}/scripts/search_notes.py` | alle Kurse, beide Assistenten |
| Anleitung für Lehrende | `docs/src/anleitung.html` (deutsch) und `docs/src/guide.html` (englisch), dann `python3 docs/build_docs.py` | – |
| Diese Anleitung | `README.de.md` (deutsch) und `README.md` (englisch) | – |

Platzhalter in der Vorlage werden als `{{name}}` geschrieben, auch in Dateinamen; verfügbar sind `slug`, `course`, `display_name`, `author`, `date` (neuestes Dokument), `page_count` (alle Dokumente), `documents` (Markdown-Liste der Dokumente mit Version und Seiten), `document_count`, `plugin_version`, `skill_description` (die Beschreibung je Assistent, aus `template/skill-description/`, vom Build eingesetzt) und `language` (`de` oder `en`); nur in den Installationsanleitungen außerdem `zip_name` (Dateiname der ZIP-Datei des jeweiligen Assistenten). Ein unbekannter Platzhalter bricht den Build ab; ein neuer braucht einen Wert in `build_tutor.py` (das Dictionary `values` in `main`). Textdateien (`.md .json .yaml .py .svg .txt`) werden gerendert, andere Dateien kopiert.

**Sprachvarianten:** Eine Vorlagendatei namens `<name>.de.<ext>` oder `<name>.en.<ext>` wird nur für Kurse dieser Sprache genutzt und in `<name>.<ext>` umbenannt; Dateien ohne Sprachteil gelten für alle Kurse. Ändert beide Varianten zusammen; ein Unit-Test prüft, dass jede Variante in beiden Sprachen existiert. Eine weitere Sprache braucht eine Variante jeder solchen Datei und ihr Kürzel in `LANGUAGES` in `build_tutor.py`; die Suche kennt allerdings nur Deutsch und Englisch.

Ein Kurs kann nur die Schlüssel seiner `tutor.json` setzen; die Anweisungen sind für alle Kurse gleich. Braucht ein Kurs etwas Eigenes, legt ein Issue an: Ein neuer Konfigurationsschlüssel ist besser als eine zweite Vorlage.

### Regeln

- Nichts in Vorlage, Code, Tests oder Dokumentation darf auf einen Kurs, ein Fach oder eine Art von Unterlagen zugeschnitten sein; Beispiele nutzen den erfundenen Kurs VorlesungX.
- Keine Kursunterlagen und nichts daraus Extrahiertes (Seitenauszüge, `corpus.json`, `source-index.md`) kommen ins Repository, auch nicht in Tests.
- `search_notes.py` läuft in den ChatGPT- und Claude-Sandboxes der Studierenden: nur Python-Standardbibliothek, und es muss die `corpus.json` älterer Builds weiter lesen können.
- Beide Assistenten teilen sich einen Skill-Ordner. Was je Assistent verschieden ist, gehört nach `template/skill-description/` und in die Installationsanleitungen, nicht in eine zweite Kopie der Anweisungen. Arbeit, die nur Claude betrifft, darf den Inhalt der ChatGPT-ZIP-Datei nicht verändern. Die Grenzen von Claude (Name 64, Beschreibung 200 Zeichen) prüft der Build.
- Die Anweisungen des Tutors sind deutsch; die Texte für die Studierenden, die README und der Foliensatz liegen auf Deutsch und Englisch vor und werden zusammen geändert; Code und Commit-Nachrichten sind englisch. Texte sagen, wozu der Tutor angewiesen ist, nie, dass er nicht anders kann.
- Keine bestimmte Ordnerstruktur, kein Git und keine bestimmte Lernplattform voraussetzen: Git und Stud.IP sind Empfehlungen und Beispiele. Kurskonfigurationen, lokale Pfade (`.env`) und die Adresse des Repositorys kommen nie in versionierte Dateien.
- Für Tests mit einem PDF, das nicht freigegeben ist, `--dry-run` nutzen. Baselines (Auslieferungs-Tags eines Kurses, `release-*`-Tags) werden nie verschoben oder gelöscht; auf den Spiegel nur veröffentlichen, wenn die Maintainer es verlangen.
- `course`, `display_name` und `author` bleiben eine Zeile ohne `"` und `\`, weil der Build sie in JSON- und YAML-Dateien schreibt.

### Eine Änderung testen

1. Die Unit-Tests laufen lassen: `python3 -m unittest discover tests`.
2. Mehrere verschiedene Unterlagen mit `--dry-run` bauen, mit Konfigurationen und PDFs außerhalb des Repositorys: deutsche und englische Skripte mit und ohne Lesezeichen und Seitenbezeichnungen, ein langes Skript mit mehreren hundert Seiten, Foliensätze, ein Handbuch mit neu beginnender Seitennummerierung, Übungsblätter mit Lösungen als mehrere Dokumente eines Kurses und ein gescanntes PDF (muss mit dem OCR-Hinweis stoppen). Die Suchmessung mit der vorigen Version vergleichen: Keine Art von Anfrage darf ihre Schwelle verfehlen, und jede neue Warnung braucht eine Begründung. Soll sich das Ergebnis gar nicht ändern, den vorigen Commit in einem temporären Ordner bauen (`git archive`) und die beiden `build/`-Ordner vergleichen.
3. Danach `build/` und `dist/` löschen: Sie enthalten Unterlagen anderer.
4. Nach einer Änderung von `template/` jeden Kurs mit neuer `--plugin-version` bauen, damit die Studierenden die Versionen unterscheiden können.

**Tests:** Die Unit-Tests in `tests/` prüfen Suche und Build an kleinen erfundenen Daten, die zu keinem Kurs gehören, damit das Repository keine Kursunterlagen braucht. Sie zeigen nicht, wie gut der Tutor für einen bestimmten Kurs funktioniert. Es ist sinnvoll, aber keine Pflicht, eigene Tests für den eigenen Kurs zu schreiben, zum Beispiel eine Liste von Begriffen, Definitionen und Seiten, die der Tutor in euren Unterlagen finden soll, und sie bei den Unterlagen abzulegen, nicht hier. Ohne sie geben die Suchmessung und `check_query` des Builds (siehe *Einen Tutor bauen*) und die Fragen im eigenen Konto eine erste Prüfung.

### Mitarbeiten

Legt ein Issue an, arbeitet in einem Branch `<issue-nummer>-<kurzname>` von `main` und schließt mit einem Merge Request ab. `main` ist geschützt: Nur Maintainer pushen und mergen dort, Developer ändern es über Merge Requests. Committet `build_tutor.py` und `template/`, bevor ihr einen Tutor zur Auslieferung baut: Der Build hält den Generator-Commit in der `tutor.json` des Kurses fest und warnt bei nicht committeten Änderungen. Zum Pushen mit einem Access Token siehe *Lokale Einstellungen*.

### Ein Release auf GitHub veröffentlichen

GitLab ist das Haupt-Repository. Ausgewählte Stände lassen sich in einem GitHub-Spiegel veröffentlichen, ohne die Historie dazwischen:

1. Das Release auf GitLab markieren: ein annotiertes Tag `release-<JJJJ-MM-TT>` auf einem Commit von `main`, nach GitLab gepusht.

   ```bash
   git tag -a release-2026-12-09 -m "Release 2026-12-09: <was sich geändert hat>"
   ```

2. `AI_TUTOR_GITHUB_REPO`, `AI_TUTOR_GITHUB_TOKEN_FILE` und, wenn gewünscht, `AI_TUTOR_GITHUB_EMAIL` in `.env` setzen (siehe *Lokale Einstellungen*).
3. Probieren, dann veröffentlichen:

   ```bash
   python3 publish_github.py release-2026-12-09 --dry-run
   ```

   ```bash
   python3 publish_github.py release-2026-12-09
   ```

`publish_github.py` macht auf `main` des GitHub-Repositorys genau einen Commit mit den Dateien des Tags; sein einziger Vorgänger ist die vorige Baseline dort, und er bekommt dasselbe Tag. Die Commits zwischen zwei Releases bleiben auf GitLab. Es lehnt ein Tag ab, das nicht annotiert ist, nicht `release-<JJJJ-MM-TT>` heißt oder nicht auf `origin/main` liegt (sie stoppt auch, wenn `origin/main` lokal nicht bekannt ist: zuerst `main` holen), ein Tag, das schon auf GitHub ist, und ein Release, dessen Dateien gleich der letzten Baseline sind; es pusht nie mit Gewalt. Ändert das GitHub-Repository nur über dieses Script: Alles, was dort direkt geändert wird, blockiert die nächste Veröffentlichung.

**Den Spiegel schützen:** Ein öffentlicher Spiegel sollte zwei Regeln ohne Ausnahmen haben (Settings → Rules → Rulesets): Der Standard-Branch lässt sich weder löschen noch per Force-Push überschreiben, und Tags `release-*` lassen sich weder löschen noch per Force-Push überschreiben oder verschieben. Das Script funktioniert weiter, weil jede Baseline an die vorige anschließt und jedes Release ein neues Tag ist. Um ein veröffentlichtes Release zurückzuziehen, beide Regeln aufheben, das Release ersetzen (sollen alte Commits nicht abrufbar bleiben: das GitHub-Repository löschen, neu anlegen und neu veröffentlichen) und die Regeln wieder setzen.

### Eine eigene Kopie

Die MIT-Lizenz erlaubt, den Generator zu kopieren und zu ändern, etwa für ein anderes Institut oder eine andere Lernplattform. In eurer Kopie:

- Das Git-Remote `origin` auf euer Repository zeigen lassen. Jeder Build hält `origin` (ohne Zugangsdaten) und den Commit unter `generator` in der `tutor.json` des Kurses fest, so bleiben Auslieferungen eurer Kopie zuordenbar.
- Den Text der MIT-Lizenz behalten und für eure Änderungen eine eigene Copyright-Zeile ergänzen.
- ITL-Design und ITL-Logo in `docs/` durch eigene ersetzen oder den Foliensatz nicht nutzen.
- Die Adressen eures Repositorys in eure `.env` eintragen (`AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API`, siehe *Lokale Einstellungen*) und die auf die Maintainer zugeschnittenen Teile von `CLAUDE.md` anpassen. Keine Datei des Repositorys enthält seine Adresse.
- Um spätere Verbesserungen zu übernehmen, dieses Repository als zweites Remote hinzufügen und dessen `main` mergen:

  ```bash
  git remote add upstream <adresse dieses repositorys>
  ```

## Lokale Einstellungen (`.env`)

Nur für die Arbeit am Repository selbst nötig (Pushen, Merge Requests, Foliensatz neu bauen), nicht zum Bauen von Tutoren. Pfade, die zu einem Rechner gehören, stehen in einer Datei `.env` im Ordner des Repositorys. Git ignoriert sie, sie gelangt also nie ins Repository; [.env.example](.env.example) ist ihre Vorlage.

1. Die Vorlage kopieren:

   ```bash
   cp .env.example .env
   ```

2. In `.env` die eigenen Werte eintragen:

   | Eintrag | Inhalt |
   |---|---|
   | `AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API` | HTTPS-Adresse des GitLab-Repositorys (wie in der Einladung) und API-Adresse des Projekts (`https://<host>/api/v4/projects/<id>`, die ID steht auf der Projektseite) |
   | `AI_TUTOR_GITLAB_TOKEN_FILE` | Pfad einer Datei mit eurem GitLab-Access-Token für dieses Repository (persönlicher oder Projekt-Token mit den Scopes `api` und `write_repository`). Hier nur den Pfad eintragen, nie den Token selbst, und die Datei nur für euch lesbar machen (`chmod 600 <datei>`) |
   | `AI_TUTOR_DESIGN_SKILL` | Optional: Ordner des Skills `itl-design-system`, für Änderungen am Foliensatz |
   | `AI_TUTOR_GITHUB_REPO`, `AI_TUTOR_GITHUB_TOKEN_FILE`, `AI_TUTOR_GITHUB_EMAIL` | Optional, für *Ein Release auf GitHub veröffentlichen*: der Spiegel als `<besitzer>/<name>`, der Pfad einer Datei mit einem fine-grained Token, der dessen Inhalt schreiben darf (nur dieses Repository, „Contents: Read and write“), und die Autor-Adresse der Baselines (Standard `<besitzer>@users.noreply.github.com`) |
   | `AI_TUTOR_CHROME` | Optional: Chrome oder Chromium für das PDF des Foliensatzes. Leer: die üblichen Stellen (`/Applications/Google Chrome.app` unter macOS, `google-chrome` oder `chromium` im Pfad) |

   Schreibt euren Home-Ordner als `$HOME`, nicht als `~`: Die Shell löst `~` in Anführungszeichen nicht auf.

3. Prüfen, dass Git die Datei ignoriert. Der Befehl gibt `.gitignore:…  .env` aus; gibt er nichts aus, nichts committen und `.env` in `.gitignore` eintragen:

   ```bash
   git check-ignore -v .env
   ```

4. Vor Befehlen, die den Token brauchen, die Datei in der Shell laden. Der Token wird nur im Befehl übergeben, nie in `.git/config` gespeichert:

   ```bash
   set -a; . ./.env; set +a
   git push "https://oauth2:$(cat "$AI_TUTOR_GITLAB_TOKEN_FILE")@${AI_TUTOR_GITLAB_URL#https://}" <branch>
   ```

   `python3 docs/build_docs.py` liest `AI_TUTOR_CHROME` selbst aus `.env`. Claude Code nimmt die Pfade ebenfalls aus `.env` (siehe `CLAUDE.md`).

## Lizenz

[MIT](LICENSE). Die Lizenz gilt für Generator und Vorlage, nicht für die Kursunterlagen, die ein gebauter Tutor enthält.
