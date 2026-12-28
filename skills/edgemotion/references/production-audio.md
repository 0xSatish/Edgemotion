# Scoring and editing in Edgemotion

Run commands with the installed skill directory as K and project directory as P. After a change to music, rerun prepare, confirm timings and regenerate picture before delivery.

## 1. Measure the reference

```sh
python K/kit/edge.py inspect-edit P --media "reference.mp4"
```

Use a supplied local clip of up to 120 seconds. The inspector measures grayscale change and broadband attacks on a 60 Hz grid, accounting for stream start offsets. Read `refs/edit-*.json`. A positive offset means sound follows the motion peak. A missing value means there was no candidate within ±150 ms. Review the actual clip to distinguish a camera pass from a cut or a dialog consonant from a button sound. Save observations separately from interpretations. The report contains timings and a file digest, no reusable media.

## 2. Find and import the main bed

Use Agent Reach for public trend discovery and Blood Browser for the primary page. Record date, target country, platform, energy pattern, evidence and license. A social link is a research reference. For the exact audio, use a supplied media file or an authorized library asset. For original music follow [sound direction](sound.md). Never retrieve protected music from outside those sources.

Set `beats` to the planned count, a target `bpm` if known, and optionally a preferred reveal beat. The music command accepts WAV, MP3, OGG, FLAC, M4A, AAC, AIFF, MOV, MP4, MKV or WebM. It decodes the complete audio stream including any baked-in speech or effects. Prefer a clean stem.

```sh
python K/kit/edge.py music P --media "my-export.mp4" --rights supplied --turn 15
python K/kit/edge.py music P --media "bed-a.wav" --media "bed-b.flac" --rights authorized-library --turn 15
```

These are alternative examples. The command ranks candidates by duration, tempo fit including half and double pulse, measured periodicity and proximity to the requested turn. The chosen file becomes project-local float32 stereo at 48 kHz. Inspect `music-candidates.json` and `analysis.json`. A new selection writes `film.json` and clears previous beat_seconds and bar_offset overrides. Replace those manually if necessary. Rights values are supplied, authorized-library and original. The tool cannot establish rights or determine that the highest-scoring transition is musically correct. Listen across the window. Verify the last beat and timing of speech.

## 3. Choose materials

```sh
python K/kit/edge.py audition P --pack studio
```

Play `out/audition-studio.wav` with its adjacent index. Auditioning leaves film.json unchanged. Set `sound_pack` in film.json. Choose one coherent family.

| Pack | Starting point |
|---|---|
| studio | Balanced product edits with dry taps |
| minimal | Quiet editorial screens |
| mechanical | Keys, toggles, switches and dials |
| cinematic | Slower heavy moves and reveal bodies |
| glass | Crisp reflective surfaces. Check upper mids carefully |
| soft | Rounded motion and gentle foreground cues |

Each pack has 16 UI source sounds. The mixer also has ten shared physical recordings and nine gesture recipes. Each audition includes 35 choices, including designed versions of some UI sources. Every pack can play the same edit. A single film should use only a few.

## 4. Spot sound against the image

```json
{"beat":12,"layout":"pair","title":"Pause two","keys":["$12","$26"],"active":[0,1],"join":"cut","sfx":"detent","sfx_db":-2,"pan":0.12}
```

| Control | What changes |
|---|---|
| sfx | auto chooses a contact by layout. off skips only the contact. A named recipe or licensed override selects a specific sound |
| mute_sfx | true disables this shot's assigned cues and transition dip. Previous tails can still decay |
| sfx_db | Contact trim from −24 to +6 dB |
| pan | Contact position from −1 left to +1 right |
| riser | true places a short rise peaking one frame before a middle reveal. Use once where the question resolves |
| contact_beat | Physical contact offset from shot start, in beats |

`ratchet`, `detent`, `confirm` and `paper` give weight to short contacts. `whip` moves left to right. `doors` uses symmetric motion with a delayed reflection. `feed` stays centered. `damped impact` is a filtered low-mid body with an edge. `riser` builds into a reveal. Explicit UI choices include press, snap, swipe, typing, toggle-on, select, drop, open, close, expand, release, double-click, drag-start, lock, unlock and progress-step. An override in `effects` uses its local licensed asset instead of the recipe.

## 5. Listen, revise and rescore

Run `mix P`. Audition `out/stems/`, `sfx_only.wav`, `bed.wav` and `master.wav`. Inspect each peak, the strongest overlap, limiter activity, stereo correlation and mono fold. The generated WAV stems are before master gain. Keep effects silent after the logo lands. Review the AAC encode too.

```sh
python K/kit/edge.py rescore P --media "picture-lock.mp4"
```

Use only if the existing BT.709 High Profile 1080p60 video matches the exact shot timings. This replaces the entire soundtrack and copies the video packets. Include separate music and narration stems in the recipe when required. Frame count is checked. Confirm the actual edit points yourself. Output goes to `out/<slug>-rescore.mp4`. Re-render if timing changed.

## Production references

The approach draws on [QB Sound's material-first workflow](https://qbsound.com/sound-design-for-product-films/), [Violet Recording's animation guide](https://violetrecording.com/sound-design-for-animation/), [add-sfx](https://github.com/RBYHNDRDS/add-sfx) for event placement and [Clipwing real-sfx](https://github.com/Clipwing/skills/blob/main/skills/real-sfx/SKILL.md) for cue selection and replacement. Those external skills are research references. The Python implementation here runs locally without those packages. [UI SFX](../kit/foley/ui/sources.json) and [rubberduck](../kit/foley/sources.json) list the actual included files.
