# Installation in Claude: {{display_name}}

**Requirement:** In your own Claude account (claude.ai), the switch “Code execution and file creation” must be turned on under “Settings > Capabilities”. In the newer layout it is called “Create and edit files”. According to Anthropic, skills are available in all plans, including the free one.

1. Download the file `{{zip_name}}` from your course’s learning platform (for example Stud.IP or Moodle). Do not unzip it.
2. In claude.ai, open “Plugins” in the sidebar, choose “Add” and then “Upload plugin”. If your sidebar shows “Customize” instead, choose “Customize”, then “Skills”, then “+”, “Create skill” and “Upload a skill”. Claude can show the labels in your language.
3. Select the ZIP file. The tutor then appears under “Your plugins” (under “Skills” if you used “Customize”) with the name “{{slug}}”. Make sure it is turned on.
4. Start a new conversation and ask your question about {{course}}. You can also ask Claude explicitly to use the skill “{{slug}}”.

## What the tutor does

The tutor is instructed to answer questions exclusively using the included {{course}} course materials (lecture notes, slides or other documents approved by the lecturer). It is to give specific source references, not to add external information, and not to invent examples or supply its own proofs, solutions or interpretations. If the materials do not provide enough information, it should say so clearly.

This is an instruction to Claude, not a technical restriction: Claude may still draw on other knowledge in a conversation. Always check answers against the cited passages. The tutor can make mistakes.

## Updates and availability

You receive your own private copy. Updates to the course materials or to the tutor itself are not applied automatically; follow the lecturers’ instructions when a new version is provided. Then upload the new ZIP file and remove or replace the old skill.

If “Code execution and file creation” (or “Create and edit files”) is not turned on in your account, the tutor does not work. In organization accounts (Team or Enterprise), administrators may have turned off uploading skills; in that case the tutor cannot be installed this way. Take the version for ChatGPT, Gemini or Chat AI instead, if the lecturers provide one.
