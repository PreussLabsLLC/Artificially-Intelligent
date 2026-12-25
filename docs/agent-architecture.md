# Meet the Team on Apple Silicon

Run from the checkout in the ai-studio environment described in README.md. Use Python 3.12 with mlx-lm 0.32.2 (install with `uv pip install --python "$(which python)" mlx-lm==0.32.2` if needed). The local Hugging Face cache must contain mlx-community/gemma-4-E2B-it-4bit. [Google lists the source model under Apache 2.0](https://huggingface.co/google/gemma-4-E2B-it). Rendering uses the existing media dependencies, approved voices, music and offline uv cache.

```bash
export HF_HUB_OFFLINE=1 UV_OFFLINE=1 UV_PYTHON="$(which python)"
python -m unittest discover -s tests -p test_live.py
take=pilots/S01E00/take2
python -m agents.live --out "$take"
python -m casting.benchmark --out "$take"
python engine/render_scene_plan.py "$take/S01E00-scenes.json" --output "$take/pilot.mp4"
```

Use a fresh take directory. To retry subtitle production on an existing complete transcript, use `--translate-only` with its directory. This replaces that take's scene plan. Interactive viewer messages are shared with the cast and saved in raw logs. Keep personal data out of prompts.

## Conversation

The director uses the cast summary in bible/characters.md. Each actor has a private motive and speech pattern. During the argument each actor sees its previous delivery and the public transcript. The first four turns establish names. A sequence of objectives keeps the dispute focused on the bakery's missing Cancel button. The director chooses a speaker and tactic. Python excludes the previous speaker, favors quieter characters and falls back to the least heard eligible actor on invalid decisions.

Susan gets the sales pitch. Walter or Chip gets a short callback. Both receive concise cues to prevent them from copying the transcript. A final Walter stare gets a reaction beat. Python estimates speech at 2.55 words per second. The renderer checks the actual duration before drawing frames. Shorten the next take if it exceeds the budget.

The provider accepts an agent name, instructions, history, context and options. Pass a name-to-provider mapping to perform for overrides. MLX caches one model per identifier. Use --model for the default or --director, --walter, --kyle, --susan and --chip separately. Run --help for generation limits. Timeout is per request and checked between generated tokens. Cold loading and stalled native calls are outside that limit.

The actor supplies the spoken line and optional gesture. Python binds the speaker and language and drops unsupported actions. The renderer selects voices by speaker and uses existing poses. It has no independent emotion channel. A separate low-temperature pass adds German and Spanish subtitles before engine.scene_plan validation. S01E00 is outside the season outline, so render its plan directly.

The baseline in pilots/S01E00/mlx includes the accepted transcript, scene plan, raw inference logs and casting results. See [casting notes](casting-report.md).

## Live office (Phase 2)

From the checkout with ai-studio active and HF_HOME pointing to the existing model cache, run `python -m agents.chat`. Open http://127.0.0.1:8765/ on the same Mac. Use the numeric address for origin verification. Use --port to change the port. The first message loads the model. Stop the server with Ctrl+C.

Pick one character or Everyone. The director orders four distinct responses to a group question. Interrupt or send a new message to discard pending replies. A running model call can still finish before the next request starts. Each tab holds its own chat in memory and sends the last 20 entries with each turn. Reload or choose New meeting to clear it. The server runs locally, serializes inference and disables raw model logs for chat. Voices are enabled by default. Restart the server and refresh open tabs after upgrading. For trusted LAN use, add --host 0.0.0.0 and browse to the Mac’s numeric LAN IP. There is no authentication.

The Voices checkbox requests PCM WAV and Rhubarb cues per reply. Web Audio drives the active SVG mouth while other characters keep listening. Reduced motion disables rig movement. The browser prepares one follow-up while the current line plays. Interrupt stops playback and discards that pending line. Audio is temporary. If synthesis or decoding fails, captions remain available. Use --text-only to skip voice warmup and synthesis entirely.

Use the episode environment with ffmpeg, rhubarb, uv, cached Piper 1.8.0 and Marlo, and cached Kokoro weights. See bible/characters.md for Marlo attribution. Kokoro runs on CPU. The listener prints its address after speech warmup.

Run `python -m unittest discover -s tests`, `node tests/chat_controls.cjs` and `node tests/chat_speech.cjs` for offline tests.

## Character Studio

Run the same meeting server in ai-studio. Open http://127.0.0.1:8765/studio on the server Mac, adjusting the port if needed. The meeting header also links here. Run `bash agent.sh` or use `--host 0.0.0.0` for LAN access. Open `http://<server-LAN-IP>:8765/studio` using the numeric IPv4 address. Both addresses must be in private IPv4 ranges for LAN editing. All reachable LAN users can audition and save shared profiles without authentication. Use only on a trusted network.

1. Choose Walter, Kyle, Susan or Chip. Edit the written notes and use the sliders. The six values guide the model through behavioral instructions. Verbosity also sets a target of 5–23 words within the existing 30-word limit.
2. Pick one of seven questions or write your own. Audition draft uses the current sheet without saving. Compare takes runs saved then draft on the same question. Generation is stochastic, so repeat the comparison to distinguish a consistent change from a lucky take.
3. Replay or recover any of the last four takes per tab character with Use as draft. Audio stays in browser memory. A captions-only take has no recorded audio to replay.
4. Choose Director for a four-turn audition with the saved actors. Inspect the opening, escalation and closing cues alongside the dialogue. The Director sets tactics and order. Each cast member still gets one turn.
5. Save to meeting applies one sheet to subsequent requests across meetings. Already buffered speech may finish first. Undo edits returns to the last save. Restore defaults loads the original as a draft, then Save to meeting makes it live.

Defaults live in characters/defaults.json. Each save atomically replaces a Git-ignored characters/NAME.local.json file. Avoid private information in profiles since generated dialogue can reflect it. The pilot CLI, original bible, episode plans and production voice settings are independent. The meeting retains its existing 20-entry context limit. Studio tests run with python -m unittest discover -s tests and node tests/studio.cjs.

### German Live Office voices

Select Deutsch and open German voice rehearsal. Susan uses macOS speech, with a higher second take. Chip uses eSpeak NG. Walter and Kyle use different styles of Thorsten Emotional through the Python package piper-tts. Without the model they use German eSpeak NG male variants. Install the model once from the repository root before starting the server.

```sh
mkdir -p output/studio/german
for ext in onnx onnx.json; do
  curl -fL "https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten_emotional/medium/de_DE-thorsten_emotional-medium.$ext" -o "output/studio/german/thorsten.$ext"
done
```

### Qwen German speech over SSH

With Live Office running on the Mac, forward the port from the listening computer with `ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 peter@m6.lan`. Open http://127.0.0.1:8765/ using that exact address for the server origin check. Select Deutsch and Qwen3-TTS. German voice rehearsal lets you select A or B per character, with C and D available for a younger Kyle in Qwen. The same selections apply to live replies. Classic restores the earlier voices.

The server launches a persistent offline worker from the project .venv on the first generated Qwen line. Use Python 3.12 with mlx-audio==0.6.13 in that environment. Download mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16 into the same HF_HOME used to launch agents.chat. Running `.venv/bin/python -m casting.qwen` generates the ten optional preview WAVs under output/studio/qwen. Rehearsals reuse these files. Live lines reuse the corresponding direction and seed, so vocal identity may vary across sentences.

### Episode Studio web builds

Choose Web build under Output format before rendering. Open player serves the finished cut through the same Live Office connection. Download ZIP contains the standalone player, animated layers, subtitles and soundtrack. Extract the ZIP and open index.html locally or serve the extracted folder as a static site. Each render has its own output/studio/<job>/web-build directory and web-build.zip. The shared season index and published web-build folder remain unchanged. The default output is MP4.
