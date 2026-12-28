# Review the film, then read the counters

Make a small log with pass, frame or range, observation, change and result. Write actual observations, including failures.

1. **Motion pass 1**. Watch muted at speed. Can a new viewer predict which object will move, see the cause, understand the result? Adjust contact time, anticipations, direction and shot lengths. A flip that hides the price during the spoken number fails.
2. **Motion pass 2**. Inspect 32 frames around each join, then replay at speed. Verify full occlusion, continuity of material, no pop in light or position and no unmotivated reversed direction. For a hard cut show the actual music transient and matching energy. Check the wordmark settling into stillness.
3. **Visual pass 1**. Compare the sheet to the verified source and real product. Look at glyphs, camera silhouettes, edge clipping, duplicate branding, empty frames, unit math and repeated staging. Ensure the frame at time zero has an active subject.
4. **Visual pass 2**. Decode the compressed file. Inspect highlights, paper edges, tiny values, color shifts and phone-size readability. Compare a still with its source side by side. Recheck the mix against the decoded AAC and listen at low volume. If changes are needed regenerate affected outputs.

## Score out of 20

Award 0 for absent, 1 for partial and 2 for strong evidence. Cite an actual shot or report for every category.

| Test | Evidence for both points |
|---|---|
| Hook | A specific unanswered question visible in the first second |
| Causality | A viewer can explain the story on mute |
| Truth | Primary sources, no invented claims, arithmetic and time windows checked |
| Brand | Source-backed palette, typography and silhouette |
| Craft | Real parallax, deliberate edges and coherent lighting |
| Staging | Macro, context and scale shift each contribute new information |
| Timing | Clean contact, readable words and intentional changes of pace |
| Joins | Each boundary carries geometry, force or a verified cut |
| Sound | Stable bed, tactile effects, clean silence at the end of the effects bus |
| Delivery | Phone-readable decoded file with passing technical measurements |

Aim for at least 18/20 with no unresolved critical defects. A missing source, wrong price, unsupported logo, inaudible claim, truncated word, clipping or broken export blocks release regardless of score. Mark unavailable checks unverified.

`out/qa.json` reports decoded 192×108 mean luma differences below 0.12 as low motion. Exact equality at this scale is a diagnostic. It excludes the intended stationary hold after the 32-frame lockup arrival. Investigate identical pairs or 10% low motion. Never add jitter, grain or camera drift just to improve the metric.
