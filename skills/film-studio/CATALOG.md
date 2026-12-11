# Skill catalogue: load only what the job needs

Installed skills (in `~/.claude/skills/`) are always listed to Claude. Skills on the shelf (`~/.claude/skill-library/`,
put there by the session hook, not listed) cost no context until you open them: read the one `SKILL.md` a job needs,
and only for that job. Audits: `reports/2026-12-11-blender-skills-audit.md`, `reports/2026-12-11-film-skills-audit-2.md`.

| Job | Load | Where | Notes |
|---|---|---|---|
| Plan a film, series bible, checkpoints, QA gate | film-studio | installed | this skill |
| Script writing, script doctoring, director's decisions before the shot list | director-agent | shelf | Apache-2.0; when the Claude API writes the script, follow its notes in the prompt instead of loading it |
| Shorts: honest hook in 1–3 s, structure, safe zones, captions, length | social-short-production | shelf | MIT; read before writing a Shorts script or shot list |
| Shorts: measure retention risk of a finished MP4 (hook, dead stretches, shot length, UI zones, loudness) | retention-oracle | shelf | MIT; `scripts/install_extras.sh retention`, then `retention.py analyze FILM.mp4 OUT --platform shorts`; shot-length target 1.2–1.6 s is a Reels rule of thumb, treat as a warning; no Vietnamese OCR |
| Camera language: framing, lens, coverage, 180° line, cutting pattern | cinematic-shot-direction | shelf | MIT |
| Character acting, rigging, lip sync, face | 3d-animator | installed | MIT |
| Blender scenes, lights, materials, CPU render settings | blender | installed | MIT; `references/rendering.md` for Cycles CPU |
| Sound effects and foley (doors, steps, crowd laughter, cloth, water, animals) | earshot | shelf | MIT, CC0 training recordings; `scripts/install_extras.sh earshot`, then `earshot make "WORDS" -o fx.wav`; base install only (no `listen`, no `llm` extra: it sends audio to Gemini) |
| Music bed | acestep-music | installed | MIT/Apache, CPU |
| Vietnamese voice | vieneu-tts | installed | v3 Turbo only |
| Pictures from text | sdcpp-image | installed | ~12–15 min per image on CPU |

Not loaded at all (audited, rejected or reference only): blender-skills (arjun988, needs an unauthenticated Blender MCP),
everything-ai-filmmaking (its own hooks and paid providers), ai-film-skills' other skills (Seedance/Kling prompts, a
remote review API), blender-cinematic-modeling-skill (thin, overlaps `blender`), awesome-short-drama-skills (link list).
