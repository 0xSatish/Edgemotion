# From a buyer question to an opening shot

This is the Edgemotion application of Corey Haines' [hook system](marketing/hook-system.md) and [edit anatomy](marketing/edit-anatomy.md). Read those references when preparing an opening and studying a reference. See the [included license](marketing/LICENSE). The upstream files come from [marketingSkills at 52e78c7](https://github.com/coreyhaines31/marketingskills/tree/52e78c716af775e50b80f72025413872aa0b09b5/skills). The kit keeps the camera, type, rig and audio under local control.

## Research the decision

Read existing product marketing context and brand files. Identify who would stop, what they already believe, the decision they face and which product operation resolves it. Cite a reviewed source. A user's words, a documented fact and a hypothesis about a viewer are different kinds of evidence. Label hypotheses. No invented quotes, urgency or outcomes.

Write one sentence about what the viewer should be able to do after the film. For each of three to six openings try a different reason to watch. Good starting points include an unexpected total, a visible choice, an objection and an immediate demonstration. If asked for a provocative hook, challenge a testable belief and show both the assumptions and the result. Leave the viewer out of the line of fire.

## Build the board

Read [example-proof.json](../kit/example-proof.json) beside [example.json](../kit/example.json). Populate `proof.json` → `hooks`.

| Field | Required decision |
|---|---|
| audience | One recognizable buyer situation |
| options | Three to six objects with different angles and distinct titles. Show at least two layout types |
| selected | Exact angle name used in the render |
| reason | Why this opening leads naturally to the proof |

Each option needs `angle`, `motivation`, `action`, `source` matching a reviewed ref, `opening` as a complete shot, `bridge` describing the following beat, and `proof_shot` as the one-based shot number that answers it before the lock. Add `spoken` for a proposed VO line. This is a writing note, never a synthesized track. Record the selected narration separately. Let the physical action, words and headline each reveal different information. A viewer on mute should still understand what is at stake.

Keep the same time window and contact offset across options. Match the selected opening with `film.json` → `shots[0]`. Run `python K/kit/edge.py hooks P`. Read `out/hooks.png` left to right for first frame, contact and settled hero. A pretty still cannot compensate for an empty first frame. If the winner changes, update the opening, rationale, bridge, evidence, VO timing and affected beats. Recheck the sheet. Respect a user-specified opening.

## Review like an editor

- Mute the first three seconds. Can you tell what changed?
- Continue through the second shot. Does it answer part of the question with visible evidence?
- Look at the proof shot alone. Can the viewer verify the promised outcome?
- Test one meaningful variable per cut. If people stop but leave during the explanation, inspect the bridge. If they watch through without acting, inspect the proof and CTA. Mark untested choices as hypotheses. Never claim a predicted lift.

Projects from before 0.2 still render without hook metadata. Use the complete proof file for new films.
