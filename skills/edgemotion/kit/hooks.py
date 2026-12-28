"""The agent writes alternatives. This module verifies and stages them on the real product rig."""

import copy

from PIL import Image, ImageDraw
from stage import DEFAULT_FONT, Stage, fit


def check_hooks(spec, proof):
    plan = proof.get("hooks")
    if plan is None:
        return  # Backward compatible with projects made before 0.2.
    options = plan.get("options", [])
    if not plan.get("audience") or not plan.get("reason") or not 3 <= len(options) <= 6:
        raise ValueError("Write an audience, 3-6 hook options and a selection reason in proof.json")
    sources = {row["ref"] for row in proof["sources"]}
    names = set()
    headlines = set()
    layouts = set()
    for option in options:
        if not all(
            str(option.get(k, "")).strip()
            for k in ("angle", "motivation", "action", "bridge", "source")
        ):
            raise ValueError("Missing hook context, visual action or bridge")
        if option["source"] not in sources:
            raise ValueError("Reference a reviewed source for every hook")
        payoff = option.get("proof_shot", 0)
        if not isinstance(payoff, int) or not 2 <= payoff < len(spec["shots"]):
            raise ValueError("proof_shot must be a body shot number, starting at 1")
        first = option["opening"]
        if first["beat"] != 0 or first["join"] != "cut" or first["layout"] == "lock":
            raise ValueError("Each option must be an active frame-zero shot")
        heading = " ".join(first["title"].casefold().split())
        name = option["angle"].casefold().strip()
        if (
            heading in headlines
            or name in names
            or heading == " ".join(option.get("spoken", "").casefold().split())
        ):
            raise ValueError(
                "Vary the opening angles. Do not repeat the headline verbatim in voice."
            )
        names.add(name)
        headlines.add(heading)
        layouts.add(first["layout"])
    if len(layouts) < 2:
        raise ValueError("Compare at least two staging choices")
    selected = [o for o in options if o["angle"] == plan.get("selected")]

    def visual(shot):
        return {
            key: v for key, v in shot.items() if key not in {"sfx", "sfx_db", "mute_sfx", "pan"}
        }

    if not selected or visual(selected[0]["opening"]) != visual(spec["shots"][0]):
        raise ValueError(
            "Make film.shots[0] match the selected opening including its physical action"
        )
    return options


def board(root, spec, proof, grid):
    from research import verify

    options = check_hooks(spec, proof)
    if not options:
        raise ValueError("Add proof.hooks using example-proof.json")
    board = Image.new("RGB", (1632, 410 * len(options)), "#131418")
    draw = ImageDraw.Draw(board)
    timeline = copy.deepcopy(grid)
    for j, o in enumerate(options):
        candidate = copy.deepcopy(spec)
        candidate["shots"][0] = o["opening"]
        evidence = copy.deepcopy(proof)
        evidence["hooks"]["selected"] = o["angle"]
        verify(root, candidate, evidence)
        shot = timeline["T"][0]
        shot["layout"] = o["opening"]["layout"]
        # Compare the candidates on the same clock and with the same body.
        if o["opening"].get("contact_beat", 0.5) != spec["shots"][0].get("contact_beat", 0.5):
            raise ValueError("Use the same first-shot timing for an A/B comparison")
        stage = Stage(root, candidate, timeline, 960)
        y = j * 410
        title = ("Selected   /   " if o["angle"] == proof["hooks"]["selected"] else "") + o["angle"]
        draw.text((18, y + 6), title, fill="#FAFAFA", font=fit(DEFAULT_FONT, title, 27, 1550))
        for i, n in enumerate([0, shot["contact"], shot["hero"]]):
            frame = stage.frame_at(n).resize((528, 297), Image.Resampling.LANCZOS)
            board.paste(frame, (12 + i * 540, y + 46))
        draw.text(
            (18, y + 353),
            o["bridge"],
            fill="#D5D7DF",
            font=fit(DEFAULT_FONT, o["bridge"], 25, 1590),
        )
        stage.ctx.release()
    board.save(root / "out" / "hooks.png")
