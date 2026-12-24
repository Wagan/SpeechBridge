# Working on SpeechBridge

- Work in this checkout only. Leave the original installation, active Windows session and global packages untouched.
- Keep the two Python environments separate. Preserve model parameters and file contracts unless a task explicitly changes them. Prefer small, reviewable changes.
- Use only synthetic fixtures in temporary project directories. Never copy recordings, real transcripts, participant names, voice samples, tokens, local logs, model caches or environments into source control. Avoid logging sensitive paths and content.
- Run `python -B -X utf8 -m unittest discover -s tests -v`. Set SPEECHBRIDGE_FFMPEG_BIN to an absolute shared bin directory for the optional sample test. Avoid opening windows or starting GPU jobs during routine tests.
- Maintain Armenian (hy), English (en) and Russian (ru) user documentation together. Keep UI locale independent from recognition language.
- Update the changelog and relevant docs after each agreed stage. Keep PROJECT_HANDOFF.md local. Review the explicit .gitignore allowlist, untracked files and staged diff before publishing. Never force-add ignored data.
- The first commit and push require author approval of the report and license. Once publication is authorized, commit and push completed agreed stages without redundant confirmation.
