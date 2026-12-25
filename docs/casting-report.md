# Casting Studio · Version 1

On the M6 Mac mini, MLX Gemma 4 E2B 4-bit answered eight prompts per actor with seed 42 and temperature 0.8. All 32 lines passed validation on the first call. No obvious refusals appeared. Timings include prompt processing and exclude loading. Median first streamed chunk took 51 ms, median completion 231 ms and median generation speed 99.5 tokens/s. Peak MLX allocation was 3.02 GB. This measures accelerator allocations only.

Review [accepted lines](../pilots/S01E00/mlx/audition.json) alongside [raw responses](../pilots/S01E00/mlx/casting.jsonl). The final prompt recalls the preceding seven lines. It tests short-term repetition, with limited evidence about longer sessions.

| Actor | Reading of the takes |
| --- | --- |
| Susan | Returns to budgets consistently but objects to her own GPU cut. |
| Walter | Skeptical and concise. Too many abstract observations and few specific engineering jokes. |
| Kyle | Confident even when criticized. Borrows Walter's mug catchphrase on the JavaScript prompt. |
| Chip | Treats the promotion as deserved. The vocabulary overlaps with Walter's on debugging. |

## Pilot review

The first experiment became a repetitive argument about quantum spreadsheets. For the saved run, a bakery client gives the cast a shared problem. Susan has seven lines, Kyle six, Walter five and Chip three. The 61 inference calls including direction and translation took 25.0 seconds in aggregate with 3.30 GB peak MLX allocation. Chip's mixer setting of “maximum breakage” is a useful character moment. The disagreement drifts across too many incidents. Susan speaks twice before Kyle's weak closing callback. The ending is bounded by Python. Further work should test an earlier payoff and stronger continuity. Human comedy and translation review remain open.

Whisper flagged Susan's opening at 0.50 s and baker at 36.76 s, Walter's twelve at 20.11 s and contained at 59.50 s, and Kyle's flour at 94.50 s. These automatic flags need listening review. No Apple Foundation Models comparison has been run.

## Second cut · The missing Cancel button

The [second transcript](../pilots/S01E00/refined/transcript.json) follows a single dispute. Kyle packages the defect as Order-Lock Supreme. Susan worries about margins. Chip records a business loss as a success. Walter gets the last word. Walter has six turns, Susan and Kyle five each, and Chip four. The middle still repeats the dough joke, and Chip confuses a client with a vendor.

I chose the seed 35 performance from three takes with a 20-turn limit, 16 words per line and four retries. I regenerated the last two turns with shorter cues. For Walter's line I selected the third entry in alternates.jsonl, recorded at temperature 1.0, and supplied its German and Spanish translations. The raw log includes rejected endings. Render the saved plan for an exact dialogue replay. Generating again produces a fresh performance.

The [new auditions](../pilots/S01E00/refined/audition.json) used the original benchmark settings. All 32 passed on the first call. Median first chunk was 41 ms and median completion was 260 ms at 82.7 tokens/s median generation speed. Peak MLX allocation was 2.89 GB. The benchmark ran during media production, so speed comparisons are approximate. Chip now sounds more like an automated receipt. Kyle still turns too many setbacks into premium features.

Whisper flagged eight lines for listening. Check Susan at 0.87, 37.58, 60.63 and 80.16 seconds, Walter at 6.69 and 51.13, and Kyle at 11.42 and 21.93. Several flags involve spelling or product names. Susan's profit margin line at 60.63 had the largest mismatch.
