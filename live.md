# Artificially Intelligent — Autonomous Character Pilot

## 1. Project context

Repository:
https://github.com/PreussLabsLLC/Artificially-Intelligent

Current project status:
https://github.com/PreussLabsLLC/Artificially-Intelligent/blob/master/progress.md

Artificially Intelligent has evolved into a working local animated sitcom production pipeline. All media generation is now performed locally on the Apple Silicon M6 Mac mini with 32 GB unified memory.

The next milestone is to transition from centrally generated screenplays to autonomous, personality-driven character agents.

Longer-term applications of this technology include:

- Artificially Intelligent LIVE — interactive sitcom.
- Living Books — interactive children's stories.
- Triolingo — multilingual conversational language training.
- LivingStage — a reusable interactive character platform.

Do not implement these additional products yet. Keep them in mind when designing reusable interfaces.

## 2. Objective

Create S01E00, an introductory pilot titled **Meet the Team**, in which the four existing characters introduce themselves and interact autonomously.

Unlike previous episodes, the dialogue should emerge from interactions between individual character agents rather than from a single screenplay-generation prompt.

The resulting dialogue should be convertible into the existing production pipeline's screenplay format and rendered using the established character rigs, voices, animation, subtitles and audio infrastructure.

Target duration: 90–120 seconds.

## 3. Inspect the existing repository

Before making changes:

- Read progress.md, README.md, existing character definitions and episode specifications.
- Identify the existing screenplay schema.
- Identify the current LLM, TTS, lip synchronization and rendering interfaces.
- Reuse the established character personalities, relationships, voices and visual assets.
- Check the current Git working tree and preserve unrelated local changes.
- Avoid introducing unnecessary dependencies or replacing working production components.

Treat the existing repository as the authoritative source for character details and production interfaces.

## 4. Character agents

Implement four independent agents:

### Walter

Veteran software engineer. Technically competent, skeptical of technological hype, sarcastic, fond of established technologies.

His humor comes from experience, understatement and frustration with unnecessary complexity.

### Kyle

Enthusiastic AI advocate. Optimistic, excitable, attracted to new technologies and unnecessarily elaborate solutions.

His humor comes from overconfidence, buzzwords and ambitious proposals.

### Susan

Pragmatic financial and operational manager. Organized, commercially minded and concerned about the cost of everybody else's ideas.

Her humor comes from confronting technological enthusiasm with financial reality.

### Chip

Artificial intelligence with managerial ambitions. Literal, bureaucratic, analytical and occasionally oblivious to human social conventions.

Its humor comes from applying internally consistent but absurd optimization objectives.

Each agent must have:

- A unique system prompt.
- Independent conversation history.
- Character-specific knowledge and relationships.
- Individual goals and motivations.
- Access to relevant shared scene context.
- Configurable inference provider and model.
- Structured dialogue output.
- Existing voice and animation identifiers.

An agent should speak only for its own character. It must not invent dialogue on behalf of the other characters.

Initially, agents may share the same underlying model instance. Separate model weights are not required.

## 5. Director agent

Implement a director responsible for orchestrating the scene.

The director should:

- Establish the situation and dramatic objectives.
- Select the next speaker.
- Provide private instructions to individual characters.
- Maintain narrative continuity.
- Encourage character interaction and conflict.
- Prevent repetitive exchanges.
- Ensure all four characters receive an introduction.
- Manage pacing and episode duration.
- Recognize an appropriate comedic ending.

The director should normally not write dialogue for the characters.

For the first implementation, use a hybrid approach: deterministic orchestration and validation in Python, with LLM-generated narrative decisions.

Do not delegate hard limits or termination conditions exclusively to an LLM.

The director must be independently configurable so that a more powerful model can be assigned later.

## 6. Pilot scenario

Susan has decided that the company needs a promotional video introducing its employees and explaining what the company actually does.

She assembles Walter, Kyle and Chip in the office.

Each character has a private objective:

- Susan wants a professional promotional video that attracts customers.
- Walter wants to explain what the company actually does, without marketing nonsense.
- Kyle wants to impress viewers with the company's revolutionary AI capabilities.
- Chip wants to establish itself as an indispensable member of senior management.

Suggested dramatic progression:

1. Susan introduces the company.
2. Walter introduces himself.
3. Kyle introduces himself.
4. Chip introduces itself.
5. The characters disagree about the company's purpose.
6. Their disagreement escalates.
7. Susan attempts to salvage the promotional video.
8. End with a strong comedic punchline.

This is a narrative framework, not a predetermined screenplay.

Allow the agents to surprise us.

## 7. Version 1 — Small local LLM

Implement the first version using a lightweight local language model.

Preferred initial candidate:

- Gemma 4 E2B, 4-bit MLX.
- Reuse the previously tested local Walter persona configuration where available.
- Inspect the installed model cache to establish the actual model identifier.

Alternative candidates may include a small Qwen or Gemma model already available through Ollama.

Requirements:

- Entirely local inference.
- No commercial API dependency.
- No unnecessary model downloads.
- Share one loaded model across the four agents where practical.
- Maintain separate character histories and prompts.
- Make sampling parameters configurable.
- Measure response latency, token generation speed and memory consumption where available.

Use an independently configurable director model. Initially, the director may use the same lightweight model, with GPT-OSS 20B available as a comparison if already installed.

Prefer concise dialogue of one to three sentences per turn.

## 8. Version 2 — Apple Foundation Models

Implement a second inference provider using Apple's native Foundation Models framework on macOS.

Investigate the actual installed macOS version, SDK, hardware eligibility and available on-device models before selecting the API.

Requirements:

- Native Swift implementation using Apple's Foundation Models framework.
- Verify model availability at runtime.
- Establish independent language model sessions for each character.
- Support system instructions and persistent session context.
- Investigate native structured generation.
- Support streaming where practical.
- Measure latency and memory behavior.
- Record any content guardrail or role-play limitations.
- Ensure inference is performed on-device.

If multiple Apple model variants are available, make their selection configurable using documented APIs.

Do not assume that a particular Apple model variant is available simply because the hardware is recent.

Expose the Swift implementation to the Python orchestration layer through a small persistent local service or another suitable lightweight IPC mechanism.

Avoid launching a new Swift process and recreating the model session for every dialogue turn.

Both versions should use the same character definitions, director interface and screenplay exporter.

## 9. Provider abstraction

Design a minimal common inference interface.

Conceptually:

    generate(
        agent_id,
        system_prompt,
        conversation_history,
        scene_context,
        generation_options
    ) -> AgentResponse

Potential providers:

- MLX
- Ollama
- Apple Foundation Models
- OpenAI-compatible endpoints (future)
- Cloudflare Workers AI (future)
- Browser-based inference (future)

Only implement providers required for the current milestone.

Do not overengineer the abstraction.

## 10. Structured character responses

Use a validated intermediate representation similar to:

```json
{
  "speaker": "walter",
  "addressed_to": "kyle",
  "dialogue": "We used to call that a configuration file.",
  "emotion": "annoyed",
  "gesture": "eye_roll",
  "language": "en"
}
```

The available emotions and gestures must match the existing animation system.

Invalid or unsupported animation instructions should fall back to safe defaults.

Use native structured generation where supported. Otherwise, validate and repair model output with bounded retries.

## 11. Conversation orchestration

Implement a bounded conversation loop:

1. Initialize the scene and character sessions.
2. Ask the director to select the next speaker and objective.
3. Supply the selected character with relevant context.
4. Generate and validate the character response.
5. Append the response to the shared scene transcript.
6. Update character-specific conversation histories.
7. Evaluate scene progression and remaining duration.
8. Repeat until the scene ends or a hard limit is reached.
9. Export the transcript to the existing screenplay format.
10. Render the episode through the established production pipeline.

Support configurable limits for:

- Maximum dialogue turns.
- Maximum words per response.
- Maximum generation tokens.
- Maximum scene duration.
- Maximum inference time.
- Maximum validation retries.

Start with approximately 16–24 dialogue turns and adjust based on actual spoken duration.

## 12. Reader/viewer interaction

Although the first pilot is prerecorded, design the conversation loop so that external user input can be introduced between turns later.

For example:

```json
{
  "type": "viewer_message",
  "addressed_to": "walter",
  "message": "Why are debuggers still buggy?"
}
```

The director should eventually be able to incorporate this event into the ongoing scene.

For this milestone, a simple optional CLI interaction mode is sufficient.

No public web deployment is required yet.

## 13. Casting Studio benchmark

Create a small repeatable evaluation suite for comparing Version 1 and Version 2.

Use identical character definitions and test prompts.

Initial prompts:

- Why are debuggers still buggy?
- Chip has just been promoted to CEO.
- Susan has canceled the GPU budget.
- Kyle claims to have achieved AGI.
- Walter discovers that the company has migrated to JavaScript.
- The company needs a promotional video.
- Respond to criticism from another character without breaking character.
- Continue an extended conversation without repeating earlier jokes.

Evaluate:

- Personality fidelity.
- Humor and originality.
- Character consistency.
- Responsiveness to other characters.
- Dialogue brevity.
- Structured output reliability.
- Time to first token, where measurable.
- Total generation latency.
- Memory usage, where measurable.
- Guardrail interventions or refusals.

Preserve raw responses for human evaluation.

Do not rely exclusively on an LLM judge for comedy quality.

## 14. Suggested repository organization

Adapt the following to the existing repository structure rather than forcing a reorganization:

```text
agents/
    characters/
        walter.md
        kyle.md
        susan.md
        chip.md
    providers/
        mlx_provider.py
        apple_provider.py
    director.py
    conversation.py
    schemas.py
    screenplay_export.py

native/
    apple-foundation-models/

casting/
    prompts.json
    benchmark.py
    results/

pilots/
    S01E00/
        scenario.json
        transcripts/
        screenplays/

docs/
    agent-architecture.md
    casting-report.md
```

Reuse existing files instead of duplicating character definitions.

## 15. Deliverables

### Version 1

- Working local character agent framework.
- Four autonomous character agents.
- Configurable director.
- Complete pilot conversation transcript.
- Valid screenplay compatible with the existing renderer.
- Rendered S01E00 pilot.
- Casting benchmark results.

### Version 2

- Native Apple Foundation Models provider.
- Runtime availability diagnostics.
- The same pilot scenario performed using Apple's local model.
- Comparable transcript and screenplay.
- Rendered alternative pilot if generation succeeds.
- Casting benchmark results.

### Documentation

- Architecture overview.
- Installation and execution instructions.
- Model identifiers and configuration.
- Known limitations.
- Performance measurements.
- Comparison between the two implementations.
- Updated progress.md.

Keep both pilot versions so that we can compare the actual performances.

## 16. Acceptance criteria

The milestone is successful when:

- All four characters participate autonomously.
- Their personalities remain distinguishable.
- Characters respond meaningfully to one another.
- The director maintains a coherent scene.
- The conversation reaches a natural or bounded ending.
- Generated dialogue integrates with the existing media pipeline.
- The resulting pilot introduces all four characters.
- All inference and media generation run locally.
- Switching providers requires configuration changes rather than rewriting the agents.
- Existing episode production remains functional.

If Apple's Foundation Models framework is unavailable or unsuitable, document the blocker and preserve the working Version 1 implementation.

## 17. Implementation strategy

Proceed incrementally:

1. Inspect and document the existing architecture.
2. Implement the common agent interface.
3. Test Walter independently.
4. Add Kyle and test a two-character conversation.
5. Add Susan and Chip.
6. Introduce the director.
7. Generate the complete pilot transcript.
8. Integrate with the existing rendering pipeline.
9. Implement the Apple Foundation Models provider.
10. Run comparative casting tests.
11. Update documentation and project status.

Prioritize a working end-to-end implementation over architectural sophistication.

Do not push changes to the remote repository without approval.

The guiding principle:

**We are no longer generating dialogue for characters. We are creating characters that generate their own dialogue.**
