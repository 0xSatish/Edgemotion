---
name: edgemotion
description: Direct and render premium product launches, feature explainers and short motion graphics from one prompt, URL, brand reference or app screenshot. Use for tactile V5-style Blender 3D, kinetic editorial typography, physical logo transitions, beat-matched motion, tactile sound design and verified 1080p60 exports.
---

# Edgemotion

Act as the director and operator. Turn one true product action into a physical before-and-after that a viewer can follow muted. Finish the requested deliverables in the current turn when possible. Honor any requested storyboard gate. Do not require the user to write JSON, choose a rig or pick BPM.

`K` means the absolute directory holding this file. `P` is a new writable project folder outside this skill. Replace these tokens in every command. The runner needs Python, bpy or Blender, OpenGL, FFmpeg and FFprobe. Read [setup and recipe](references/kit.md) for setup and fields. Keep this checklist visible even with a small context window.

## 1. Research before creative work

1. Run `python K/kit/edge.py new P`. Save the user's exact brief to `P/brief.txt` as UTF-8. Never interpolate prices or prompts into shell commands.
2. Use the sibling **agent-reach** and **blood-browser** adapters. Follow [research](references/research.md). For public work run `python K/kit/edge.py research P --query "public topic" --url "official URL" --trends "platform and region"`. Repeat --url for every relevant source. Use `--image path` for each local still. Omit absent flags. For confidential work keep everything local. Read the captures and view every reference image. Search for relevant physical effects and current edit trends. Verify the original source and license.
3. Make a local copy of the approved mark, font and product crop. Write facts, source paths, palette evidence and unresolved conflicts in `proof.json`. Only set `verified` after inspection. Never present an invented product capability as verified. If an essential source is unavailable, state the gap and continue with supported material.
4. Follow [sound](references/sound.md) now. Select supplied or authorized music, otherwise request an original score through Sound when available. Record its provenance. Analyze the full bed before choosing timings. Trending titles are research leads only.

## 2. Direct the film

- Write three possible hooks. Choose the one that makes the result least obvious without distorting the facts. Write the rejected hooks and a five-line arc in `BRIEF.md`. Use [direction](references/direction.md).
- Define one physical metaphor for the product. Design a surprise, a mechanism the viewer can operate, a checkable result, then one next action. Show a real product state at the decisive moment. No inherited demo names, invented figures, default colors or irrelevant keycaps.
- Fill `film.json` and `proof.json`. Use [motion](references/motion.md) for supported layouts. If the product needs a different object, copy the kit into the project and build a custom rig there. Do not replace the renderer with a slideshow. Use the smallest set of components that proves the idea.
- Run `python K/kit/edge.py prepare P`. Read `audio_grid.json`. Write `BEATS.md` with one row per shot including start, contact, hero, end, focal object, viewer takeaway, source, physical join and sound. Check the reveal against the selected transient. Fix and rerun when wrong.

## 3. Art-direct real frames

Run `python K/kit/edge.py sheet P`. Open `out/sheet.png` and each full-size hero. Inspect the opening, smallest label, contact and both sides of each important change with `python K/kit/edge.py still P --frame 45`. Compare to actual reference pixels, numbers and silhouette. Correct the recipe and regenerate. When the user requests approval, present these images and stop here.

## 4. Animate, listen, inspect, deliver

1. Run `python K/kit/edge.py preview P` then `python K/kit/edge.py joins P`. Watch the preview and open every join strip. Use [review](references/taste.md) for two motion and two visual passes. Record concrete findings and changes. Correct the source, replay, and recheck.
2. Audition the dry effects and mix. Inspect `out/cues.json`, `out/mix.json` and `out/preview.json`. No click-driven volume pumping. If playback is unavailable, disclose the listening gap. No invented ratings or checks.
3. Run `python K/kit/edge.py render P` then `python K/kit/edge.py sheet P`. Check `out/qa.json` and inspect decoded frames. Write `CREDITS.md` with assets, licenses, music provenance, tools, measurements and caveats. Deliver MP4, sheet, editable project, credits and QA paths. Keep unpublished assets and reference captures private. Never auto-post.
