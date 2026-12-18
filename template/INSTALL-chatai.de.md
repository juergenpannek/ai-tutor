# Installation in Chat AI: {{display_name}}

**Voraussetzung:** Du brauchst einen Academic-Cloud-Account einer Hochschule, die Chat AI (chat-ai.academiccloud.de) anbietet. Die Unterlagen zu {{course}} liegen dort in einer Sammlung (Arcana), die die Lehrenden eingerichtet haben; du lädst sie nicht selbst hoch.

1. Lade die Datei `{{zip_name}}` von der Lernplattform deines Kurses herunter (zum Beispiel Stud.IP oder Moodle). Es ist eine JSON-Datei, entpacken musst du nichts.
2. Öffne https://chat-ai.academiccloud.de und melde dich mit deinem Academic-Cloud-Account an.
3. Importiere den Tutor: Wähle in der Seitenleiste neben „Neuer Chat“ die Schaltfläche zum Importieren und danach die heruntergeladene Datei. Der Tutor „{{display_name}}“ erscheint als Persona.
4. Öffne unterhalb des Eingabefelds die Werkzeuge („GWDG-Werkzeuge“, Schraubenschlüssel-Symbol) und schalte „Arcana Tools“ ein. Trage die Sammlung `{{chatai_arcana}}` ein (vor dem Schrägstrich steht der Besitzer, danach der Name der Sammlung) und füge sie hinzu. Achte darauf, dass die Websuche ausgeschaltet ist.
5. Stelle deine Frage zu {{course}}. Chat AI kann die Bezeichnungen in deiner Sprache anzeigen; sie können von den hier genannten abweichen.

## Was der Tutor tut

Der Tutor ist angewiesen, Fragen ausschließlich anhand der Sammlung mit den Unterlagen zu {{course}} (Skript, Folien oder andere von den Lehrenden freigegebene Dokumente) zu beantworten. Er soll konkrete Fundstellen nennen, also Datei und Seite so, wie die Sammlung sie angibt, keine Informationen aus anderen Quellen ergänzen und keine eigenen Beispiele, Beweise, Lösungen oder Deutungen erfinden. Reichen die Unterlagen nicht aus, soll er das klar sagen.

Das ist eine Anweisung an das Sprachmodell, keine technische Sperre: Das Modell kann sich in einem Gespräch auch auf anderes Wissen stützen und Anweisungen unterschiedlich genau befolgen. Prüfe jede Antwort an den genannten Stellen in den Unterlagen. Der Tutor kann Fehler machen.

## Aktualisierungen und Verfügbarkeit

Deine Gespräche speichert Chat AI im Browser, nicht in deinem Account. Auf einem anderen Gerät oder in einem anderen Browser importierst du die Datei erneut. Bietet Chat AI das Modell des Tutors ({{chatai_model_name}}) nicht mehr an, wähle im Chat ein anderes Modell.

Neue Versionen der Unterlagen oder des Tutors kommen nicht automatisch bei dir an; folge den Hinweisen der Lehrenden, wenn eine neue Version bereitsteht. Lade dann die neue Datei herunter, importiere sie und entferne die alte Persona.

Hast du keinen Zugang zu Chat AI, nimm die Fassung für ChatGPT, Claude oder Gemini, falls die Lehrenden eine bereitstellen.
