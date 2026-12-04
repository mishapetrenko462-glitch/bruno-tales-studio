# Bruno Tales Studio

A free-first, cloud-based production pipeline for English-language children's cartoons. No n8n and no always-on home PC are required.

## Canonical creative settings
- Bruno: the exact user-approved reference image — fluffy caramel-brown teddy bear, large dark-brown eyes, cream muzzle, teal collared shirt, khaki safari vest with pockets, brown backpack straps and brass compass pendant.
- Narrator: Piper `en_US-bryce-medium`, warm male American English storybook voice.
- Story language: English (en-US).
- Target audience: ages 3–7.

## Production schedule
- **Daily Short:** GitHub Actions at 06:00 UTC every day (07:00 Berlin time in winter; 08:00 during summer time).
- **Weekly long episode:** GitHub Actions at 08:00 UTC every Sunday (09:00 Berlin time in winter; 10:00 during summer time).
- Both workflows also support manual runs through GitHub Actions.

## Daily Short pipeline
1. GitHub Actions starts the daily workflow.
2. llama.cpp runs Qwen3 1.7B locally on the GitHub runner; there is no paid hosted AI API.
3. The writer selects from 42 curated original story plans, checks earlier episode titles and plot similarity, retries invalid output, and has a deterministic fallback for the chosen plan.
4. Story JSON is validated for five scenes and 65–85 spoken English words, then committed to `stories/`.
5. Piper generates male English narration and subtitles with the approved Bryce voice.
6. The approved Bruno reference image is restored from its checked-in text parts and used intact in the scene art. It is not cut out or repainted.
7. Pillow creates five vertical scene cards with the same full reference image, scene titles and English narration captions; FFmpeg adds gentle camera zoom motion and Bryce narration.
8. GitHub Actions uploads the story, WAV, SRT and MP4 artifact for seven days.

## Weekly long-form pipeline
**Status: configured; end-to-end generation is still being debugged.** The writer currently rejects some Qwen3 outputs because individual scene lengths vary. Validation now permits natural variation while enforcing the full-episode word count. The workflow is scheduled weekly and can also be started manually.
1. Selects the newest Short that does not yet have a long-form adaptation.
2. Uses Qwen3 to expand that Short into a 20-scene, 750–1000-word English story.
3. Requires 20 distinct story beats, 750–1000 spoken words, descriptive scene titles, unique narration sentences, and rejects highly similar scenes; missing titles are derived from narration.
4. Uses the approved Bruno reference unchanged with varied framing, story-specific illustrated vignettes (lantern, stream, leaves, treehouse, night sky, and other scene cues), generates Bryce narration and subtitles, and renders a horizontal MP4.
5. Commits the long story to `stories/long/` and uploads the video package as a seven-day artifact.

## Visual limitation
The exact approved Bruno artwork is preserved by reusing the supplied reference image unchanged. The horizontal pipeline now varies framing and adds scene-specific illustrated vignettes, but it still does not generate new Bruno poses, facial expressions, or full 3D animation. Camera motion is applied during rendering. The output is an illustrated narrated storyboard, not a fully animated 3D cartoon. True scene-by-scene AI illustrations require an image-generation service/model, which is not currently connected to this free-first workflow.

## Publishing and cost notes
- YouTube automatic publishing is not yet configured. The generated MP4s are delivered as GitHub Actions artifacts and must be reviewed and uploaded manually.
- Artifacts are temporary and expire after seven days; download them before expiry.
- The repository is public, so its code and story JSON files are visible to anyone. Never commit passwords, OAuth tokens, API keys, or other secrets.
- The Qwen3 model runs locally on the GitHub runner; no paid AI API is called. Free runner allowances and platform policies can change, so check GitHub's current usage terms periodically.
- Review every episode before publication and set YouTube's audience correctly for child-directed content.

## Local validation / render
```bash
python -m pip install -r requirements.txt
python scripts/validate_episode.py stories/episode_001.json
python scripts/render_episode.py stories/episode_001.json --output output/episode_001
```

Only publish material for which you own or have the necessary rights.
