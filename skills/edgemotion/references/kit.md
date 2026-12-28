# Runner and recipe

The agent handles prompt interpretation. The Python runner compiles a verified, editable recipe into a deterministic film. It does not call an LLM. Set `K` to the installed skill folder and `P` to an absolute project path. Use argument arrays for all paths.

## Environment

Use Python 3.13 on a supported Blender platform. Create a dedicated virtual environment. In it run the following.

```sh
python -m pip install -r K/kit/requirements.txt
python -m pip install bpy==5.1.2
python -m pip install "git+https://github.com/Panniantong/Agent-Reach.git@6b0b283ef90c6078ba1e49d84bfd8b1b24b05722"
```

Alternatively put Blender 5.1 on PATH for the forge subprocess. Install FFmpeg including libx264 and FFprobe. Install a checksum-verified [Blood Browser CLI](https://github.com/context-dot-dev/blood-browser/releases) for your platform. Test `blood-browser --version` and `agent-reach channels web`. Rendering needs an OpenGL 3.3 context with multisampling. A headless Linux host can use EGL with Mesa. Use a supported machine if neither context works. Never downgrade to flat 2D without the user's consent.

## Run

```sh
python K/kit/edge.py new P
python K/kit/edge.py research P --url "https://example.org" --query "public topic"
# Read evidence, fill brief, proof and film. Add authorized local music when available.
python K/kit/edge.py analyse P
python K/kit/edge.py prepare P
python K/kit/edge.py hooks P
python K/kit/edge.py sheet P
python K/kit/edge.py audition P --pack studio
python K/kit/edge.py still P --frame 48
python K/kit/edge.py preview P
python K/kit/edge.py joins P
python K/kit/edge.py mix P
python K/kit/edge.py render P
python K/kit/edge.py check P
```

Follow [audio production](production-audio.md) for `inspect-edit`, `music` and `rescore`. `analyse` needs a local track. `prepare` regenerates the shared grid and builds the Blender library. `sheet` produces true 1920×1080 hero stills and an annotated sheet. `preview` produces a 960×540 review with sound. `render` rebuilds audio, encodes full size and runs QA. `check` remeasures an existing master. `all` runs sheet, joins, mix, master and check for automated smoke tests. It omits the review loop. Run `new P --demo` then `all P` for the fictional example only. Use a new folder for each cut to avoid stale outputs.

The optional Node adapters support `node K/scripts/new-film.mjs P` and `node K/scripts/frames.mjs sheet P`, `still P --frame 42 --full`, `joins P`, `preview P`, `render P`, `check P` and `library`. Set PYTHON to a Python executable if needed.

## What the agent fills

Read [film](../kit/example.json) and [proof](../kit/example-proof.json) once as syntax examples. Start from the blank scaffold for real jobs.

| film.json field | Meaning |
|---|---|
| brand, slug | Exact visible wordmark and safe lowercase filename |
| palette | Five evidence-backed six-digit colors. See research guide |
| font, logo | Local relative TTF or OTF and transparent PNG symbol, optional. Default Instrument Sans and typeset brand. Never combine a full wordmark bitmap with its name twice |
| track, track_rights | Local asset and supplied, authorized-library or original. Empty for deliberate dry tests |
| voice | Optional 48 kHz spoken stem timed from frame 0. Trim before closing hold |
| bpm, phase, start_s | BPM override or null for detection. Phase is seconds from trimmed start to pulse 0. Omit for estimate. start_s trims the input in seconds |
| beats, bar_offset | Positive integer number of beats and first downbeat index within the first four pulses |
| beat_seconds | Optional verified relative timestamps including beat zero and final boundary, for variable tempo |
| shots | Ordered objects, each with beat, layout, title, join, optional note and contact_beat. Contact is a beat offset from the shot start, default 0.5 |
| sound_pack | studio, minimal, mechanical, cinematic, glass or soft |
| gains, effects | Optional bus trims and approved replacement effects. See sound guide |

Shots may use fractional beat indices. The first starts at beat 0 with cut. The last is lock and title matches brand. Keep each shot at least 61 frames and preferably 85–155. Reserve 104–122 frames for the close. Choose the cut phase using measurements. Manual beat_seconds and phase are relative to the trimmed track, while analysis onsets are absolute. The first frame is always frame zero.

In `proof.json` fill the [hook board](hooks.md) and add sources as {ref, observation} with local evidence paths, palette_source, story, sound, one evidence note per shot and verified. Include original URLs and dates in those notes or the linked capture manifest. Put all assets under the project. Write JSON with a serializer, preserving dollar signs and Unicode. Avoid expanding PowerShell here-strings.

## Troubleshoot

- Missing glyph or title too wide means shorten or choose a licensed source font. Never squash type.
- For no tempo confidence, set the measured bpm and phase or beat_seconds. If a song is shorter than the film, rewrite the cut.
- An edited .blend does not update rig.npz automatically. Edit the local forge source, rebuild, then inspect the generated geometry and normals. This kit uses Blender for real mesh construction, ModernGL for per-frame rendering and Pillow for final type. No manual keyframe recording is required.
- Color, glyph or proof errors are production defects. Fix the source. Never falsify proof to pass.
