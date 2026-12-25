# Artificially Intelligent
A one-minute episodic AI startup satire. See `capstone.md` for the architecture, `bible/` for the cast and season, `assets/reference/` for original artwork, and `progress.md` for production notes.

## Run locally

Episode production runs natively on macOS. WSL, Docker and CUDA are optional. Use Python 3.12 with jsonschema for planning. On this Mac, activate the existing studio environment from the repository root.

```sh
conda activate ai-studio
export PATH="$CONDA_PREFIX/bin:$HOME/.local/bin:$PATH"
export HF_HOME=/Volumes/BadSea/HuggingFace
ollama list
python tests/check_walter_director.py
```

If the server is stopped, run `ollama serve` in another terminal. The default model is `gpt-oss:20b`. Its first load from external storage can take several minutes. The writer, scene generator, pilot director and Walter check accept `--model` and `--url` or the environment variables `LOCAL_LLM_MODEL` and `LOCAL_LLM_URL`. The default URL is `http://127.0.0.1:11434`. A trailing `/v1` is optional. From WSL, use a reachable Ollama address if the server runs on another host.

## Start an episode render

Run from the project directory with the studio environment active. In Bash on macOS or WSL, `./go.sh S01E05` uses the active Python and generates a plan only if needed. Running `./go.sh` defaults to S01E05. Use `--output` with a new filename when the standard export already exists. The launcher uses the active Python for uv unless you set `UV_PYTHON`. Rendering also requires the media dependencies and assets below. Piper looks under `HF_HUB_CACHE`, then `HF_HOME/hub`, then `~/.cache/huggingface/hub`.

```sh
./go.sh S01E05 --output output/S01E05-new-cut.mp4
```

The command supports the original S01E01 and S01E02 renderers and discovers scene plans named `episodes/SxxEyy-scenes.json`. Omit `--output` to use the episode's standard filename for a first render. An existing export is protected from replacement.

Scene-plan renders transcribe each dry dialogue take before lip sync with faster-whisper's English `small.en` model on CPU by default. Pass `--no-check-dialogue` to skip the check. The first run with checking enabled needs access to PyPI and Hugging Face to populate the uv and model caches. Later runs can use the cached model offline. The check prints the time, speaker, script and transcript when the words differ, including possible false positives such as numbers written in a different form. It flags lines for listening and lets the render continue. Check the finished mix by ear for music masking, delivery and voice consistency.

## S01E01 — Return on Investment

The approved 60-second animatic is at `output/S01E01-Return-On-Investment.mp4` in the production workspace. To rebuild it from the saved lip-sync cues and approved recordings, run this from the project directory with the studio environment active.

```sh
./go.sh S01E01
```

Use `--output` to render a second copy while keeping the approved export. The renderer uses NumPy, SoundFile, librsvg's `rsvg-convert`, and FFmpeg. Keep a local backup of `S01E01-animatic-four-gpus-audio.wav` at the project root and the three approved MP3s in `assets/music/` with their original filenames. These audio files are Git-ignored. The renderer verifies the input hashes, and the adjacent music JSON files record the generation settings.

The final MP4 includes selectable English, standard German, and neutral Latin American Spanish subtitles, with English marked as the default. The render command embeds the editable SRT files from `episodes/subtitles/`.

## S01E02 — Chief Executive Algorithm

The episode export is `output/S01E02-Chief-Executive-Algorithm.mp4`. Its scene draft and translated dialogue are in `episodes/S01E02-draft.json`. To render from the local production environment:

```sh
./go.sh S01E02
```

The renderer uses the same local music assets as S01E01, the approved `review/S01E02-Chip-audition.mp4` for the closing shot, and Susan’s Marlo Piper checkpoint in the shared Hugging Face cache. It synthesizes the voices locally and embeds English, German, and Latin American Spanish subtitles. A render to the standard episode filename also writes SRTs to `episodes/subtitles/`.

## Scene-plan production

S01E03 is the first episode produced from a scene plan. Run `./go.sh S01E03`. The standard export is `output/S01E03-Hallucination-as-a-Service.mp4`.

Use `episodes/S01E03-scenes.json` as the template for another office episode. Define the episode ID, title, runtime floor, monitor cards, and ordered scenes. Each scene specifies its cast and horizontal positions, the opening card, opening and closing holds, and turns with a speaker, English dialogue, and German and Spanish translations. A turn can set acting directions for speakers and listeners and reveal a new monitor card after a delay measured from the start of its line. The current renderer supports the office set and the four established cast members. It uses the existing local voices, music, and lip-sync tools and writes three selectable subtitle tracks.

## Watch episodes in the browser

Build an episode from the project directory. The exporter accepts episode IDs S01E01 through S01E05 or a path to a scene-plan JSON file.

```sh
python engine/export_web_episode.py S01E01
```

Open `web-build/index.html` directly in a browser, or open an episode’s own `index.html` to watch it on its own. Keep the accompanying files together. Run this command to serve the season over HTTP.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory web-build
```

Choose a generated episode from the season index. The index uses the season bible and labels episodes awaiting a browser export as pending. In the player, use the CC selector for English, German, Latin American Spanish, or Off. S01E01 uses the approved dialogue WAV, saved mouth cues, and approved subtitle timings, with the closing fan generated by the animatic mixer. S01E02 synthesizes the draft and rebuilds the closing audition using its original staging. Scene-plan episodes synthesize fresh performances with the installed Kokoro and Piper voices and Rhubarb timings. All five use FFmpeg and the approved local music files. Use `--output` for a separate build and `--no-check-dialogue` to skip transcription checking for scene-plan episodes.

Each generated episode folder is a standalone static site with page-relative URLs. For GitHub Pages, upload the **contents** of `web-build/` for the season index and its episodes, or the **contents** of an episode folder for a single episode. Include `.nojekyll` in either case. The build output is Git-ignored and can be generated in the production environment before deployment. The player draws native SVG and uses an audio-only soundtrack to keep the scene, expressions, gestures, blinks, mouth shapes and captions in sync.

## Generate a scene plan from the season outline

With the local GPT-OSS server running, generate one office episode from the season bible.

```sh
python agents/generate_scene_plan.py S01E04 --output review/S01E04-alternate.json
python engine/render_scene_plan.py review/S01E04-alternate.json --output review/S01E04-new-cut.mp4
```

The generator writes `episodes/S01E04-scenes.json` by default, which the production command discovers automatically. The S01E04 trial plan is already in that location, so you can run the render command directly. The generator uses the outline's title and runtime floor and generates dialogue, German and Latin American Spanish translations, acting cues, and monitor cards. Read the generated plan to review the story beats, dialogue, and translations before promoting a cut. Use `--output` on the generator to save an alternate JSON and pass that file directly to `engine/render_scene_plan.py`. Existing files are protected from replacement.

## Episode Studio

With the ai-studio environment, local model cache and production dependencies above, run `python -m agents.chat` from the project root. Open [Episode Studio](http://127.0.0.1:8765/episodes). For trusted LAN access use `bash agent.sh` and the Mac’s numeric LAN address. LAN users can submit renders and edit shared character profiles without a password.

1. Choose a season guide entry or Custom story. Set the episode ID, title, premise, minimum length and cast. Keeping the guide premise and full cast uses the outline’s timed beats. Editing the premise or reducing the cast switches to generic story beats.
2. Generate a screenplay. Autonomous mode uses the saved Director and actor profiles. Traditional mode uses a single local Gemma writer, distinct from the command-line Ollama workflow. Interactive mode accepts a viewer direction before each new line. All three modes use the shared local MLX provider. Expect about one line per five seconds. Timing depends on the actual voices.
3. Edit the dialogue or reassign speakers. Generation continues from the current script. Save draft downloads editable JSON. Load draft reopens it. To adapt a live conversation, click **Adapt meeting into episode** in the meeting room. It copies the last 48 cast lines and up to 1,200 characters of viewer prompts as premise notes into a new tab. Remove private details before saving or rendering.
4. Table read plays voices and highlights each line. Preview animation adds the live SVG rigs and lip sync. Both use the current text. The finished film adds scene holds, scripted gestures, titles, translation, subtitles and the existing local music mix.
5. Render episode snapshots the script into a unique Git-ignored `output/studio/<episode>-<take>/` directory. Keep the server running. One render runs per server at a time. The page remembers up to eight job IDs in this browser. Download the MP4 and validated plan when ready. Check `render.log` in the take folder for transcription flags or errors. The existing season files and published cuts remain untouched.

Run `python -m unittest discover -s tests` and `node tests/episodes.cjs` to check episode validation and simulated editor behavior without generating media.
