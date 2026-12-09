# AI-Tutor

*[English](README.md) · Deutsch*

<img src="docs/logos/ai-tutor-avatar.png" alt="Eule, die ein Buch liest, das Logo des AI-Tutors" width="96" align="right">

Ein Generator für dokumentgebundene Kurs-Tutoren: Aus den Unterlagen einer beliebigen Lehrveranstaltung (Skript, Foliensätze, Übungsblätter, Handbücher: jedes PDF mit Text) baut er ein ChatGPT-Plugin, das die Fragen der Studierenden **nur aus diesen Unterlagen beantwortet und Dokument, Abschnitt und Seite nennt**. Er ergänzt keine eigenen Beispiele, Beweise oder Fakten und sagt es, wenn die Unterlagen keine Antwort geben. Jede und jeder Studierende installiert eine private Kopie aus einer ZIP-Datei, die die Lehrenden über die Lernplattform des Kurses verteilen (Stud.IP, Moodle, …).

Das Repository enthält keine Kursunterlagen, nichts daraus Extrahiertes und keine Kursdaten. Jeder Kurs beschreibt seinen Tutor in einer kleinen Konfigurationsdatei, `tutor.json`, die **bei den Kursunterlagen** liegt, wo immer die Lehrenden sie aufbewahren: am besten im Git-Repository des Kurses, aber jeder Ordner geht. Der Build liest sie und die darin genannten PDFs, schreibt die ZIP-Datei hier nach `dist/` und hält in der Datei fest, welche Version aus welchen PDFs mit welchem Generator-Commit gebaut wurde. So zeigt der Kurs, dass sein Tutor von hier stammt, und jede Auslieferung lässt sich dort nachvollziehen.

**Anleitung für Lehrende:** ein Foliensatz im ITL-Design (16:9, 16 Folien), der Schritt für Schritt zeigt, wie ihr den Tutor für einen weiteren Kurs erstellt und wie die Studierenden ihn einrichten, auf Deutsch ([docs/anleitung.html](docs/anleitung.html), [docs/anleitung.pdf](docs/anleitung.pdf)) und Englisch ([docs/guide.html](docs/guide.html), [docs/guide.pdf](docs/guide.pdf)). Im Browser blättern Pfeiltasten, Leertaste oder die Knöpfe unten rechts. `python3 docs/build_docs.py` baut alle vier Dateien aus `docs/src/anleitung.html`, `docs/src/guide.html` und dem Logo in `docs/logos/`.

## Schnellstart

1. **Zugang bekommen.** Das Repository ist privat: Fragt die Betreuer (ITL, TU Braunschweig) nach einer Einladung. Die Rolle *Reporter* reicht, um Tutoren zu bauen; um Änderungen beizutragen, braucht ihr *Developer* (siehe *Weiterentwickeln und anpassen*).
2. **Klonen und Voraussetzungen installieren** (siehe *Voraussetzungen*):

   ```bash
   git clone <adresse des repositorys>
   ```

   Die Adresse kommt mit der Einladung.

   ```bash
   cd ai-tutor && python3 -m pip install pypdf
   ```

3. **Den Kurs beschreiben:** [courses/example.json](courses/example.json) als `tutor.json` neben eure Kursunterlagen kopieren und ausfüllen (siehe *Einen Kurs hinzufügen*).
4. **Ausprobieren, ohne etwas zu verändern:**

   ```bash
   python3 build_tutor.py <euer-kurs>/tutor/tutor.json --dry-run
   ```

   Lest die Warnungen, baut dann richtig, testet die ZIP-Datei im eigenen ChatGPT-Konto und verteilt sie (siehe *Einen Tutor bauen*).

## Inhalt

| Pfad | Inhalt |
|---|---|
| `template/` | Das Plugin mit Platzhaltern wie `{{course}}`, `{{author}}` und `{{date}}`, auch in Dateinamen (`skills/{{slug}}/`) |
| `template/plugin.de.json`, `plugin.en.json` | Manifest auf Deutsch und Englisch: Name, Version, Beschreibungen, Beispiel-Prompts (der Build nimmt das in der Sprache des Kurses, siehe `language`) |
| `template/assets/icon.svg` | Standard-Icon, die Eule des Projekt-Avatars (ein Kurs kann ein eigenes mitbringen) |
| `template/skills/{{slug}}/SKILL.md` | Die Anweisungen des Tutors (deutsch): Die freigegebenen Unterlagen sind die einzige Quelle, Antworten nennen Dokument, Abschnitt und Seite, und der Tutor liefert keine eigenen Beispiele, Beweise, Lösungen oder Deutungen; die Texte passen zu jedem Fach. Sie behandeln auch Übungsaufgaben, Lücken, Widersprüche zwischen Dokumenten und Fragen zur Prüfung |
| `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | Anzeigename und Standard-Prompt, deutsch und englisch |
| `template/skills/{{slug}}/scripts/search_notes.py` | Offline-Suche über die Seitenauszüge, die der Tutor nutzt (siehe *Wie der Tutor sucht*) |
| `template/INSTALL.de.md`, `INSTALL.en.md` | Installationsanleitung für die Studierenden, deutsch und englisch, wird neben die ZIP-Datei geschrieben |
| `courses/example.json` | Beispiel einer Kurskonfiguration (die echten liegen bei den Kursunterlagen) |
| `build_tutor.py` | Baut einen Tutor aus einer Kurskonfiguration und den PDFs |
| `publish_github.py` | Veröffentlicht eine Release-Baseline in einem GitHub-Spiegel, siehe *Ein Release auf GitHub veröffentlichen* |
| `docs/` | Foliensatz für Lehrende auf Deutsch (`anleitung.html`, `anleitung.pdf`) und Englisch (`guide.html`, `guide.pdf`), von `build_docs.py` aus `src/` gebaut; das ITL-Logo und der Projekt-Avatar (`logos/ai-tutor-avatar.svg`, `.png`) |
| `README.md`, `README.de.md` | Diese Anleitung auf Englisch und Deutsch |
| `tests/` | Unit-Tests von Suche und Build an erfundenen Daten: `python3 -m unittest discover tests` (eigene Tests für einen Kurs sind empfohlen, siehe *Weiterentwickeln und anpassen*) |
| `.env.example` | Vorlage für `.env`: lokale Pfade für die Arbeit am Repository, etwa die Datei mit dem GitLab-Token. Nach `.env` kopieren (von Git ignoriert) und eigene Pfade eintragen, siehe *Lokale Einstellungen*; zum Bauen von Tutoren nicht nötig |
| `build/`, `dist/` | Ergebnis des Builds: das gerenderte Plugin und die ZIP-Datei mit Installationsanleitung (von Git ignoriert, weil sie die Kursunterlagen enthalten) |

## Voraussetzungen

- Python 3.9 oder neuer
- `pdftotext` aus poppler: unter macOS `brew install poppler`, unter Debian oder Ubuntu `sudo apt install poppler-utils`; unter Windows am einfachsten WSL mit den Linux-Befehlen
- pypdf (`python3 -m pip install pypdf`)
- zum Testen eines Tutors: ein ChatGPT-Konto, in dem der „Plugin Creator“ verfügbar ist
- nur für das PDF des Foliensatzes: Chrome oder Chromium

## Einen Kurs hinzufügen

Legt eine `tutor.json` neben eure Kursunterlagen, zum Beispiel als Kopie von [courses/example.json](courses/example.json). Jeder Ordner geht, etwa ein Ordner `tutor/` im Kurs-Repository; alle Pfade in der Datei sind relativ zu ihr. Liegen die Unterlagen in einem Git-Repository, legt neben die Datei eine kurze `README.md`, die hierher verweist, damit andere sehen, woher der Tutor stammt.

**Rechte an den Unterlagen:** Die ZIP-Datei enthält die vollständigen PDFs, und jede und jeder Studierende lädt sie in das eigene ChatGPT-Konto hoch. Nehmt nur Unterlagen, die ihr so weitergeben dürft und die ihr den Studierenden ohnehin gebt.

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
  "plugin_version": "0.1.0",
  "source": null
}
```

| Schlüssel | Bedeutung |
|---|---|
| `slug` | Name von Plugin und Skill: Wörter in Kleinbuchstaben, mit Bindestrichen verbunden |
| `course`, `display_name`, `author` | Stehen in den Anweisungen, im Manifest und in der Installationsanleitung |
| `documents` | Die freigegebenen Unterlagen: `id` (Wörter in Kleinbuchstaben mit Bindestrichen, genutzt in `--pdf` und vom Tutor), `title` (so nennt der Tutor das Dokument), `pdf_name` (Dateiname im Plugin, `assets/<pdf_name>`), `path` (optional: wo das gebaute PDF liegt, relativ zur Konfigurationsdatei). Ein Kurs mit einem PDF kann stattdessen `"pdf_name": "<datei>.pdf"` angeben |
| `check_query` | Optional: ein Begriff, der nach dem Build gefunden werden muss (Selbsttest) |
| `toc_heading`, `index_heading` | Optionale Notlösung für PDFs ohne Lesezeichen: erste Zeile der Inhaltsverzeichnis-Seite (wörtlich in `source-index.md` übernommen) und Kopfzeile des Stichwortverzeichnisses (ab dort zählen Seiten als Navigation) |
| `language` | Optional: `de` oder `en`, die Sprache der Texte, die die Studierenden sehen (Beschreibung und Beispiel-Prompts in ChatGPT, Installationsanleitung). Ohne den Schlüssel nimmt der Build die Sprache der Unterlagen und gibt aus, welche. Die Anweisungen des Tutors bleiben deutsch; er antwortet in der Sprache der Frage |
| `icon` | Optional: Pfad eines SVG-Icons, relativ zur Konfigurationsdatei |
| `plugin_version`, `source`, `generator` | Versionsvermerk, vom Build geschrieben: Plugin-Version; je Dokument Datum, Seitenzahl und SHA-256 des PDFs beim letzten Build; Repository und Commit dieses Generators |

**Was der Build von einem PDF braucht**, und was er ohne macht:

- **Text.** Ein gescanntes PDF stoppt den Build mit dem Hinweis, zuerst OCR laufen zu lassen (`ocrmypdf --language deu+eng in.pdf out.pdf`). Einzelne Seiten ohne Text (Abbildungen, leere Seiten) werden gemeldet.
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
   - `--plugin-version X.Y.Z` setzt die Plugin-Version. Standard: die nächste Patch-Version, wenn sich ein PDF seit dem letzten Build geändert hat, sonst die bisherige. Gebt sie an, wenn sich nur die Vorlage geändert hat, damit die Studierenden die Versionen unterscheiden können.
   - `--dry-run` baut und prüft alles, lässt aber den Versionsvermerk in der Kurskonfiguration unverändert.

   Das Script
   - rendert `template/` nach `build/<slug>/<slug>/`, mit den deutschen oder englischen Texten für die Studierenden (`language`, sonst die Sprache der Unterlagen);
   - liest jede Seite mit `pdftotext -layout` aus, liest Seitenbezeichnungen und Lesezeichen mit pypdf und bestimmt Abschnitt und Überschrift jeder Seite;
   - schreibt die Seitenauszüge (`references/<id>/pdf-NNN.md`), `corpus.json` (Dokumente mit Abschnitten und Prüfsummen; gedruckte Seite, Rolle, Abschnitt und Überschrift jeder Seite) und `source-index.md` (Abschnitte, Inhaltsverzeichnis und Seitenübersicht je Dokument);
   - schreibt `dist/<slug>-<version>.zip` mit den PDFs und `dist/INSTALL-<slug>.md` und prüft die ZIP-Datei: Jeder Seitenauszug ist darin, jedes PDF passt zu seiner Prüfsumme, und die Suche findet `check_query`;
   - **misst die Suche** mit Anfragen, die aus den Unterlagen selbst erzeugt werden, und warnt für jede Art von Anfrage (mit mindestens 10 Anfragen), die ihre Schwelle verfehlt: Titel von Objekten und Abschnitten (70 % unter den ersten drei Treffern), dieselben Titel so umformuliert, wie Studierende fragen würden, als Frage, im Plural oder mit einem fehlenden Wort (60 %), Nummern wie „Definition 2.12“ oder „Abschnitt 4.2“ (70 %), die Einträge des Stichwortverzeichnisses der Unterlagen, vom Autor gewählt und daher eine unabhängige Prüfung (50 %), und drei seltene Wörter einer Seite, eine Prüfung der Textextraktion (90 %). Hat keine Art genug Anfragen, sagt das Script es: Dann den Tutor von Hand testen;
   - aktualisiert `plugin_version`, `source` und `generator` in der Kurskonfiguration (mit Warnung, wenn `build_tutor.py` oder `template/` nicht committete Änderungen haben, denn dann beschreibt der festgehaltene Commit den Build nicht).

   Lest die Warnungen: Seiten ohne Text, doppelte Seitenzahlen und eine schwache Suche zeigen, dass das PDF Lesezeichen, Seitenbezeichnungen oder OCR braucht.
3. Die ZIP-Datei testen: im eigenen ChatGPT-Konto installieren, wie die Installationsanleitung beschreibt, eine Frage stellen und die genannte Seite mit dem PDF vergleichen.
4. Die Auslieferung beim Kurs festhalten:
   - **Kursunterlagen in Git:** die geänderte `tutor.json` committen und diesen Commit taggen (ein annotiertes Tag wie `Baseline-Tutor-<JJJJ-MM-TT>`; Nachricht: Plugin-Version, Generator-Commit, Dateiname, Größe und SHA-256 der ZIP-Datei). Ein solches Tag wird nie verschoben oder gelöscht.
   - **Ohne Git:** eine Kopie der `tutor.json` des Builds zusammen mit der ausgelieferten ZIP-Datei aufbewahren, damit sich später sagen lässt, aus welchen PDFs und mit welcher Generator-Version eine Datei stammt.

   ZIP-Datei und Build-Ordner bleiben hier, von Git ignoriert. Sie enthalten eure Unterlagen: Löscht sie (`rm -rf build dist`), sobald die ZIP-Datei verteilt ist; der Vermerk aus diesem Schritt zeigt weiter, aus welchen PDFs und mit welcher Generator-Version sie stammt.
5. ZIP-Datei und Installationsanleitung auf die Lernplattform des Kurses hochladen (zum Beispiel Stud.IP oder Moodle) und den Studierenden sagen, dass sie die neue Version installieren sollen. Ihre privaten Kopien werden nicht automatisch aktualisiert.

## Wie der Tutor sucht

`search_notes.py` läuft offline in der ChatGPT-Sandbox der Studierenden (nur Python-Standardbibliothek):

- `docs`, `toc [--doc ID]`: Dokumente und ihre Abschnitte;
- `search --query TEXT [--doc ID]`: Seiten, nach BM25 geordnet. Wörter werden in ihrer Stammform verglichen: englische und deutsche Plurale und Endungen (Strömungen/Strömung, matrices/matrix), Umlaut-Plurale und Schreibweisen (Zustände/Zustaende/Zustand). Ein Wort, das in den Unterlagen nicht vorkommt, wird in bekannte Wörter zerlegt oder als deren Anfang gesucht (Bernoulligleichung findet Bernoulli-Gleichung). Füllwörter wie „what is“ oder „erkläre … definiert“ entfallen, in Großbuchstaben getippte Wörter (AND, OR, IT) bleiben. Seiten, auf denen ein Objekt mit dem Begriff im Titel beginnt, ein Abschnitt dazu beginnt oder deren Überschrift (Folientitel) ihn nennt, stehen vorn; eine Nummer in der Anfrage („Definition 2.12“, „Aufgabe 3“, „Abschnitt 4.2“) führt zu diesem Objekt oder Abschnitt; Navigationsseiten stehen weiter hinten. Jeder Treffer nennt Dokument, gedruckte Seite, Abschnittspfad, Überschrift und die Objekte der Seite;
- `page --doc ID (--pdf-page N | --printed-page P) [--context K]`: eine Seite mit ihren Nachbarseiten.

Suche und Build wurden unabhängig geprüft (17.11.2026) und an zwölf verschiedenen Unterlagen getestet: deutsche und englische Skripte mit und ohne Lesezeichen und Seitenbezeichnungen (bis 647 Seiten), Foliensätze, ein Handbuch, Übungsblätter mit Lösungen, ein Kurs aus drei Übungsfoliensätzen und ein gescanntes PDF (stoppt mit dem OCR-Hinweis). Jede Art erzeugter Anfragen erreicht bei allen ihre Schwelle; umformulierte Titel stehen zu 93 bis 100 % unter den ersten drei Treffern. Bei einem englischen Skript mit 204 Seiten ist der erste Treffer für 99 % der Definitionstitel die definierende Seite, auch als Frage oder im Plural (vorher: 73, 57 und 52 %), und 88 % der Einträge des eigenen Stichwortverzeichnisses stehen unter den ersten drei Treffern.

## Bekannte Grenzen

- **Nur ChatGPT.** Die Studierenden brauchen ein ChatGPT-Konto, in dem der „Plugin Creator“ verfügbar ist; ohne ihn lässt sich der Tutor nicht installieren. Eine Fassung für andere Assistenten gibt es nicht.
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
| Standard-Prompt des Skills | `template/skills/{{slug}}/agents/openai.de.yaml`, `openai.en.yaml` | alle Kurse dieser Sprache |
| Installationsanleitung für die Studierenden | `template/INSTALL.de.md`, `template/INSTALL.en.md` | alle Kurse dieser Sprache |
| Sprache dieser Texte | `language` in der `tutor.json` des Kurses | ein Kurs |
| Icon | `template/assets/icon.svg`; für einen Kurs `icon` in dessen `tutor.json` | alle Kurse oder einer |
| Name, Autor, Dokumente, Selbsttest | die `tutor.json` des Kurses | ein Kurs |
| Auslesen der PDFs, Abschnitte, Seitenzahlen, Suchmessung | `build_tutor.py` | alle Kurse |
| Die Suche des Tutors | `template/skills/{{slug}}/scripts/search_notes.py` | alle Kurse |
| Anleitung für Lehrende | `docs/src/anleitung.html` (deutsch) und `docs/src/guide.html` (englisch), dann `python3 docs/build_docs.py` | – |
| Diese Anleitung | `README.de.md` (deutsch) und `README.md` (englisch) | – |

Platzhalter in der Vorlage werden als `{{name}}` geschrieben, auch in Dateinamen; verfügbar sind `slug`, `course`, `display_name`, `author`, `date` (neuestes Dokument), `page_count` (alle Dokumente), `documents` (Markdown-Liste der Dokumente mit Version und Seiten), `document_count`, `plugin_version` und `language` (`de` oder `en`). Ein unbekannter Platzhalter bricht den Build ab; ein neuer braucht einen Wert in `build_tutor.py` (das Dictionary `values` in `main`). Textdateien (`.md .json .yaml .py .svg .txt`) werden gerendert, andere Dateien kopiert.

**Sprachvarianten:** Eine Vorlagendatei namens `<name>.de.<ext>` oder `<name>.en.<ext>` wird nur für Kurse dieser Sprache genutzt und in `<name>.<ext>` umbenannt; Dateien ohne Sprachteil gelten für alle Kurse. Ändert beide Varianten zusammen; ein Unit-Test prüft, dass jede Variante in beiden Sprachen existiert. Eine weitere Sprache braucht eine Variante jeder solchen Datei und ihr Kürzel in `LANGUAGES` in `build_tutor.py`; die Suche kennt allerdings nur Deutsch und Englisch.

Ein Kurs kann nur die Schlüssel seiner `tutor.json` setzen; die Anweisungen sind für alle Kurse gleich. Braucht ein Kurs etwas Eigenes, legt ein Issue an: Ein neuer Konfigurationsschlüssel ist besser als eine zweite Vorlage.

### Regeln

- Nichts in Vorlage, Code, Tests oder Dokumentation darf auf einen Kurs, ein Fach oder eine Art von Unterlagen zugeschnitten sein; Beispiele nutzen den erfundenen Kurs VorlesungX.
- Keine Kursunterlagen und nichts daraus Extrahiertes (Seitenauszüge, `corpus.json`, `source-index.md`) kommen ins Repository, auch nicht in Tests.
- `search_notes.py` läuft in der ChatGPT-Sandbox der Studierenden: nur Python-Standardbibliothek, und es muss die `corpus.json` älterer Builds weiter lesen können.
- Die Anweisungen des Tutors sind deutsch; die Texte für die Studierenden, die README und der Foliensatz liegen auf Deutsch und Englisch vor und werden zusammen geändert; Code und Commit-Nachrichten sind englisch.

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

Das Script macht auf `main` des GitHub-Repositorys genau einen Commit mit den Dateien des Tags; sein einziger Vorgänger ist die vorige Baseline dort, und er bekommt dasselbe Tag. Die Commits zwischen zwei Releases bleiben auf GitLab. Es lehnt ein Tag ab, das nicht annotiert ist, nicht `release-<JJJJ-MM-TT>` heißt oder nicht auf `origin/main` liegt, ein Tag, das schon auf GitHub ist, und ein Release, dessen Dateien gleich der letzten Baseline sind; es pusht nie mit Gewalt. Ändert das GitHub-Repository nur über dieses Script: Alles, was dort direkt geändert wird, blockiert die nächste Veröffentlichung.

### Eine eigene Kopie

Die MIT-Lizenz erlaubt, den Generator zu kopieren und zu ändern, etwa für ein anderes Institut oder eine andere Lernplattform. In eurer Kopie:

- Das Git-Remote `origin` auf euer Repository zeigen lassen. Jeder Build hält `origin` (ohne Zugangsdaten) und den Commit unter `generator` in der `tutor.json` des Kurses fest, so bleiben Auslieferungen eurer Kopie zuordenbar.
- Den Text der MIT-Lizenz behalten und für eure Änderungen eine eigene Copyright-Zeile ergänzen.
- ITL-Design und ITL-Logo in `docs/` durch eigene ersetzen oder den Foliensatz nicht nutzen.
- Die Adressen eures Repositorys in eure `.env` eintragen (`AI_TUTOR_GITLAB_URL`, `AI_TUTOR_GITLAB_API`, siehe *Lokale Einstellungen*) und die auf den Betreuer zugeschnittenen Teile von `CLAUDE.md` anpassen. Keine Datei des Repositorys enthält seine Adresse.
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
   | `AI_TUTOR_DESIGN_SKILL` | Optional: Ordner der Skill `itl-design-system`, für Änderungen am Foliensatz |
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
