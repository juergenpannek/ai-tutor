# Installation in Claude: {{display_name}}

**Voraussetzung:** In deinem eigenen Claude-Konto (claude.ai) muss unter „Settings > Capabilities“ der Schalter „Code execution and file creation“ eingeschaltet sein. In der neueren Oberfläche heißt er „Create and edit files“. Nach Angaben von Anthropic gibt es Skills in allen Tarifen, auch im kostenlosen.

1. Lade die Datei `{{zip_name}}` von der Lernplattform deines Kurses herunter (zum Beispiel Stud.IP oder Moodle). Entpacke sie nicht.
2. Öffne in claude.ai in der Seitenleiste „Plugins“, wähle „Add“ und dann „Upload plugin“. Zeigt deine Seitenleiste stattdessen „Customize“, wähle „Customize“, dann „Skills“, dann „+“, „Create skill“ und „Upload a skill“. Claude kann die Bezeichnungen in deiner Sprache anzeigen.
3. Wähle die ZIP-Datei aus. Danach erscheint der Tutor unter „Your plugins“ (bei „Customize“ unter „Skills“) mit dem Namen „{{slug}}“. Achte darauf, dass er eingeschaltet ist.
4. Beginne ein neues Gespräch und stelle deine Frage zu {{course}}. Du kannst Claude auch ausdrücklich bitten, den Skill „{{slug}}“ zu verwenden.

## Was der Tutor tut

Der Tutor ist angewiesen, Fragen ausschließlich anhand der enthaltenen Unterlagen zu {{course}} (Skript, Folien oder andere von den Lehrenden freigegebene Dokumente) zu beantworten. Er soll konkrete Fundstellen nennen, keine Informationen aus anderen Quellen ergänzen und keine eigenen Beispiele, Beweise, Lösungen oder Deutungen erfinden. Reichen die Unterlagen nicht aus, soll er das klar sagen.

Das ist eine Anweisung an Claude, keine technische Sperre: Claude kann sich in einem Gespräch auch auf anderes Wissen stützen. Prüfe jede Antwort an den genannten Stellen. Der Tutor kann Fehler machen.

## Aktualisierungen und Verfügbarkeit

Du erhältst eine eigene, private Kopie. Neue Versionen der Unterlagen oder des Tutors kommen nicht automatisch bei dir an; folge den Hinweisen der Lehrenden, wenn eine neue Version bereitsteht. Lade dann die neue ZIP-Datei hoch und entferne oder ersetze den alten Skill.

Ist „Code execution and file creation“ (oder „Create and edit files“) in deinem Konto nicht eingeschaltet, funktioniert der Tutor nicht. In Konten von Organisationen (Team oder Enterprise) können Administratoren das Hochladen von Skills abgeschaltet haben; dann lässt sich der Tutor auf diesem Weg nicht installieren. Nimm in diesem Fall die Fassung für ChatGPT, Gemini oder Chat AI, falls die Lehrenden eine bereitstellen.
