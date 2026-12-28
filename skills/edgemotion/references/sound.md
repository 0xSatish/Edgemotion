# Sound direction and audio controls

Start with the [command guide](production-audio.md) for importing a supplied video, selecting among local music options, auditioning packs, spotting contacts and rescoring a finished picture.

## Research and rights

Search the target platform, region and date first. `research --trends` returns public search leads. Open the primary chart, check its actual date and whether the intended use is supported. A candidate without a current source is unverified. [TikTok's commercial music guidance](https://ads.tiktok.com/business/en-US/blog/audio-library-royalty-free-music) is a discovery starting point. A platform listing alone does not grant off-platform reuse.

Use a user's own supplied file or an authorized local or connected library. Do not fetch protected music externally, rip tracks, or reconstruct a familiar hook. If no usable track is selected, use Sound (audiogen:generate-audio) by default where available for an original score. Describe tempo, attack, instrumentation, energy and release without copying a song. Respect explicit provider choices. If no generator or authorized music is available, build a labeled foley-only proof and explain the missing bed. Never call a proof a scored final.

Use a short original brief, for example “Original restrained percussive electronic instrumental, 116 BPM, dry low drums, space for clicks, early negative space, clear turn after four bars, clean two-beat decay.” Save the delivered audio inside assets. Never put the user's recording into a public repo or skill.

## Spot the track

1. Run analyse. Inspect full duration, pulse_correlation, onsets_s, bass_db, rms_db, drop_candidates_s, estimated tempo and downbeat. The DSP uses spectral flux, autocorrelation and bass energy changes. It does not identify vocals or guarantee a correct bar phase.
2. Listen across the entire song. Mark vocal phrases and breaks. Test half/double tempo against several repeated kick intervals. Check the end for drift. For variable meter supply actual beat_seconds. Trim start_s to the clean phrase. Choose the main turn by listening rather than picking the first loud hit.
3. Put the major visual change on the chosen beat. Rebuild and inspect frame numbers in audio_grid.json. Contacts, transitions and effects share T. At 60 fps each video frame spans 800 stereo sample frames at 48 kHz.
4. If narration exists, time it independently first. Use a clean aligned local stem and word-level timestamps where available. Never speed through prices. Give a repeated token the same meaning on screen and in speech.

## Material, motion, room

Follow the product's physical cues. [QB Sound's product film guide](https://qbsound.com/sound-design-for-product-films/) is helpful for spotting material contacts. The included recordings are a curated subset of [rubberduck's 100 CC0 SFX #2](https://opengameart.org/content/100-cc0-sfx-2). See kit/foley/sources.json. The additional 96 interface sounds come from [UI SFX](../kit/foley/ui/LICENSE-AUDIO). Use a switch for a dry key, a damped impact plus an upper transient for the turn, glass for contact and a shaped air tail for changes in perspective. Keep dry silence between gestures. Do not add coins or generic success bells.

For each new project, use both research tools to find more appropriate effects. Verify the original publisher, license, commercial use and attribution. Do not redistribute restricted samples with the kit. Use exact cue names from cues.json for project-specific replacements. Supply a short 30 ms–4 s local WAV or OGG with an isolated peak. Example optional film fields follow.

```json
{
  "gains": {"music":-19,"voice":-16,"tap":-12,"sweep":-12,"hit":-8,"riser":-19},
  "effects": {"press":{"file":"assets/detent.wav","source":"recorded for this project","license":"owned"}}
}
```

Music and voice trims target active RMS. Effect trims set pre-master peaks. The impact high-pass is 95 Hz. Each stereo waveform is measured after filtering and panning. Check start_sample + peak_sample = frame × 800. Transition dips peak at 2.35 dB and recover smoothly. Clicks alone do not duck music. A voice uses a broader 3.5 dB envelope. The stronger envelope wins when they overlap. Inspect the curve under dense edits. Music below 110 Hz is narrowed by high-passing the side channel.

Audition sfx_only.wav and bed.wav separately, then master.wav at low level and folded to mono. Listen for click tails, phase loss, masking, pumping, harsh highs and unintentional silence. If limiting touches more than a few percent of a scored film, rebalance sources. Master target is −14 ±0.4 LUFS with ≤ −1.2 dBTP before AAC and ≤ −1 dBTP after. The deliberately sparse dry test targets −22 LUFS to preserve transient headroom. Final stationary hold has zero effects.
