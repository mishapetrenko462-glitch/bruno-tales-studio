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

## Animated series format — new creative direction

**The canonical Bruno Tales format is a 20-episode animated story arc.** The 20 story beats are 20 separate episodes, not 20 still-image scenes in one compilation. Each episode must have its own beginning, development, emotional moment, and satisfying ending, while advancing the shared season storyline.

### First recurring friend group
The initial recurring cast is defined in `characters/`:
- **Ella the fox** (`ella_fox.json`): clever, confident, playful, and quick to spot clues; learns to slow down and listen.
- **Ollie the rabbit** (`ollie_rabbit.json`): gentle, patient, observant, and thoughtful; notices feelings and finds peaceful solutions.
- **Pip the hedgehog** (`pip_hedgehog.json`): enthusiastic, funny, inventive, and kind; brings playful ideas and learns to ask friends for help.

These are the first three recurring friends, not the complete cast for every story. Their designs are provisional character-bible definitions until reference images and animation tests are approved. Give each a distinct voice and acting style during production; do not reuse Bruno's voice for every character.

### Supporting cast and character interactions
Bruno is the lead, but he must not appear alone throughout the series. The world includes a small recurring group of friends plus new guest characters when the story needs them.

- Every supporting character gets a distinct name, species/type, silhouette, colors, clothing or identifying accessories, personality, way of speaking, and (where dialogue is used) a distinct voice.
- Recurring friends keep the same approved design, personality, and voice from episode to episode. Their appearance must not drift or merge with Bruno's.
- Characters must visibly interact: look at one another, take turns speaking, react with facial expressions, gesture, move objects together, help each other, and respond to what happens.
- Friends have their own goals and feelings; they are not just decorations in the background. Bruno also listens, asks questions, cooperates, and sometimes receives help.
- Each episode can introduce a guest character, but recurring friends should return across the 20-episode season so children recognize and grow attached to them.
- Build a character bible and reference images for every recurring character before producing the full season. Do not invent inconsistent character designs separately in each shot.

### What counts as a finished episode
- Real character animation: Bruno walks, runs, turns, gestures, blinks, speaks, and changes facial expression; other characters also move and react.
- Multiple animated shots and locations, with purposeful camera movement and continuity between actions.
- Consistent Bruno character identity and outfit, using the approved reference as the character anchor.
- Bryce narration, character dialogue where appropriate, music and sound effects, and synchronized subtitles.
- A complete episode with a coherent story, not repeated stills, a slideshow, or a zoom effect applied to a static image.

### Production status and transition
The previous weekly workflow generated illustrated storyboard videos by reusing the same Bruno reference image. Those are technical previews only and **must not be treated as finished cartoons or published as the target product**. The old 20-scene long-form adaptation is superseded by the 20-episode season structure.

The current free-first GitHub Actions runner does not provide a suitable video-generation model or GPU environment for consistent character animation. Qwen3 can help draft scripts, and Piper can produce narration, but neither creates animated footage. A real production pipeline needs an animation/video-generation stage that can preserve Bruno's reference design across shots, then assemble the clips with voice, dialogue, sound, and subtitles. This may require a dedicated video-generation service or a separately provisioned GPU worker; cost and availability must be checked before choosing one.

Until that animation stage is connected and tested, the project should focus on:
1. Breaking the season into 20 standalone episode scripts with continuity across the arc.
2. Creating a shot list and action descriptions for each episode (not merely image captions).
3. Defining reusable character and location references so Bruno remains consistent.
4. Testing a short animated proof-of-concept before scaling to all 20 episodes.
5. Rendering and quality-checking motion, character consistency, story continuity, audio, and subtitles before calling an episode complete.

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
