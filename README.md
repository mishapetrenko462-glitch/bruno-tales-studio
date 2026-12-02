# Bruno Tales Studio

A free-first, cloud-based production pipeline for English-language children's cartoons.

## Canonical creative settings
- Bruno: the exact user-approved reference image — fluffy caramel-brown teddy bear, large dark-brown eyes, cream muzzle, teal collared shirt, khaki safari vest with pockets, brown backpack straps and brass compass pendant.
- Narrator: Piper `en_US-bryce-medium`, warm male American English storybook voice.
- Story language: English (en-US).
- No n8n. The computer does not need to stay on.

## Current cloud pipeline
1. GitHub Actions starts daily at 06:00 UTC or manually via `workflow_dispatch`.
2. llama.cpp runs Qwen3 1.7B locally on the public GitHub runner to write a new story.
3. The writer selects from 42 curated, distinct story plans, checks earlier episode titles and plot similarity, retries invalid model output, and has a deterministic fallback story for the chosen plan.
4. Story JSON is validated for five scenes and 65–85 spoken English words, then committed to `stories/` so later episodes can avoid repeating previous plots.
5. Piper generates male English narration and subtitles with the en_US-bryce-medium voice.
6. The approved Bruno reference image is restored from its checked-in text parts and used intact in the scene art. It is not cut out or repainted.
7. Pillow creates five vertical scene cards with the same full reference image, scene titles and English narration captions; FFmpeg adds gentle camera zoom motion and the Bryce narration.
8. GitHub Actions uploads the story, WAV, SRT and MP4 artifact for seven days.

## Important visual limitation
The exact approved Bruno appearance is preserved by reusing the supplied reference image unchanged. This provides visual consistency but does not create new poses, facial expressions, character actions, or full 3D animation. Scene changes currently come from framing, background treatment, titles, captions and camera motion.

## Production limits
- The current automated output is one narrated vertical Short. Long-form episodes and YouTube publishing are not yet enabled.
- The 42-plan catalog is the current no-repeat reserve; extend it with new original ideas before it is exhausted.
- Public repository code is visible to anyone. Secrets must never be committed. YouTube OAuth has not been configured.
- The Qwen3 model runs locally on the runner; no paid hosted AI API is called.

## Local validation / render
```bash
python -m pip install -r requirements.txt
python scripts/validate_episode.py stories/episode_001.json
python scripts/render_episode.py stories/episode_001.json --output output/episode_001
```

Only publish material for which you own or have the necessary rights.
