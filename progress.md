# Progress — 2026-11-25
Completed: concept, twelve episode outlines, character design references, office and prop concept art. User selected black-and-white rig concept 3; subsequent color sheet uses a different layout, so reconcile against the selected design before locking production assets. No animation engine or voice tests yet.
Next: implement one production-ready Walter SVG rig and JSON pivot/layer definition, then a test bench for mouth shapes, blink, gaze and gestures. Prototype a short dialogue scene from S01E01 with Kyle after Walter works. Target 1920x1080 at 24 fps with limited animation at 8–12 fps. Proposed sets: main office, Walter lab, Susan office, conference room, server room, arcade break room. Separate foreground layers from backgrounds. Actual render timings and voice IDs remain untested.
Pilot dialogue: Walter: Five thousand dollars. For cats? Kyle: Synthetic feline content, Walter. Walter: They're cats, Kyle. End with silent stare and accelerating fans. Aim for about 10 seconds; adjust to synthesized speech.

## Walter milestone review — 2026-11-25

Reviewed the architecture, cast notes, twelve season outlines, selected character sheets, alternate concepts, and office/prop references. Use the selected black-and-white concept 3 for Walter's front silhouette, angular gray fringe, pointed collar, eye spacing, and short legs. Use the color sheet for the sweater blue, hair gray, warm skin, and charcoal trousers. Keep production SVGs separate from the reference PNGs and preserve the episode guide.

1. Draw a front-view master SVG with stable group IDs and a neutral pose. Split shoulders, elbows, wrists/hands, hips, knees and shoes. Give each eye, pupil, eyelid and brow its own control under the head, and make mouths and hand poses swappable at shared anchors.
2. Pair the SVG with a versioned JSON rig containing the viewBox, ground anchor, joint hierarchy, bind-pose pivots, back-to-front layer order, and variant IDs. Document character left/right and validate the JSON against the SVG before animating.
3. Build a deterministic Python test bench for isolated controls and a short acting sequence. Exercise blinks, side-eye, skeptical and surprised expressions, a point, a shrug and every mouth shape. Export stills and a 1920×1080, 24 fps preview, with body poses held at 12 fps and speech cues sampled on the output frame grid. Review joint seams, pupil clipping, and the return to Walter's neutral stare.
4. Test lip timing with a small Rhubarb-format fixture before connecting real speech. Then audition Kokoro voices for Walter's mature, dry delivery, synthesize “Five thousand dollars. For cats?”, and import Rhubarb's timestamped mouth cues using the transcript. Map A–F and extended G/H/X to SVG variants and check closures, pauses, and sound/video alignment. Keep generated media and weights out of Git.

Verified on Windows: Python 3.14.5, uv 0.8.15, and FFmpeg 7.1 are callable. Rhubarb was not found on Windows PATH. The sandboxed WSL inventory returned `Wsl/E_ACCESSDENIED`, so Ubuntu tooling and GPU access are unverified. Kokoro and Ollama were not exercised. Upstream documentation identifies [Kokoro-82M weights as Apache-2.0](https://huggingface.co/hexgrad/Kokoro-82M) and [Rhubarb as MIT](https://raw.githubusercontent.com/DanielSWolf/rhubarb-lip-sync/master/LICENSE.md). Runtime compatibility, the selected voice, and actual render and lip-sync timings remain open. This entry records review and planning only.
## santa-dev environment inventory

Connected to the running Linux x86-64 container with approved Docker access. It reports Ubuntu 24.04.5, Python 3.12.3, uv 0.11.28, and FFmpeg 6.1.1. The RTX 3090 is visible to `nvidia-smi`, and FFmpeg lists libx264 and H.264 NVENC. Actual encoding and CUDA inference were not tested.

Python discovers Pillow, Torch, Kokoro, and jsonschema. eSpeak NG and the Cairo, librsvg, and libsndfile runtime libraries are installed. Suggested additions for Walter are `librsvg2-bin` for the headless SVG renderer, Python `soundfile` in the project uv environment for Kokoro WAV output, and a pinned upstream Rhubarb Linux x86-64 release. The renderer CLI, Rhubarb, and Git were absent from PATH. No packages were installed during this inventory.

## santa-dev dependency setup

Installed Ubuntu `librsvg2-bin` (renderer 2.58.0), `soundfile==0.14.0` via `uv pip` into the container's existing Kokoro Python environment, and [Rhubarb Lip Sync 1.14.0](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0) under `/opt/Rhubarb-Lip-Sync-1.14.0-Linux`, exposed as `/usr/local/bin/rhubarb`. Verified the user-installed Git 2.43.0. These installs are in the running container's writable layer.

From `/data/Artificially-Intelligent`, rendered a test SVG to PNG and checked its pixel output, generated a spoken WAV with eSpeak NG, read and rewrote it with SoundFile, extracted 12 JSON mouth cues with Rhubarb, and verified the FFmpeg output carried H.264 and AAC streams. Kokoro's `KPipeline` imported successfully. Kokoro synthesis, voice selection, and NVENC encoding remain untested. Smoke-test media was generated in a temporary container directory and cleaned up.

## Walter voice audition

Synthesized “Five thousand dollars. For cats?” on CPU in `santa-dev` with Kokoro-82M. Used `am_michael` as an audition voice at 0.93× speed and inserted 300 ms of silence between clauses. Saved the 4.35-second, 24 kHz mono PCM WAV as `walter-voice-test.wav` in the mapped workspace. Rhubarb generated 17 mouth cues with the transcript. The voice and delivery are open for review.

## Animated Walter pilot shot

Used the approved voice take with a new front-facing SVG cutout based on the selected silhouette and color references. The shot includes a simple office set, Rhubarb-driven mouth shapes, a blink, a head tilt and a small arm gesture, followed by a silent reaction. The shot-specific renderer is `engine/render_walter.py`. From the mapped project directory in `santa-dev`, rendered with `python3 engine/render_walter.py walter-voice-test.wav walter-animated.mp4`.

Verified the 5.625-second output with FFprobe (1920×1080, 24 fps, H.264 video and AAC audio), inspected a frame during the question, and confirmed the MP4 is Git-ignored.

## Local LLM cache inventory

With the Mac mini out of the workflow for now, inspected `/cache/huggingface/hub` in `santa-dev`. The candidate for both writer and director is the cached `unsloth/gpt-oss-20b-GGUF` snapshot `d449b42d93e1c2c7bda5312f5c25c8fb91dfa9b4`, which resolves `gpt-oss-20b-F16.gguf` to 13,792,639,168 bytes. The RTX 3090 reported 23,231 MiB free out of 24,576 MiB. `llama-cli`, `llama-server`, and `ollama` were absent from PATH. Model loading and generation are untested.

## Local GPT-OSS director smoke test

Started `walter-llm` beside `santa-dev` with the CUDA llama.cpp image pinned to `sha256:2855fd7d0f5781e289a8108c3abd0744d19621314641b97421c038be836ed373`. It reads the existing GGUF from a read-only bind mount, with 8,192 tokens of context and one inference slot. Startup succeeded with `--load-mode none` after the default memory-mapped startup stayed in loading. The runtime reported CUDA offload of 25/25 layers and a 12,036.68 MiB GPU model buffer. The endpoint is `http://walter-llm:8080` from `santa-dev` on the `walter-pipeline` Docker network, and `http://127.0.0.1:18080` from Windows.

Ran `docker exec -w /data/Artificially-Intelligent santa-dev python3 tests/check_walter_director.py`. GPT-OSS preserved the approved dialogue and generated a brow raise before the question, a blink on it, and a silent stare after the line. The output passed JSON Schema and cue-order checks. The server reported 1.72 seconds of inference on this request. The animation renderer still uses the hand-authored shot. Writer quality and rendering from model-generated plans remain untested.

## Model-directed Walter render

Generated `episodes/walter-directed.json` with `python3 tests/check_walter_director.py --output episodes/walter-directed.json` in `santa-dev`. The director test and renderer share the shot schema. Rendered with `python3 engine/render_walter.py walter-voice-test.wav walter-directed.mp4 --shot episodes/walter-directed.json`. Without `--shot`, the renderer uses the original acting. For the model-directed take, the end of the longest interior Rhubarb rest anchors the question, and the start of the final rest anchors the held stare.

Created `walter-comparison.mp4` with the original on the left and the GPT-OSS take on the right. Inspected frames before, during, and after the question. The new take preserves the pause and moves from a brow raise to a blink on the question, then holds the stare through the end. It uses fewer gestures than the original. FFprobe verified both takes are 1080p at 24 fps and 5.625 seconds. The decoded audio SHA-256 hashes match across both takes and the comparison. Both generated videos are Git-ignored.

## Walter and Kyle pilot exchange

Added Kyle's front-facing SVG cutout from the cast references and shared the existing Walter cutout and office with `engine/render_pilot.py`. Reused the approved opening WAV, auditioned Kokoro `am_fenrir` at 1.07× for Kyle, and used Walter's `am_michael` at 0.93× for the closing line. Rhubarb found speech at 0.39–3.88, 4.56–6.35, and 7.23–8.34 seconds. GPT-OSS supplied speaker and listener actions for each line, including Walter's brow raise during Kyle's explanation and Kyle's blink on Walter's reply. Walter's final stare and the rising synthesized fan are scripted ending beats. Saved the model's actions and measured timing in `episodes/walter-kyle-pilot.json`.

Rendered in `santa-dev` with `python3 engine/render_pilot.py walter-voice-test.wav walter-kyle-pilot.mp4 --plan episodes/walter-kyle-pilot.json`. FFprobe verified 1920×1080 H.264 at 24 fps with AAC audio and about 10 seconds of runtime. FFmpeg decoded the whole clip without errors. Inspected frames of both listener reactions and the closing stare. A fresh render of the original Walter shot matched its previous decoded video and audio hashes. The pilot MP4 is Git-ignored. Kyle's voice is an audition choice.

Adjusted Kyle's SVG head silhouette to sit under the hair spikes. A fresh synthesis shifted the approved timing, so applied a mask derived from the SVG change to the original cut and copied its AAC stream into `walter-kyle-hair-fixed.mp4`. Verified a matching AAC bitstream hash, 239 video frames at 24 fps with the same duration, and inspected close-ups with Kyle's eyes open and blinking.

## Pilot performance replay

The pilot renderer can now capture a new take with `python3 engine/render_pilot.py walter-voice-test.wav take.mp4 --plan take.json --record take.performance.zip`. The archive holds the mixed WAV, full Rhubarb cue timeline, chosen actions, and closing beat. For a visual revision, use `python3 engine/render_pilot.py revision.mp4 --plan revision.json --replay take.performance.zip`. Generated performance archives with this suffix are Git-ignored.

Recorded and replayed a fresh take in a temporary directory in `santa-dev`. Replay succeeded with an unreachable model URL and no opening WAV input. The emitted plans and decoded video and audio SHA-256 hashes matched. The approved hair-fixed cut predates performance capture and remains the review copy.

## S01E01 writer draft

Added `agents/writer.py` to send the original S01E01 outline and cast notes to local GPT-OSS and assemble schema-constrained output. The approved Walter–Kyle exchange is inserted verbatim from the pilot plan. Early generations ran short, duplicated dialogue, or revealed plot points too early. Added checks for these cases and tightened the prompt. The selected model draft needed one editorial correction to make Susan's only-source-of-revenue reveal explicit.

Validated the resulting `episodes/S01E01-draft.json` in `santa-dev` against the writer schema and story checks. Independently compared the approved dialogue with the pilot plan and verified four beat targets sum to 60 seconds. The draft has 96 spoken words. Full-episode read-through and measured duration are pending.

The user clarified that 60 seconds is the episode floor. Updated the project objective, writer prompt, and draft metadata to use `minimum_seconds`. The source outline's beat durations are carried forward as `reference_seconds`. Removed the writer's dialogue count and spoken word caps. In `santa-dev`, verified the current 96-word draft round-trips through the writer and a 168-word fixture passes the updated schema and story checks.

## S01E01 voice read-through

Rendered `S01E01-table-read.wav` locally with Kokoro, reusing the three-line exchange audio from the approved hair-fixed pilot. New lines use `am_michael` at 0.93× for Walter and `am_fenrir` at 1.07× for Kyle. Auditioned `af_nicole` at 0.95× for Susan and exported her reveal as `susan-voice-audition.wav`. SoundFile verified both as 24 kHz mono PCM WAVs, with durations of 51.63 seconds for the read-through and 4.94 seconds for Susan. This is a dialogue read with short pauses. The episode's 60-second floor applies to the finished cut with staged action and reactions.

## Susan Australian-English voice audition

Rendered Susan's reveal on CPU with Piper 1.8.0 in an isolated `uv run` environment. Used Data Craftsman's [Australian English multi-speaker model](https://huggingface.co/DataCraftsmanAustralia/piper-en_AU-librivox-medium) (CC BY 4.0), downloaded to the shared Hugging Face cache. Marlo (speaker 2, length scale 1.08) runs 3.23 seconds. Bindi (speaker 1, length scale 1.04) runs 2.77 seconds. Both are Git-ignored 22.05 kHz mono PCM WAVs and decoded successfully with FFmpeg. These are auditions for Susan's voice.

The user approved Marlo. Recorded the approved voice and settings in `bible/characters.md`. The existing table read predates the selection and uses the earlier Kokoro audition for Susan.

## Animated Susan reveal

Added a front-facing Susan cutout with the reference dark bob, purple sweater and white collar. Staged the three characters in the office. Susan raises a revenue sheet, the board shows the cat account at 100%, Kyle perks up, and Walter reacts late. The acting was staged by hand for this shot. Reused the exact approved `susan-australian-marlo.wav` as the source and saved the source hash, 17 Rhubarb mouth cues and acting times in `episodes/susan-reveal.json`.

Rendered in `santa-dev` with `python3 engine/render_susan.py susan-australian-marlo.wav susan-reveal.mp4 --shot episodes/susan-reveal.json`. FFprobe reported 133 frames, 1920×1080 at 24 fps, and AAC audio. Inspected the reveal and final reaction. Replayed from the saved cues and original WAV and verified identical decoded video and audio hashes.

## Walter Southern US drawl audition

Used Walter's existing Kokoro `am_michael` voice and the same pilot line. Tested a flatter vowel on “five” (`fˈɑv` in Kokoro's phoneme input), a slightly slower delivery at 0.89× and 0.90×, and the original 300 ms inserted pause. Saved `walter-southern-audition.wav` as a separate 4.40-second take and verified 14 Rhubarb cues. The audition is pending review.

The user rejected that audition and asked for a Tim Cook-style delivery. Rendered `walter-keynote-audition.wav` with `am_michael`, default pronunciation, a 650 ms explicit pause, a softer question, and slight reduction around 3.4 kHz. Verified it is a finite, unclipped 3.44-second mono 24 kHz PCM WAV. The keynote audition is pending review.

The user approved the keynote take. Recorded the reference WAV and reproducible delivery settings in `bible/characters.md`. Existing pilot visuals still use their original timed recording.

## S01E01 animatic dialogue track

Added `engine/render_table_read.py` and rendered `S01E01-animatic-audio.wav` in `santa-dev` with `--timing episodes/S01E01-animatic-timing.json`. Used Walter's approved keynote take, Kyle's line from the approved pilot, and Susan's approved Marlo reveal. Synthesized the remaining Walter and Kyle lines with their established voices. The timing file includes sample ranges for dialogue and named action holds. Where needed, distributed time across the visual holds to reach the 60-second episode floor.

Verified 12 spoken lines in screenplay order, nonoverlapping cue ranges, silent action holds, a sample-for-sample match for Walter's approved opening WAV, and 1,440,000 total samples at 24 kHz. The track is a dialogue and timing reference for the animatic. The action holds are ready for images and sound design.

## S01E01 full animatic

Rendered `S01E01-animatic.mp4` in `santa-dev` with `engine/render_animatic.py`, the saved dialogue WAV and timing JSON, and `--cues episodes/S01E01-animatic-cues.json`. Staged the four beats with the existing cutouts and office, adding the workstation tower, cat gallery, Susan's revenue board, and the kitten result. Acting and screen changes are hand-staged for this cut. A synthesized fan spins up during the closing hold. Rhubarb ran per line and the renderer saved all 12 cue lists with the source hashes so they can be reused on visual revisions.

FFprobe verified 1,440 frames at 24 fps, 1920×1080 H.264, and 60.00 seconds of video and AAC audio. FFmpeg decoded the complete file without errors. Inspected a frame from each beat, verified both source hashes and all 12 dialogue cue lists, and confirmed the MP4 is Git-ignored.

Moved Susan 32 SVG units right in the punchline shot to leave a clear gap beside Kyle. Reused the saved lip-sync cues to render `S01E01-animatic-revised.mp4`. Inspected the updated reveal frame, confirmed identical AAC bitstream hashes, and verified both cuts have 1,440 frames at 24 fps and a 60.00-second video duration.

## Local music and sound effects

Set up separate Python 3.12 environments in `santa-dev` under `/opt/audio-tools` for ACE-Step 1.5 Turbo and AudioLDM 2 via Diffusers. Both reuse the container's PyTorch 2.13.0+cu130 runtime after the duplicate CUDA library downloads proved slow. ACE-Step uses upstream commit `ca1e85fe9430179831e6bc6be790c332190a3866` and its frozen uv lockfile for application dependencies. AudioLDM 2 uses Diffusers 0.37.0 and Transformers 4.57.6. The installs live in the container's writable layer. Model weights download into the shared Hugging Face cache outside Git.

The [official ACE-Step 1.5 checkpoint](https://huggingface.co/ACE-Step/Ace-Step1.5) is MIT-licensed. The [AudioLDM 2 checkpoint](https://huggingface.co/cvssp/audioldm2) is CC BY-NC-SA 4.0 and is for local sound-effect auditions in this project. Verified driver 610.88 and 23,551 MiB of free VRAM on the RTX 3090 before installation.

Ran both generators offline on the RTX 3090 and verified that FFmpeg decoded both Git-ignored WAVs. ACE-Step produced `acestep-comedy-riff.wav` (10 seconds, 48 kHz stereo) with Turbo and seed 3090. Use `/opt/audio-tools/ACE-Step-1.5/.venv/bin/python` with the upstream [inference API](https://github.com/ace-step/ACE-Step-1.5/blob/main/docs/en/INFERENCE.md), the install directory as `project_root`, and `config_path="acestep-v15-turbo"`. The checkpoint directory links to the cached snapshot `19671f406d603126926c1b7e2adc169acbcade22`. The test disabled the optional 5 Hz LM.

AudioLDM 2 produced `audioldm2-fan-spinup.wav` (3 seconds, 16 kHz mono) in 20 steps with seed 3090. Use `/opt/audio-tools/audioldm2/bin/python` and pass a `GPT2LMHeadModel` loaded from the checkpoint's `language_model` subfolder as `language_model=` to `AudioLDM2Pipeline.from_pretrained`. The default pipeline load picked `GPT2Model`, which failed at prompt generation with this Transformers version. The verified run used CUDA float16, safetensors, and cached revision `c8e7e189d324425c05c4c2f81214041ef4107983`.

Started ACE-Step's Gradio UI in `santa-dev` with Turbo preloaded and the optional 5 Hz LM disabled for Custom mode. The `acestep-ui-local` Docker relay on `walter-pipeline` publishes the UI at `http://127.0.0.1:7860` on Windows. Verified HTTP 200 from Windows and inside the container. The earlier WAV test verified generation through the Python API.

## S01E01 music review cut

Mixed the user-selected `5d` intro over 0–10 seconds and `a4` outro over 50–60 seconds of the revised animatic. Lowered the intro before Kyle's first line and brought the outro forward after Walter's last line at 56.422 seconds. The mix uses the revised animatic's existing dialogue and fan track. FFmpeg decoded the complete Git-ignored `S01E01-animatic-music-review.mp4`. FFprobe reported 60.000 seconds for both streams, 1,440 video frames, and stereo AAC. The copied H.264 stream hash matched the revised animatic.

Added the user-selected `ba` riff as a quiet bed in `S01E01-animatic-music-bed-review.mp4`. FFmpeg detected tail silence below −42 dB from 8.487 seconds to the end. Trimmed the loop at 8.46 seconds, crossfaded repeats over 60 ms, and placed the bed at −26 dB relative to its source level from 9–51 seconds with fades under the intro and outro. FFmpeg decoded the whole cut. FFprobe reported 60.000 seconds on both streams and 1,440 video frames, and the copied H.264 stream hash matched the earlier review cut.

Extended the same trimmed loop across the 60-second cut in `S01E01-animatic-continuous-bed-review.mp4`. Used the saved dialogue timing to ramp between roughly −29 dB under lines and −22.5 dB in the gaps, relative to the source riff. Kept the bed around −32 dB during the opening and final fan hold. Mixed over the intro/outro review cut. FFmpeg decoded the full file, FFprobe verified both streams at 60.000 seconds, and the H.264 stream hash matched the prior review cuts.

The user reported that the background loop was inaudible in pauses. Measuring 11–13 seconds in the earlier mix confirmed digital silence at the meter's floor. Built the loop and gain ramps in sample space and mixed them over the intro/outro cut in `S01E01-animatic-pause-music-review.mp4`. The bed now runs at about −10 dB in pauses and −29 dB under dialogue relative to the source riff, with the lower gain also used for the opening and final fan hold. Measured −27.0 dBFS mean and −11.2 dBFS peak in the same pause in the rendered file. Verified complete decode, 60.000 seconds on both streams, and the matching H.264 bitstream hash.

Softened the background music transitions in `S01E01-animatic-soft-music-review.mp4` with eased 550 ms fades before lines, a 280 ms hold after lines, and eased 950 ms fades back up. Overlapping fades keep the bed down in short gaps. Retained the prior gain targets and verified −26.8 dBFS mean during the 12.1–12.7-second pause. The cut decoded fully and both streams ran 60.000 seconds. The H.264 bitstream hash matched the previous cut.

Changed the workstation count to four GPUs in the S01E01 draft, monitor artwork, dialogue timing, and lip-sync metadata. Synthesized Kyle's and Walter's updated lines with their existing Kokoro voices in `santa-dev`. Both takes fit their original slots at native length. Rhubarb generated 16 and 24 mouth cues respectively. Verified the dialogue WAV's PCM matched the earlier performance outside the two changed slots. Re-rendered the animatic and reapplied the 5d intro, a4 outro, and softened ba music bed. FFmpeg decoded the complete `S01E01-animatic-four-gpus-review.mp4` and FFprobe verified 1,440 frames and 60.000 seconds for both streams.

Added four staggered blinking workstation indicators in `engine/render_animatic.py`, with one dimming every half second. Rendered `S01E01-animatic-four-lights-review.mp4` from the saved lip-sync cues and copied the previous review cut's AAC stream. Verified each light dimmed in sequence by sampling rendered frames, confirmed matching AAC hashes, and decoded the full 60-second cut.

Copied the approved cut byte-for-byte to `output/S01E01-Return-On-Investment.mp4`. Added `engine/render_s01e01_final.py` to verify the four approved local audio inputs, render from saved lip-sync cues, and apply the intro, outro, and eased background mix. Documented the command and local inputs in the README. The end-to-end rebuild in `santa-dev` matched the approved export's decoded video hash and 60.000-second stream durations. The independently encoded audio hash differed, with a mean residual of −56.1 dBFS against the approved export. Generated audio and video are Git-ignored.

Drafted English, standard German, and neutral Latin American Spanish SRTs from the saved dialogue and mouth cues. Each has 14 cues covering all 12 spoken lines, with Walter's price and cat question split at the pause and a cue for the closing fan spin-up. Muxed them into `output/S01E01-Return-On-Investment-subtitle-review.mp4` as selectable `mov_text` tracks. The MP4 marks English as the default. Verified each extracted track matches its SRT text and timing, verified all language tags, and confirmed matching audio and video bitstream hashes against the approved cut. Translation wording is open for review.

Promoted the verified subtitle mux to `output/S01E01-Return-On-Investment.mp4` after confirming its audio and video bitstream hashes matched the previous final export. Updated `engine/render_s01e01_final.py` to embed the three SRT files by default. The end-to-end test in `santa-dev` produced 60.000-second audio and video streams and subtitle tracks tagged `eng`, `deu`, and `spa`.

Moved eight S01E01 review MP4s into `review/` beside `output/`. Verified their hashes after the move and confirmed the final export in `output/` retained its hash.

Added the approved subtitled `output/S01E01-Return-On-Investment.mp4` to Git at the user's request. FFprobe verified the 60-second picture and audio and the three subtitle language tags.

## S01E02 Chip audition

Rendered `review/S01E02-Chip-audition.mp4` in `santa-dev` with `python3 engine/render_chip_audition.py review/S01E02-Chip-audition.mp4`. Staged Kyle asking to use the restroom and Chip approving the request on condition that he clock out first. The provisional Chip cutout follows the labeled tracked robot in the original office prop sheet, with a cyan display and an antenna lamp that goes amber before the reply and bright red on speech. Auditioned Kokoro `am_onyx` at 0.94× with a band-limited, lightly modulated voice. Kyle uses his existing voice and rig. Rhubarb generated 14 Kyle cues and 26 Chip cues. Inspected a frame during Chip's reply and verified full FFmpeg decode, 1920×1080 at 24 fps, and 172 frames (7.17 seconds). The audition is Git-ignored and the Chip design and voice are pending review.

The user approved Chip’s audition. Recorded the cutout, voice settings, and status-light behavior in `bible/characters.md` for S01E02.

## S01E02 — Chief Executive Algorithm

Produced `output/S01E02-Chief-Executive-Algorithm.mp4` in `santa-dev` using the season outline, the new scene draft and `engine/render_s01e02.py`. Staged Chip removing Kyle from the org chart, appointing itself CEO, and Susan reporting triple projected profit. Used the established Kokoro voices for Kyle, Walter, and Chip and Piper Marlo for Susan. Reused the approved 172-frame Chip audition for the closing exchange and the S01E01 intro, outro, and softly ducked music bed. The staging was authored for S01E02.

Verified the entire output decodes, 1920×1080 at 24 fps, 1,440 frames, 60.000 seconds, and English, German, and Latin American Spanish subtitle tracks. Each of the three embedded tracks round-tripped to its 16-cue SRT with matching text and times. Inspected rendered frames for the four beats and checked the revised profit board after the polish pass. The local episode MP4 is Git-ignored.

Added `engine/produce_episode.py` as the command-line entry point for S01E01 and S01E02. Tested alternate outputs end to end in `santa-dev`. FFprobe verified 60.000 and 60.250 seconds respectively, with all three subtitle tracks in both exports. Verified that default invocations protect existing episode files, the alternate S01E02 render leaves the canonical SRTs intact, and an episode without a registered renderer is rejected.

## S01E03 — Hallucination as a Service

Added scene-plan discovery to the production command and rendered S01E03 from `episodes/S01E03-scenes.json` using `engine/render_scene_plan.py`. The plan contains the cast positions, acting directions, reaction holds, monitor cards, line-relative reveals, dialogue, and translations. The renderer reuses the four approved voices and rigs, the office set, and the series music mix. The investor's offer appears on the office monitor. The plan and screen text were authored for this episode.

Ran `python3 engine/produce_episode.py S01E03` in `santa-dev`. FFmpeg decoded the full Git-ignored export. FFprobe verified 60.000 seconds, 1,440 frames at 24 fps, and all three selectable subtitle tracks. Each track's 15 cues round-tripped with matching text and timing. Inspected frames for the opening, zero-customer reveal, funding offer, and closing valuation. The scene-plan renderer currently supports the office and recurring cast.

## Automatic scene-plan generation

Added `agents/generate_scene_plan.py` to turn a season-bible episode ID into a schema-constrained office scene plan with local GPT-OSS. It preserves the bible's title and runtime floor, assembles deterministic cast layouts and monitor cues, and validates the result against the renderer's shared scene-plan rules. The command protects existing plans and supports an alternate output path. The cached [Unsloth GPT-OSS 20B GGUF model card](https://huggingface.co/unsloth/gpt-oss-20b-GGUF) lists Apache 2.0.

Restarted the existing `walter-llm` service and generated the first S01E04 plan from the outline. Initial requests received HTTP 503 while the service loaded its weights, and two subsequent completions hit the token limit before the third completed. The first cut rendered through `engine/produce_episode.py` to `review/S01E04-generated.mp4`. FFprobe verified 1920×1080, 24 fps, 1,440 frames, and 60.000 seconds of H.264 and AAC, with English, German, and Latin American Spanish subtitle tracks. FFmpeg decoded the full cut and extracted eight subtitle cues per language matching the plan. Inspected the invoice scene. The first plan has 65 spoken words and relies on longer silent holds to meet the runtime floor.

Derived minimum turn counts from the outline's beat lengths and included those counts in both the prompt and schema. With the revised prompt and low reasoning effort, the generator returned four scenes and 105 spoken words across 12 turns on its first attempt. Saved that model output as `episodes/S01E04-scenes.json` and rendered it with `engine/produce_episode.py S01E04 --output review/S01E04-generated-paced.mp4` with Hugging Face offline mode enabled. Verified a full FFmpeg decode, 60.000 seconds of picture and audio, 1,440 frames at 24 fps and 1920×1080, and all 12 cues matching the plan in each subtitle track. The review cut is Git-ignored. Verified that the generator protects the saved plan, the production CLI discovers it, and the shared validator accepts S01E03. The draft's closing line and German subtitle wording need editorial review.

Copied the requested S01E04 cut to `output/S01E04-The-Cloud-Has-a-Silver-Invoice.mp4`. Verified its SHA-256 matches the paced review cut and confirmed the export is Git-ignored.

## Episode exports for GitHub

Selected the four local S01E02–S01E05 MP4s in `output/` for GitHub at the user's request. Confirmed each file is present and under 3 MB. The S01E01 final export is already tracked.

## S01E05 Susan dialogue review

Compared Susan's two lines in the original mix against fresh Piper Marlo takes with the scripted and simplified punctuation, and against a Kokoro `af_bella` audition. Saved the comparison as `review/S01E05-Susan-voice-comparison.wav`. Whisper misheard several words in the original accounting line and transcribed every word of the simplified Marlo audition correctly. It heard “pleas” in the Bella audition. Kept Susan's approved Australian voice and normalized apostrophes and paired smart quotes in Piper input. The screenplay and subtitle text retain their punctuation.

Added the optional `--check-dialogue` pass to scene-plan production using local faster-whisper 1.2.1 and the MIT-licensed English small.en model. It checks each dry take against the screenplay before lip sync. Based on the mixed-audio test, the final checker flags even a one-word mismatch.

Rendered `review/S01E05-Prompt-Engineering-voice-review.mp4` via `engine/produce_episode.py S01E05 --check-dialogue` with local model caches. The initial 20% word-edit threshold flagged none of the 12 dry lines. FFmpeg decoded the whole cut and FFprobe verified 60.000 seconds, 1,440 frames and English, German and Spanish subtitle tracks. In the new mix Whisper correctly transcribed the closing line and heard “players” for “please” in the accounting line at 30 seconds. The review cut is ready for a listening check. The original export remains available.

Enabled dialogue checking by default for scene-plan renders, with `--no-check-dialogue` as an opt-out. Verified command routing for the default invocation, both explicit flags, and the legacy S01E02 renderer. Both changed scripts passed Python compilation.

## Interactive Web Studio

Selected S01E03 for the initial browser target because its completed episode has a validated office scene plan. The scene plan and sample-timed dialogue cues are the common inputs. The MP4 and browser exporters now share voice preparation, Rhubarb timings, frame-state selection, cast rigs, office and monitor artwork, and music mixing. The web exporter deduplicates the SVG layers and records frame-indexed changes. The dependency-free browser player assembles those layers and follows the mixed audio clock. Earlier episodes with bespoke renderers need adapters to use this player.

Built `web-build/S01E03` in `santa-dev` using offline model caches. The 24 fps timeline covers 1,440 frames with 322 SVG layer changes. FFprobe and a full FFmpeg decode verified the 60-second AAC soundtrack. Headless Edge loaded the package under a nested URL and passed play, pause, forward and backward seek, repeatable scene selection, restart, end and replay, and the narrow-screen 16:9 layout. The first seek test exposed Python's static server's lack of byte-range support. Fetching the short soundtrack into a browser Blob made seeking work there. The dialogue checker flagged Chip's composite-customer line and Susan's “Those are real, Chip.” line for listening.

Re-rendered S01E03 to a separate MP4 through the existing production command. FFprobe verified 1,440 H.264 frames, 60 seconds of AAC audio, and English, German, and Spanish subtitle streams. The next milestone is to validate character replies from local Ollama against the existing cast and acting rules, synthesize them with the same voice and lip-sync functions, and serve them through FastAPI. After that, add director turn selection and session memory, then record the timed performance and audio for repeatable browser playback and MP4 export. The pilot's performance archive is an existing recording format to evaluate for that step.

### Season 1 browser exports

Generated S01E01, S01E02, S01E04, and S01E05 alongside the existing S01E03 under `web-build/`. S01E01 reuses the hash-verified dialogue and lip-sync cues and the original animatic staging and fan mix. S01E02 shares its draft staging with the MP4 renderer and rebuilds the closing audition with its original rig and voice settings. S01E04 and S01E05 use the scene-plan exporter and fresh dialogue. The S01E05 transcription check flagged Susan's closing line for listening after it heard “this year” in place of “this your.”

Parsed every SVG layer change and decoded all five AAC soundtracks end to end. Audio and animation durations matched for every package. S01E02 runs 60.250 seconds and the other episodes run 60.000 seconds each. Headless Edge opened all five under nested static URLs and passed play, pause, forward and backward seeking, repeatable scene selection, restart, and the 16:9 aspect ratio.

### Browser subtitles and season index

Added a CC selector with English, German, Latin American Spanish, and Off. The player draws the selected cue from the same audio clock it uses for the animation. The browser exporter uses the pilot's approved SRT files and generates the other episodes' cues from the exact browser performance timing using the shared subtitle writer. The season index reads a packaged copy of the season bible and links packages as they become available.

Refreshed all five local packages. The pilot's picture timeline matched the previous data, and its soundtrack had the same SHA-256 hash. S01E02–S01E05 used regenerated browser picture and audio, with the previous browser timelines and soundtracks backed up in the Windows temporary directory. The refreshed episodes each run 60.000 seconds. FFmpeg decoded all five soundtracks in full. Validated cue ranges and matching cue counts across all three languages per episode. Headless Edge verified five episode links and seven pending entries under a nested static URL, then verified all three subtitle choices, forward and backward seeking, restart, and Off on all five players.

Added direct disk playback for the season index and episodes. The exporter packages JavaScript copies of the episode manifests and a season index derived from the bible and available browser exports. The disk player loads the adjacent soundtrack as local media. Refreshed the five existing packages using their saved data. Headless Edge and Firefox verified the five links, seven pending entries, local audio loading, and caption selection and seeking across all five episodes. Firefox also passed the same checks over HTTP.

Prepared a GitHub Actions workflow to publish the tracked browser build as the Pages site root. The workflow runs when the browser build changes on `master` and supports manual runs. Checked the artifact entry point and all five tracked episode soundtracks locally. Deployment requires selecting GitHub Actions in the repository’s Pages settings.

### iPad Safari playback startup

Enabled Play as soon as the soundtrack source is assigned so a tap can start playback even when the browser defers metadata. Seek and Restart still wait for metadata. The player uses the native soundtrack URL on hosts that return partial content and keeps the Blob fallback for simple HTTP servers. Confirmed the live Pages custom domain returns HTTP 206 and `audio/mp4` for the pilot soundtrack.

Updated the exporter templates and all five published package copies locally. Headless Edge passed play, pause, seek, and restart for each episode over range-capable HTTP with media preloading disabled, simple HTTP with the Blob fallback, and direct disk URLs. Physical iPad Safari verification and deployment are pending.

### M6 Mac mini migration audit — 2026-12-20

Local master matched GitHub at d48b212 before this log entry. All 12 tracked differences disappeared when ignoring CR at line endings. Preserve the untracked local files. Apple M6, 32 GiB, macOS 27.2.1 arm64. FFmpeg 9.1 encoded two 1080p H.264 frames. FFprobe reported 60 seconds for all five MP4s and five browser soundtracks. Pilot dialogue and three music hashes matched. The santa-dev Python 3.12 environment validated S01E03–05 plans but lacks SoundFile and Kokoro. Default Python 3.15 also lacks jsonschema. No rsvg-convert, rhubarb or espeak-ng on PATH.

Ollama 0.40.13 lists gpt-oss:20b (local license Apache 2.0). Local /v1/chat/completions rejected the missing model field. An in-memory Walter test with the model and low reasoning timed out after 120 seconds. A short prompt also timed out after 15 seconds and ollama ps showed no loaded model afterward. Verify model loading before episode generation. Configure the four clients for a selectable model and base URL, use a uv Python 3.12 environment, and resolve Piper from HF_HUB_CACHE or HF_HOME including the production wrapper. Found Kokoro, Marlo and small.en files under /Volumes/BadSea/HuggingFace/hub. No synthesis or full render tested. No installs or runtime changes.

Mac environment follow-up. Use the existing ai-studio Conda environment from conda.txt. In the Codex shell activation set CONDA_PREFIX but left Homebrew Python first. Prepending "$CONDA_PREFIX/bin" selected Python 3.12.16 and the scene generator help passed. Renderer import stops at missing soundfile. Kokoro is also absent. No packages installed.

### Mac dependency installation — 2026-12-20

Installed SoundFile 0.14.0, Kokoro and Misaki 0.9.4, spaCy en_core_web_sm 3.8.0, Piper 1.8.0 and faster-whisper 1.2.1 into ai-studio via uv. PyAV 19.1.0 rejected Whisper's metadata_errors argument. Installed av==16.1.0 and confirmed the project's uv run selected it with UV_PYTHON set to the Conda interpreter. uv pip check passed for 243 packages. Homebrew installed librsvg, espeak-ng and Boost. The upstream Rhubarb 1.14.0 Mac binary was Intel-only. Built the official source for ARM64 and linked ~/.local/bin/rhubarb to ~/.local/opt/rhubarb-1.14.0/rhubarb.

With HF_HOME=/Volumes/BadSea/HuggingFace and HF_HUB_OFFLINE=1, synthesized all three Kokoro voices and Susan via the project's marlo function with the explicit cached checkpoint. Whisper transcribed Walter's “It worked yesterday.” correctly. Rhubarb generated 12 cues and rsvg-convert rendered a 1920×1080 Walter frame. Temporary test artifacts stayed outside Git. The Linux Piper default and Ollama integration still need Mac configuration. No full episode render attempted.

### Native Mac model verification — 2026-12-20

With no models initially listed by ollama ps, gpt-oss:20b passed tests/check_walter_director.py in 4.76 seconds using the shared 600-second timeout. The optional MLX Gemma 4 E2B 4-bit model generated 16 tokens offline. With HF_HOME=/Volumes/BadSea/HuggingFace and UV_PYTHON set to the ai-studio interpreter, render_scene_plan.voice produced non-silent audio for Walter, Kyle and Chip via Kokoro and Susan via the default Marlo Piper checkpoint. The offline run required access to the uv cache. CPU int8 faster-whisper small.en transcribed Walter's “It worked yesterday.” exactly.

Reviewed go.ps1, the Python production launcher and repository references. Docker appears only in historical notes and audit instructions. The tested models ran natively. PowerShell was unavailable on this Mac, and no full episode was rendered.

### Bash launcher — 2026-12-20

Converted the sole PowerShell launcher go.ps1 to executable go.sh and updated README examples. Bash syntax and nine stubbed Python launch tests passed on macOS from outside the checkout, covering the default episode, lowercase IDs, dedicated renderers, existing and missing plans, invalid arguments and child exit codes. No episode generated or rendered. WSL remains untested.

### Native macOS episode render — 2026-12-20

No WSL-specific production step remains. Updated README and go.sh to support separate output paths and default UV_PYTHON to the active Python. Checked Bash syntax and six argument cases. Ran ./go.sh s01e05 --output /tmp/mac-episode.TS4bWS/test.mp4 on macOS using ai-studio, cached models and offline uv/Hugging Face settings. The existing plan rendered all four scenes with 0 of 12 lines flagged, 111 unique frames and 1,440 total frames over 60 seconds. ffprobe confirmed 1920×1080 H.264, AAC and English, German and Spanish subtitle streams. Full audio/video decode passed. Standard exports untouched. No new plan or music generated.

### S01E00 autonomous pilot V1 — 2026-12-21

Tested Walter and a Kyle reply offline, then ran four independent character histories and a hybrid director sharing cached mlx-community/gemma-4-E2B-it-4bit. Replaced the repetitive spreadsheet scenario with a bakery client. Preserved the 21-turn transcript, translations, validated plan, raw generations and 32 casting takes under pilots/S01E00/mlx. See [run instructions](docs/agent-architecture.md) and [benchmark and review](docs/casting-report.md). Added an optional actual-duration cap to the renderer.

Four unittest cases passed including S01E03–05 plan validation. Rendered output/S01E00-Meet-the-Team.mp4 offline with 187 unique frames, 2,403 total and 100.125 seconds. Checked opening frame, full FFmpeg audio/video decode and FFprobe H.264 1080p, AAC and English, German and Spanish subtitle tracks. Five Whisper flags need listening review. Closing joke and character consistency need refinement. No Apple provider work. Video ignored by Git.

### S01E00 second cut — 2026-12-21

Refined character prompts, limited stale private directions and focused the director on one missing Cancel button. Added speaker balancing, a two-turn closing exchange and a reaction beat. Selected seed 35 and regenerated the ending, choosing Walter's stare from local alternatives. Saved the new plan, logs and benchmark under pilots/S01E00/refined. Original cut and standard subtitles preserved.

Six tests passed including both plan round trips. All 32 casting takes validated on first call. Rendered output/S01E00-Meet-the-Team-Take2.mp4 at 90 seconds, 2,160 frames and 162 unique frames. Confirmed 1080p H.264, AAC and three subtitle streams, full audio/video decode and all 20 English lines including the selected ending. Eight Whisper flags remain for listening. See docs/casting-report.md for timings and editorial choices.

### S01E00 listening animation — 2026-12-21

Replaced the shared blink flag with staggered three-frame blinks and deterministic eased listening gestures in the MP4 and browser scene-plan paths. Susan shifts her paper, Walter tilts his head and adjusts his arms, Kyle nods and Chip tips his display. Speech and authored gestures reserve time on each rig.

Rendered output/S01E00-Meet-the-Team-Idle.mp4 from the refined plan, preserving Take 2. Full decode passed, 1080p, 90 seconds, 594 unique frames versus 162 before. Measured eye whites across 2,160 decoded frames in each cut. Overlapping closed eyes dropped from 60 frames to zero. Susan and Walter blinked 15 times each and Kyle 17. Ten tests passed. All three subtitle texts matched Take 2. Audio was resynthesized and timings differ. Skipped repeat Whisper review. Browser layer parity tested, no browser deployment.

### S01E00 web build — 2026-12-21

Ran python engine/export_web_episode.py pilots/S01E00/refined/S01E00-scenes.json --no-check-dialogue offline. Added the pilot to the local and HTTP season listings without changing the bible or rebuilding S01E01–05. The web-build/S01E00 package has a fresh 90-second AAC performance, 87 SVG fragments and 910 layer changes. Full audio decode passed. Verified all subtitle text against the plan, no simultaneous blinks, and all six rendered IDs. Simulated seeking through 2,160 frames, 60 subtitle cues and restart in Node. Safari control timed out twice, so native playback remains unconfirmed. No deployment.

### Additional Ollama smoke test results — recorded 2026-12-22

On December 20, a native gpt-oss:20b request reported 118.5 seconds loading. Ollama showed 100% GPU and 32,768 context during the subsequent scene test. Walter passed cue validation. An alternate S01E05 plan in a temporary directory passed structural checks on the first attempt with four scenes and 12 turns. Its 69 spoken words fell short of the prompt’s 110–145 target. The existing episode was preserved.

### Live office Phase 1 — 2026-12-25

Added python -m agents.chat and web/chat.* with local MLX, pilot SVG idle rigs, captions, individual targeting and director-ordered rounds. Each browser tab supplies its own last 20 messages over loopback HTTP. Interrupt drops outstanding replies but does not stop active Metal computation. Chat disables raw inference logs. See docs/agent-architecture.md.

13 Python tests and Node simulated interrupt/reset/caption checks passed. Fetched HTML, CSS, JS and stage via HTTP. Live offline GPU test returned Walter, Kyle, Susan and Chip in order on a GPU question and a separate directed Chip response on promotion. Browser access host unavailable, so visual playback remains unverified. No speech or microphone in this phase.

### Chat LAN binding — 2026-12-25

Added optional --host 0.0.0.0 to agents.chat and matched browser origins to the accepted socket's numeric IPv4 address and port. Default remains loopback. Use only on trusted networks (no authentication). CLI help and 13 tests passed. LAN playback untested.

### Live office Phase 2 — 2026-12-25

Reused production Kokoro and Piper voices, FFmpeg processing and Rhubarb 1.14.0. Checked Kokoro Apache 2.0 and Marlo CC BY 4.0 model cards. Added temporary WAV and cue generation, SVG mouth poses, Web Audio timing, one-reply lookahead, interruption and captions fallback. No media stored in Git. Restart the chat server and reload the page. See docs/agent-architecture.md.

All four fixed-line recordings were non-silent with cues inside audio bounds. Fixed an HTTP request variable error found during integration. 14 Python tests and both Node control and speech simulations passed. Temporary offline MLX HTTP run returned Walter, Kyle, Susan and Chip with 16/36/26/24 mouth cues. Generation seconds versus audio seconds were 2.59/2.34, 1.85/4.09, 3.05/3.61 and 2.04/3.56 after speech warmup. First response exceeded the two-second target. Native browser access unavailable, so audible quality, visual sync and LAN playback still need human review.

### Meeting chat scrollback — 2026-12-25

Isolated the chat panel from stage sizing, contained scrolling, bounded caption height and preserved the reader’s position during replies. Jump to latest restores automatic following. History stays in tab memory until reset or reload. Both Node suites passed, including simulated scrollback and return to live. Browser layout not visually verified. Restart agents.chat to reload cached web assets.

### Chat favicon — 2026-12-25

Added a pixel-art Chip favicon to the live office and its server routes. Verified six ICO sizes from 16 to 256 pixels by decoding and comparing pixels. All 14 Python tests passed.

### Character Studio — 2026-12-25

Added /studio on numeric loopback for four actor profiles and Director cues, draft auditions, saved-versus-draft comparison, replay, undo and default restoration. Live meetings read the saved profiles per request. Overrides are ignored by Git. Shared the stage and audio clock with the meeting. Added cross-character repetition checks after Chip echoed Walter in the first audition. Preserved the original bible, pilot generation defaults and approved voices. See docs/agent-architecture.md.

18 Python tests and three Node simulations passed. Two temporary offline Metal HTTP runs each returned four solo auditions and a directed four-person exchange with WAV and Rhubarb cues. Verified the unsaved Walter change stayed isolated. Saved profile tests used temporary storage. Native browser access unavailable, so visual layout and audible playback remain unverified. No persistent viewer memory or changing emotional state added.

### Character Studio LAN access — 2026-12-25

Enabled Studio links, profiles, saves and auditions on numeric private IPv4 addresses. Retained loopback, Host and POST origin checks. All reachable private LAN users can edit. 18 Python tests and three Node suites passed. Temporary HTTP test on the Mac's own LAN IP with isolated profiles and mock actor verified page load, save, readback, audition and rejection of a foreign origin. No second device tested.

### Episode Studio — 2026-12-25

Added /episodes to the existing chat server on loopback and private LAN. The browser edits original drafts and meeting adaptations, auditions a table read, previews SVG lip sync and starts isolated background renders. Agent and viewer-directed writing use the saved character and Director profiles. Single-writer mode uses the same MLX backend. See README.md. The original CLI, artwork, season guide and existing exports remain in place.

24 Python tests and four Node suites passed, including simulated meeting transfer, table read, animation preview and cast selection. Temporary real HTTP server tested writing, audio, cuts, download and a 12-line S01E06 render in 60 seconds of screen time. Four Whisper flags. A shorter test produced 33.875 seconds for a 30-second minimum. An initial temporary launcher's interrupted run left only an ignored partial job. Native browser automation was unavailable.

The first full script continued talking through the silent ending. Updated guided pacing to use beat times and reserve the silent outro. Edited a 14-line sample under output/studio/S01E06-8aa21240d90749629d00436d59786db4/. Preserved the raw render and remuxed revised German and Spanish subtitles as Terms-and-Conditions.mp4 with reviewed-plan.json. Confirmed 60 seconds, 1,440 frames, full FFmpeg audio/video decode, H.264 1080p, AAC, and 14 cues each in English, German and Spanish ending at 54.072. Whisper flags at 20.46, 25.83, 46.78 and 50.65 seconds still need listening. A trial translation prompt using the previous line duplicated dialogue, so kept isolated translation. Review machine translations before publication.
