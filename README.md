# Edgemotion

Turn one product prompt into three opening concepts and a finished 1080p60 film. Edgemotion checks the sources, builds real Blender objects, scores the edit to a local track and places sound effects on physical contacts.

[Watch the 16-second 1080p60 demo](examples/trimly/trimly-1080p60.mp4) · [See the sheet](examples/trimly/sheet.png) · [Read the director skill](skills/edgemotion/SKILL.md) · [Inspect the render report](examples/trimly/qa.json)

![Eight moments from the fictional Trimly film](examples/trimly/sheet.png)

## Hear the difference

[Play the Studio sound reel](examples/trimly/audition-studio.mp3) · [Cue timestamps](examples/trimly/audition-studio.json) · [Inspect the mix](examples/trimly/mix.json)

Edgemotion 0.2 ships 106 CC0 source effects. Pick **Studio**, **Mechanical**, **Minimal**, **Cinematic**, **Glass** or **Soft**. A keypress gets a short contact. A shutter closes in the center. A whip follows the camera across the stereo field. A reveal can have a rising air texture and a low-mid impact. Only major transitions and narration lower the music.

## Compare the openings

![Three Trimly opening concepts showing the first frame, contact and settled pose](examples/trimly/hooks.png)

The [hook board](skills/edgemotion/references/hooks.md) uses [Corey Haines’ Marketing Skills](https://github.com/coreyhaines31/marketingskills). Each option needs an audience motivation, a visual action, a bridge into the demo and a shot that proves the promise. The agent chooses a direction after inspecting the rendered frames.

## Give your coding agent one prompt

> Use Edgemotion to make a 25-second launch film for the product at [URL]. Verify the source and use the attached brand image. Show one surprising before-and-after with a real product action. Match the edit to my track, use dry physical sound effects, inspect the joins and deliver a 1080p60 master.

The agent handles research and creative choices. Small models can concentrate on a short shot list and evidence notes. The kit performs the mesh build, easing, lighting, glyph checks, rendering, audio timing, ducking and export. It accepts any agent that can read files, run commands and inspect media. Quality across different models still needs evaluation.

## Install

Clone this repository and open it in a coding agent. Install the three directories under `skills/` through your agent's skills loader or explicitly point the agent at `skills/edgemotion/SKILL.md`. The repository includes plugin manifests, portable Markdown skills, a Python production kit and optional Node entry points.

```sh
git clone https://github.com/0xSatish/Edgemotion.git
cd Edgemotion
python -m venv .venv
# Activate the virtual environment before proceeding
python -m pip install -r skills/edgemotion/kit/requirements.txt
python -m pip install bpy==5.1.2
python -m pip install "git+https://github.com/Panniantong/Agent-Reach.git@6b0b283ef90c6078ba1e49d84bfd8b1b24b05722"
```

Use Python 3.13 and activate with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Install FFmpeg with libx264, FFprobe and the [Blood Browser CLI](https://github.com/context-dot-dev/blood-browser) separately. A standalone Blender installation on PATH can replace bpy. OpenGL 3.3 with multisampling is required. See [setup and recipe fields](skills/edgemotion/references/kit.md).

## Rebuild the example offline

```sh
python skills/edgemotion/kit/edge.py new work/trimly --demo
python skills/edgemotion/kit/edge.py hooks work/trimly
python skills/edgemotion/kit/edge.py audition work/trimly --pack studio
python skills/edgemotion/kit/edge.py all work/trimly
python -m unittest discover -s tests -v
```

The fictional demo intentionally isolates physical effects without music. It uses the same renderer as real projects. `work/trimly` holds the editable Blender profiles, shot list, proof, beat grid, WAVs, cues, sheets, joins and H.264 master. Use `new` without `--demo` for real work. The agent writes the recipe after inspecting sources. The CLI itself does not interpret free text.

## Bring a track or an existing edit

Use a separate project when testing a different track. The music command changes the beat clock. Choose the beat count before import. Supply a clean local export or an authorized audio file. Repeat `--media` to compare compatible candidates. The runner measures pulse, duration and bass changes. `--turn 15` asks for a major change on beat 15.

```sh
python skills/edgemotion/kit/edge.py inspect-edit work/trimly --media reference.mp4
python skills/edgemotion/kit/edge.py music work/trimly --media my-export.mp4 --rights supplied --turn 15
python skills/edgemotion/kit/edge.py preview work/trimly
```

Social links support research and trend discovery. The music importer accepts local files only. For new scores the agent can request original music through Sound when available. Use [the audio production guide](skills/edgemotion/references/production-audio.md) to audition, mix, or replace the entire soundtrack of a matching locked edit without re-encoding video.

## What happens inside

- **Research**. [Agent Reach](skills/agent-reach/SKILL.md) discovers relevant public material and [Blood Browser](skills/blood-browser/SKILL.md) captures primary pages. The runner checks evidence files, color tokens, contrast, layouts, timing and font coverage. The agent must still read the sources, interpret claims and look at the frames.
- **Direction**. [Story guide](skills/edgemotion/references/direction.md) and [motion library](skills/edgemotion/references/motion.md) cover physical metaphors, per-shot evidence, material continuity, counter flips, printed proof, brand doors and contact-driven cuts.
- **3D**. Blender builds beveled meshes with weighted normals and exports editable .blend assets plus draw-ready triangles. ModernGL performs per-frame depth testing, studio shading and articulated movement. Pillow typesets surface textures and final copy. The kit uses a real-time renderer, with no Cycles frame farm or Remotion dependency.
- **Audio**. [Sound guide](skills/edgemotion/references/sound.md) covers date- and market-specific trend discovery, rights checks, measured beat placement and level control. Use supplied or authorized music, or an original Sound score where available. The research command only gathers trend metadata. Larger joins make headroom for effects. Small clicks leave the bed alone.
- **QA**. [Two motion and two visual reviews](skills/edgemotion/references/taste.md), preview and join strips, FFprobe and post-AAC measurements. Run [cross-model evaluations](evals/README.md) before claiming an advantage over another skill.

## Assets and provenance

The director and renderer were written for this project. The skill organization draws on [Cinetic](https://github.com/Leonxlnx/cinetic). The browser and discovery adapters call separately installed upstream tools. [Instrument Sans](https://github.com/google/fonts/tree/main/ofl/instrumentsans) is bundled under its [SIL OFL](skills/edgemotion/kit/type/OFL.txt). The [96 UI SFX assets](skills/edgemotion/kit/foley/ui/sources.json) carry [Yuki Capital’s CC0 dedication](skills/edgemotion/kit/foley/ui/LICENSE-AUDIO). Two marketing references are bundled under [Corey Haines’ MIT license](skills/edgemotion/references/marketing/LICENSE). The ten physical recordings are from [rubberduck's CC0 sound library](https://opengameart.org/content/100-cc0-sfx-2) with [source and checksums](skills/edgemotion/kit/foley/sources.json). Third-party terms apply to their respective assets. No customer clips or commercial music are included.
