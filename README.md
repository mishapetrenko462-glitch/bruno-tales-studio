# Bruno Tales Studio

A free-first, cloud-based production pipeline for English-language children's cartoons.

## Canonical creative settings
- Bruno: match the user-approved reference image — fluffy caramel-brown teddy bear, large dark-brown eyes, cream muzzle, teal collared shirt, khaki safari vest with pockets, brown backpack straps, and brass compass pendant. Never use the former blue-shirt / green-scarf / yellow-backpack design.
- Narrator: Piper `en_US-bryce-medium`, warm male American English storybook voice.
- Story language: English (en-US).
- No n8n. The computer does not need to stay on.

## Current cloud pipeline
1. GitHub Actions starts on a daily schedule (06:00 UTC), manual dispatch, or relevant code/story changes.
2. llama.cpp runs the official Qwen3 1.7B GGUF model locally on the public GitHub runner to write a new story.
3. Story JSON is validated and committed to `stories/` so later episodes can avoid repeating previous plots.
4. Piper generates narration and subtitles.
5. FFmpeg renders a vertical MP4 animatic.
6. GitHub Actions uploads the story, WAV, SRT and MP4 as an artifact for seven days.

## Current limitations
- The current video visuals are generated placeholder storyboard cards, not finished AI illustrations or full character animation.
- The current automatic output is a narrated vertical Short. Long-form episodes and YouTube publishing are not yet enabled.
- Public repository code is visible to anyone. Secrets must never be committed. YouTube OAuth has not been configured.
- Public GitHub-hosted standard runners are free and unlimited under GitHub's published runner policy; model inference is local to the runner, not a paid hosted AI API.

## Local validation / render
```bash
python -m pip install -r requirements.txt
python scripts/validate_episode.py stories/episode_001.json
python scripts/render_episode.py stories/episode_001.json --output output/episode_001
```

Only publish material for which you own or have the necessary rights.
