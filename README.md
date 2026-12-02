# Bruno Tales Studio

A free-first, cloud-based production pipeline for English-language children's cartoons.

## Creative settings
- Bruno: cute little brown bear, blue eyes, blue T-shirt, green scarf, yellow backpack.
- Voice direction: warm, gentle, friendly male storybook narrator.
- Language: English.
- Target: one 30–60 second Short and one 5–10 minute episode, subject to free-runner capacity.
- No n8n. The computer does not need to stay on.

## Current stage
This starter validates story JSON and creates a visual animatic with FFmpeg. It currently uses generated placeholder artwork and has no narration or YouTube upload yet. Automated image generation, voice synthesis, and hosted AI are not assumed to be unlimited or free.

## Run locally
```bash
python -m pip install -r requirements.txt
python scripts/validate_episode.py stories/episode_001.json
sudo apt-get install ffmpeg   # Debian/Ubuntu
python scripts/render_episode.py stories/episode_001.json --output output/episode_001
```

Add your own licensed artwork in `assets/scenes/episode_001/` to replace placeholder art. See the filenames in the episode JSON.

## Security and publishing
Never commit API keys, OAuth tokens, or passwords. YouTube uploading remains disabled until OAuth is configured as GitHub Actions secrets and tested. Review videos before public release; mark as Made for Kids when applicable, and use only artwork/music you own or are licensed to use.
