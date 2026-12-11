---
name: film-studio
description: Director and production manager for Vietnamese YouTube films made offline on CPU with free, commercially licensed tools: picks the right tool chain for 2D animation, 3D, manga, comic history, whiteboard, science, history, kinetic-text Shorts and multi-episode series of 8–30 minutes, plans the series (bible, beat sheet, scene list), runs voice, pictures, music and assembly scene by scene with checkpoints, and gates every film on QA before upload. Use when the user asks to make a film, a video series, an episode, "làm phim", "phim hoạt hình", "phim nhiều tập", "sản xuất video hàng loạt", or wants to know which style or tool to use for a topic. Works with lemo-opuscar, vieneu-tts, sdcpp-image, manim-science, whiteboard-vi (srt-whiteboard-animation), hyperframes-kinetic, acestep-music and the Remotion skills.
---

# film-studio: from idea to a finished Vietnamese film, offline

## Ground rules (always)
- **Do the installs yourself.** The user often works from a phone: never ask them to run a command. Each skill has
  `scripts/install.sh` (or `--check`); run it when a check fails. Heavy downloads happen once per machine.
- Free and offline: no paid API, no account, except the one the owner approved: the Claude API writes the script
  in the `Film via Claude API` workflow (below), about 0.12 USD per one-minute film.
  Every model, voice, font and sound must allow commercial use on
  YouTube (see each skill's NOTICE). Never: VieNeu v2 voices (CC BY-NC), FLUX.2 [dev]/[klein] 9B, MusicGen,
  InsightFace/PhotoMaker/PuLID, Edge TTS for releases, Kokoro for Vietnamese (no Vietnamese voice).
- Lemo-Opuscar is the main film engine (99 styles). Do not edit its files; use its own extension points
  (another image tool, Vietnamese voice via `vieneu-tts lines`).
- Long jobs: one scene at a time, checkpoint after each (`scripts/checkpoint.py`), so a crash or a new session
  continues where it stopped. The Master Matrix and the checkpoint are the truth; memory tools only point to them.
- No credentials in any file, checkpoint, commit or memory.

## Load only what the job needs
Other film skills are kept on a shelf (`~/.claude/skill-library/`) and are not loaded by default. `CATALOG.md` lists
which one to read for which job (script, Shorts hook and retention, camera language, sound effects); open that one
`SKILL.md` only when the job comes up.

## Pick the chain (by film kind)
| Kind | Pictures and motion | Voice | Music | Notes |
|---|---|---|---|---|
| 2D animation, any look | lemo-opuscar style that fits (ask or offer 2–3) | vieneu-tts `lines` (Lemo `lines.json`) | Lemo sampler or acestep-music | Lemo's own director brief and QA |
| 3D | Lemo `lowpoly-island`, `white-model`, `memphis-diorama`, `brick-toy`, `hd-2d` (WebGL: `LEMO_ANGLE=swiftshader` on cloud VMs); or Remotion + three.js (`--gl=swangle`) | vieneu-tts | acestep-music | 3D on CPU renders slowly: keep scenes short, 2–3 workers |
| Manga | Lemo `manga-panels` + **sdcpp-image** for characters and panels | vieneu-tts | Lemo / acestep | character sheet first, every panel with `--ref` |
| Comic History | Lemo `comic-history` + sdcpp-image part sheets (chroma green); or sdcpp-image scenes + `kenburns.sh` | vieneu-tts | acestep-music | one sheet per puppet, no flags with political symbols |
| Whiteboard | **whiteboard-vi** (wraps srt-whiteboard-animation: SRT → hand-drawn), or Lemo `whiteboard`, `sketchnote`, `marker-paper` | vieneu-tts narrate → SRT | light bed or none | proven 16:9 and 9:16 |
| Science | **manim-science** (formulas, graphs); Lemo `flat-space-explainer`, `oscilloscope-math`, `microscope`, `blueprint` | vieneu-tts narrate | soft bed | beats timed to paragraphs |
| History / documentary | Lemo `dark-documentary`, `halftone-dossier`, `newsreel`, `archive-lighttable`, `engraving`, `silent-film`, `map-explainer`; sdcpp-image plates + `kenburns.sh` | vieneu-tts | acestep-music | real archive only if its licence allows reuse |
| Kinetic text, Shorts, lists | **hyperframes-kinetic**, Lemo `text-flash-cuts` (needs images), `swiss-motion`, `caption-news` | vieneu-tts | short bed | 9:16 for Shorts |
| Replace the voice of a finished film | vieneu-tts `revoice` (no re-render) | | | picture stays bit-identical |

## Multi-episode series (8–30 min per episode)
1. **Series bible** (once): premise, audience, tone, recurring characters with their sdcpp-image sheets and seed,
   voices (VieNeu preset per character), palette, style, intro/outro. Use
   `references/directorskill/continuity-bible.md` and `director-book-template.md`.
2. **Episode plan**: beat sheet (`beat-sheet-template.md`), then a scene list: 30–90 s scenes, each with its
   paragraph(s) of narration, picture plan, music cue. 10 min ≈ 8–15 scenes.
3. `checkpoint.py init ck_epNN.json --series … --episode N --title … --scenes K`.
4. **Voice first**: narrate the whole episode (vieneu-tts; re-runs only redo changed sentences). Picture timing
   follows the narration, never the other way round.
5. **Pictures per scene**, in a queue, one heavy job at a time (images: one at a time; Manim/Lemo/HyperFrames:
   2–3 workers). Set each scene's status as it passes its own QA.
6. **Assemble**: `scripts/assemble.sh parts.txt narration.wav narration.srt out.mp4 [music.wav] [-12] [sfx.wav]` (music dB: -12 for acestep-music beds) →
   −14 LUFS, music ducked under the voice and running to the end of the picture, sound effects on top (not
   ducked), soft subtitles. Thumbnail from a key frame.
7. **QA gate** (all must pass before upload; `python3 -I scripts/qa_film.py film.mp4 --expect <seconds> --tail <end card s>`
   checks the measurable ones and writes `film.qa.json`): duration as planned ±5 %, no black or frozen stretch > 2 s unless
   intended, voice QA PASS, −14 ±1 LUFS and peak ≤ −1 dBFS, subtitles in sync, no misspelt Vietnamese on screen,
   credits line for models and music (each skill's NOTICE), YouTube "altered or synthetic content" box when a
   realistic scene is generated.
8. Commit the checkpoint, the scripts and the small files (not the large media) to the project's private repo.

## CPU budget (measured on 4 cores, AVX-512 VNNI, 16 GB RAM, no GPU)
See `BENCHMARKS.md` (every tool, and a plan for a 10-minute episode). Rules of thumb: voice ≈ 0.6–0.9× real time; Manim ≈ 0.7× real time at 1080p30; one generated
image ≈ 12 min at 1024x576 and ≈ 14–15 min at 768x432 with a 512-px reference (the reference costs as much as the
extra pixels); plan pictures for a 10-minute episode as an overnight queue, or reuse a few images with camera moves.

## Sound: voices, music, effects
- Several characters: in the script declare `[vai: Tí = Quỳnh Anh]` and write `Tí: ...`; the narrator is set with
  `[giọng: Thanh Bình]` (vieneu-tts). Keep one voice per character for the whole series (write it in the bible).
- Music per mood or act with acestep-music (`--duration` = the scene or act length); a new seed if YouTube ever
  shows a Content ID claim.
- Effects synced to the picture: write `sfx.json` cues on the film's timeline, in the pauses between sentences
  (`segments.json` gives every sentence's start and end), then `python3 scripts/sfx_track.py sfx.json DURATION sfx.wav`.
  The kit (`scripts/sfx_synth.sh`, made by FFmpeg, no licence question): bell, chime, page, brush, whoosh, pop,
  thud. Any other WAV you have the rights to can be a cue too. For foley the kit lacks (doors, steps, crowd laughter,
  cloth, water, animals) use the shelf skill earshot (`CATALOG.md`): `earshot make "WORDS" -o cue.wav`, 2–7 s each on CPU.

## Film via Claude API (no Claude Code quota)

When the owner makes many films, run them on GitHub Actions instead of in a Claude Code session. Claude (Anthropic
API, secret `ANTHROPIC_API_KEY`) writes the whole plan of a film in one call; free GitHub runners (public repo)
narrate, draw the pictures in parallel, make the music, assemble and run the QA gate. Three workflows:

- `.github/workflows/film-core.yml` — one film (reusable): plan (or a stored plan, no API call) → voice, character
  sheet, scene groups (`per_job` pictures per job), music → assemble + QA → result. Artifacts are prefixed with the
  film's key. A few narration lines the speech check hears differently do not stop the film: it ends as `review`
  with the lines to listen to (in `report.md` and `youtube.txt`); any other failed check fails the film.
- `.github/workflows/film-api.yml` — a single film: an issue titled `Phim: <chủ đề>` (owner only; optional body
  lines `thời lượng: 2 phút`, `kiểu: storybook`, `model: sonnet`), Actions > Run workflow, or a request file pushed
  to `films/requests/` (see its README). The film comes back as the run's artifact `film-<title>`.
- `.github/workflows/film-batch.yml` — a whole list (for example an Excel sheet of 211 films), a few films per run:
  `films/README.md` has the steps. A run picks the next films of the queue within its API budget, makes them,
  stores the results in the queue and `films/out/<queue>/<key>/` (plan, script, subtitles, YouTube kit, QA), then
  starts the next run until the queue is done, the budget is spent or the queue is paused.

Scripts:
- `scripts/film_queue.py` — the queue: `import` an Excel sheet (Vietnamese or English headers, durations such as
  `8 phút`, `8-10`, `08:30`), `status`, `estimate` (API cost and runner hours), `budget`, `next`, `record`, `mark`,
  `export` (results to a new Excel file). A new queue has budget 0: nothing is bought until the owner approves one.
- `scripts/film_request.py` — the event (form, issue, request file) → `request.json`.
- `scripts/api_director.py` — one structured-output call: characters, scenes, paragraphs with camera move and
  effect, music caption, end card, YouTube text, facts to check → `script.md`, `images.json`, `usage.json` (tokens,
  estimated cost). Default model `claude-opus-5-5` (effort high, server-side refusal fallback on). `--plan` rebuilds
  the outputs from a stored plan and keeps the first call's cost.
- `scripts/draw_shot.sh` — one picture of the plan (character sheet first, scenes with it as reference).
- `scripts/cut_film.py` — narration timings → camera-move shots (cut 0.35 s before each paragraph, long shots split),
  end card, effects list, total length.
- `scripts/film_package.py` — the upload kit and a short report.
- `scripts/film_result.py` — the result of one film for the queue (status done, review or failed, and where).

## Helpers
- `scripts/kenburns.sh img.png 6 out.mp4 in|out|left|right` — a still as a slow camera move.
- `scripts/assemble.sh` — join parts, mix voice + ducked music + effects, master, subtitle.
- `scripts/qa_film.py` — the automatic QA gate: duration, streams, −14 LUFS, true peak, black, frozen picture,
  silence, soft subtitles; exit 0 only when all pass.
- `scripts/sfx_synth.sh`, `scripts/sfx_track.py` — effect kit and effect stem.
- `scripts/checkpoint.py` — episode checkpoint (refuses anything that looks like a credential).
