# Korean shadowing app for Lina — build kit

Never commit the ElevenLabs API key. `build.py` reads it from `korean/_build/.key` (ignored by git).

Steps for a new session:
1. Allow `api.elevenlabs.io` in claude.ai network settings.
2. Write the key to `korean/_build/.key`.
3. List voices (`GET https://api.elevenlabs.io/v1/voices`) and pick a natural young female Korean voice.
4. Run `python3 korean/_build/build.py <VOICE_ID>` → outputs `korean/_build/out/` (index.html + 3 mp3).
5. Copy `out/*` into `korean/`, commit and push. App URL: https://rennie02.github.io/sleep-manual/korean/

- `script.json`: Korean lines (banmal) + Russian translation + one-line tip, 3 tracks
- `template.html`: Russian-UI shadowing player; `__TRACKS__` is replaced at build time
