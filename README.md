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
3. Story JSON is validated and committed to `stories/` so later episodes can avoid repeating previous plots.
4. Piper generates narration and subtitles.
5. The approved Bruno reference image is used intact in the scene art. It is not cut out or repainted.
6. Pillow creates five vertical scene cards with the same full reference image, scene titles and English narration captions; FFmpeg adds gentle camera zoom motion and the Bryce narration.
7. GitHub Actions uploads the story, WAV, SRT and MP4 artifact for seven days.

## Important visual limitation
The exact approved Bruno appearance is preserved by reusing the supplied reference image unchanged. This provides visual consistency but does not create new poses, facial expressions, character actions, or full 3D animation. Scene changes currently come from framing, background treatment, titles, captions and camera motion.

## Production limits
- The current automated output is one narrated vertical Short. Long-form episodes and YouTube publishing are not yet enabled.
- Public repository code is visible to anyone. Secrets must never be committed. YouTube OAuth has not been configured.
- The Qwen3 model runs locally on the runner; no paid hosted AI API is called.

## Local validation / render
```bash
python -m pip install -r requirements.txt
python scripts/validate_episode.py stories/episode_001.json
python scripts/render_episode.py stories/episode_001.json --output output/episode_001
```

Only publish material for which you own or have the necessary rights.
