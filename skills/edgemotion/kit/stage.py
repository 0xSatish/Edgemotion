"""Frame-independent camera, surface type, choreography and joins. World Y is up."""

import bisect
from functools import lru_cache
from math import cos, exp, sin
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

KIT = Path(__file__).parent
DEFAULT_FONT = KIT / "type" / "InstrumentSans.ttf"


def clamp(x):
    return min(1.0, max(0.0, x))


def snap(x):
    # Normalized exponential, exact endpoints. No spring overshoot on numerals.
    return (1 - 2 ** (-7 * clamp(x))) / (1 - 2**-7)


def pose(x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0, sx=1.0, sy=1.0, sz=1.0):
    a, b, c = np.radians([rx, ry, rz])
    X = [[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]]
    Y = [[cos(b), 0, sin(b)], [0, 1, 0], [-sin(b), 0, cos(b)]]
    Z = [[cos(c), -sin(c), 0], [sin(c), cos(c), 0], [0, 0, 1]]
    m = np.eye(4)
    m[:3, :3] = np.array(Z) @ Y @ X @ np.diag([sx, sy, sz])
    m[:3, 3] = x, y, z
    return m


@lru_cache(128)
def font(path, size, weight):
    f = ImageFont.truetype(str(path), size)
    try:
        axes = f.get_variation_axes()
        f.set_variation_by_axes(
            [
                max(a["minimum"], min(a["maximum"], weight))
                if a["name"] == b"Weight"
                else a["default"]
                for a in axes
            ]
        )
    except (OSError, AttributeError):
        pass
    return f


def fit(path, text, px, width, weight=530):
    f = font(path, int(px), weight)
    if f.getlength(text) > width:
        f = font(path, int(px * width / f.getlength(text)), weight)
    return f


class Stage:
    def __init__(self, root, spec, grid, width=1920):
        self.root, self.spec, self.T = root, spec, grid["T"]
        self.cuts = [t["frame"] for t in self.T]
        self.w, self.h, self.r = width, width * 9 // 16, width / 1920
        self.font = root / spec["font"] if spec.get("font") else DEFAULT_FONT
        self.hex = spec["palette"]
        self.cols = {k: tuple(c / 255 for c in ImageColor.getrgb(v)) for k, v in self.hex.items()}
        try:
            self.ctx = gl.create_standalone_context(require=330)
        except Exception:  # noqa: BLE001 - glcontext backends may raise a plain Exception
            self.ctx = gl.create_standalone_context(require=330, backend="egl")
        c = self.ctx
        self.shader = c.program(
            vertex_shader=(KIT / "studio.vert").read_text(),
            fragment_shader=(KIT / "studio.frag").read_text(),
        )
        self.vaos = {}
        with np.load(root / "rig.npz") as profiles:
            for key in profiles.files:
                buf = c.buffer(profiles[key].tobytes())
                self.vaos[key] = c.vertex_array(
                    self.shader, [(buf, "3f 3f 2f", "xyz", "normal", "uv")]
                )
        size = (self.w, self.h)
        samples = min(4, c.max_samples)
        self.canvas = c.simple_framebuffer(size, samples=samples)
        self.frame = c.simple_framebuffer(size)
        self.maps = {}
        self.logo = None
        if spec.get("logo"):
            self.logo = Image.open(root / spec["logo"]).convert("RGBA")
            self.logo.thumbnail((int(self.r * 200), int(self.r * 168)), Image.Resampling.LANCZOS)
        # Low silver studio bounce on the backdrop, sampled only from locked roles.
        y, x = np.ogrid[-1 : 1 : self.h * 1j, -1 : 1 : self.w * 1j]
        self.walls = []
        for side in [-1, 1]:
            pool = np.exp(-2.7 * ((x - 0.62 * side + 0.24 * y) ** 2 + 0.52 * (y + 1) ** 2))
            level = (1.08 * pool + 0.08 * (1 - y))[:, :, None]
            g = np.array(self.cols["ground"])
            wall = 255 * (g + (np.array(self.cols["surface"]) - g) * level)
            self.walls.append(Image.fromarray(wall.clip(0, 255).astype("uint8")))
        self.canvas.use()
        c.enable(gl.DEPTH_TEST)

    def transfer(self, name, im):
        tex = self.ctx.texture(im.size, 4, im.tobytes())
        tex.repeat_x = tex.repeat_y = False
        tex.build_mipmaps()
        self.maps[name] = tex

    def label(self, name, text, color, drum=False):
        if name in self.maps:
            return name
        h = 917 if drum else 640
        im = Image.new("RGBA", (640, h))
        f = fit(self.font, text, 552 if drum else 355, 508, 560)
        ImageDraw.Draw(im).text((320, h / 2 - 6), text, font=f, fill=self.hex[color], anchor="mm")
        self.transfer(name, im)
        return name

    def print_face(self, s, slip):
        name = ("panel", self.i)
        if name in self.maps:
            return name
        w, h = (1250, 1550) if slip else (1800, 1192)
        if s.get("image"):
            im = Image.open(self.root / s["image"]).convert("RGBA")
            if abs(im.width / im.height - w / h) > 0.045:
                raise ValueError("Crop image to the actual face ratio first")
            self.transfer(name, im)
            return name
        im = Image.new("RGBA", (w, h))
        d = ImageDraw.Draw(im)
        fg = self.hex["ground" if slip else "ink"]
        low = self.hex["surface" if slip else "silver"]

        def line(x, y, text, size, width, align="lm", col=fg):
            f = fit(self.font, text, size, width, 535)
            if f.size < (56 if slip else 55):
                raise ValueError("Shorten surface text: " + text)
            d.text((x, y), text, fill=col, font=f, anchor=align)

        line(110, 170, s["title"], 118 if slip else 121, w - 220)
        d.line((110, 295, w - 110, 295), fill=low, width=3)
        rows = s["rows"]
        for j, (a, b) in enumerate(rows):
            y = 430 + (810 if slip else 386) * j / max(1, len(rows) - 1)
            big = slip and j == len(rows) - 1
            if big:
                for x in range(110, w - 110, 34):
                    d.line((x, y - 170, x + 18, y - 170), fill=low, width=5)
            line(110, y, a, 109 if big else (94 if slip else 84), w * 0.43, col=low)
            line(w - 110, y, b, 161 if big else (107 if slip else 94), w * 0.36, "rm")
        if not slip:
            d.rounded_rectangle((100, 934, w - 100, 1082), 74, fill=fg)
            line(w / 2, 1002, s["action"], 76, w - 280, "mm", self.hex["ground"])
        self.transfer(name, im)
        return name

    def put(self, part, tr, role="surface", decal=None, satin=0.8, curl=0.0, seam=0.0):
        if None not in self.maps:
            self.transfer(None, Image.new("RGBA", (1, 1)))
        self.maps[decal].use(0)
        p = self.shader
        p["pose"].write(np.ascontiguousarray(tr.T, "f4").tobytes())
        p["curl"].value = curl
        p["cutout"].value = float(decal == "cursor")
        p["paint"].value = self.cols[role]
        p["satin"].value = satin
        p["seam"].value = seam
        self.vaos[part].render()

    def camera(self, x, y, k):
        self.shader["camera"].value = (x / 960 - 1, 1 - y / 540, k / 540)

    def object(self, s, t, q, d):
        kind = s["layout"]
        # Accelerate out, let the pivot and key travel land separately.
        lift = 1 - snap((t + (9 if self.i == 0 else 0)) / 42)
        drift = snap(q * 0.42)
        yaw = (-26 + drift * 16 + lift * 44 + 29 * d) * (-1 if self.i % 3 == 2 else 1)
        fly = exp(0.18 * drift - 0.23 * lift + 0.34 * d)
        if kind in ("keys", "pair"):
            labels = s["keys"]
            n = len(labels)
            double = n > 5
            columns = (n + 1) // 2 if double else n
            pair = kind == "pair"
            w = 815 if not pair else 1300
            scale = min(244 if pair else 195, w / (columns * 1.76))
            self.camera(960 if pair else 1325, 615 if pair else 524 + 44 * (1 - drift), scale * fly)
            base = pose(rx=14 - 12 * drift, ry=yaw, rz=(-10 if pair else -13) + drift * 8)
            for j, cap in enumerate(labels):
                v = 1 - snap((t - 2 * j + (12 if self.i == 0 else 0)) / 29)
                picked = j in s.get("active", [])
                strike = max(0.0, 1 - abs(t - self.contact) / 7)
                amp = snap(strike * 0.56)
                x = j % columns - (columns - 1) / 2
                y = (0.5 - j // columns) * 1.78 if double else -0.11 * x * x
                tr = base @ pose(
                    x * 1.76,
                    y + v * 0.7,
                    v * 0.55 - 0.18 * amp * picked,
                    rx=-v * 55,
                    ry=6 * x,
                    rz=6 * x if pair else 0,
                )
                self.put("key", tr @ pose(z=-0.22, sx=1.018, sy=1.018), "surface")
                color = "accent" if picked and t >= self.contact else "ink"
                name = self.label((cap, "ground"), cap, "ground")
                self.put("key", tr, color, name, 0.56)
        elif kind == "counter":
            value = s["value"]
            self.camera(960, 533 + 130 * lift, 183 * fly)
            base = pose(
                ry=yaw * 0.73,
                rx=14 - 10 * drift,
                rz=(12 - 9 * drift) * (-1 if self.i % 3 == 0 else 1),
            )
            self.put(
                "case",
                base @ pose(z=-0.25, sx=(len(value) * 1.39 + 0.39) / 5.96),
                "silver",
                satin=0.89,
            )
            for j, char in enumerate(value):
                a = 1 - snap((t - self.contact + 17 - j * 2) / 26)
                tile = base @ pose((j - (len(value) - 1) / 2) * 1.39, 0, 0.2, rx=88 * a)
                self.put(
                    "flap",
                    tile,
                    "surface",
                    self.label((char, "ink", "flap"), char, "ink", True),
                    0.9,
                    seam=1.0,
                )
        elif kind in ("panel", "receipt"):
            slip = kind == "receipt"
            x = 1260 if slip else 960
            self.camera(x, 546 + (440 if slip else -220) * lift, 147 * fly if slip else 172 * fly)
            tr = pose(ry=yaw * 0.62, rx=-14 + drift * 9, rz=10 - 7 * drift)
            if slip:
                self.put("rail", tr @ pose(0, 2.35, -0.295), "surface")
                self.put("slip", tr, "ink", self.print_face(s, True), 0.12, 0.09 + lift * 0.43)
            else:
                self.put("panel", tr @ pose(z=-0.16, sx=1.015, sy=1.02), "silver")
                self.put("panel", tr, "surface", self.print_face(s, False), 0.24)
                if not s.get("image"):
                    # Place a real moving cursor on the same local plane as the affine control.
                    key = "cursor"
                    if key not in self.maps:
                        tex = Image.new("RGBA", (256, 256))
                        ImageDraw.Draw(tex).polygon(
                            [(19, 24), (210, 127), (129, 147), (92, 223)],
                            fill=self.hex["ground"],
                            outline=self.hex["ink"],
                            width=10,
                        )
                        self.transfer(key, tex)
                    v = 1 - snap(t / max(1, self.contact))
                    hit = exp(-abs(t - self.contact) * 0.51)
                    self.put(
                        "key",
                        tr
                        @ pose(
                            1.33 + v * 0.99,
                            -1.47 + v * 1.96,
                            0.255 - 0.041 * hit,
                            sx=0.25,
                            sy=0.25,
                            sz=0.015,
                        ),
                        "ink",
                        key,
                        0.0,
                    )
        elif kind == "type":
            self.camera(960, 818 + 70 * d, 118 * fly)
            base = pose(ry=yaw, rz=4 - 6 * drift, rx=45)
            for j in range(7):
                v = 1 - snap((t - j * 2) / 32)
                self.put(
                    "rail",
                    base @ pose((j - 3) * 1.26, -v * 0.28, 0, rz=90, ry=60 * v, sx=0.54, sy=1.8),
                    "accent" if j == 3 else "silver",
                )

    def words(self, im, s, t, q, d):
        kind = s["layout"]
        a = 1 - snap((t + (10 if not self.i else 0)) / 32)
        title = s["title"]
        x, y, size, m, align = {
            "keys": (155, 478, 142, 667, "l"),
            "counter": (960, 172, 87, 1460, "m"),
            "pair": (960, 176, 114, 1470, "m"),
            "type": (960, 365, 278, 1600, "m"),
            "lock": (960, 496, 164, 1130, "m"),
            "receipt": (155, 455, 99, 660, "l"),
        }.get(kind, (0, 0, 0, 0, "m"))
        if not size:
            return
        if kind == "receipt":
            title = s.get("note", "")
        drift = 1 - exp(-1.5 * q)
        x += (a * 106 - 140 * d + (drift - 0.5) * 28) if kind != "lock" else 110 * a
        y += a * (6 if kind in ("pair", "type") else 67) - (drift * 19 if kind != "lock" else 0)
        draw = ImageDraw.Draw(im)
        lines = title.split("\n")
        if kind == "lock":
            # Timed to a 32 frame reveal. Preserve subpixel motion through the final settling frames.
            a = (exp(-2.2 * clamp(t / 32)) - exp(-2.2)) / (1 - exp(-2.2))
            x = 960 + 260 * a
            y = 496 + 75 * a
        if kind == "lock" and self.logo:
            x += self.logo.width / self.r * 0.5 + 16
        for j, line in enumerate(lines):
            off = (j - (len(lines) - 1) * 0.5) * size
            rise = (0 if kind in ("pair", "type") else 55) * (1 - snap((t - 3 * j) / 22))
            f = fit(self.font, line, int(size * self.r), m * self.r)
            if f.size < 64 * self.r:
                raise ValueError("Shorten headline: " + line)
            draw.text(
                (x * self.r, (y + off + rise) * self.r),
                line,
                self.hex["ink"],
                f,
                anchor=align + "m",
            )
        if kind == "lock" and self.logo:
            im.paste(
                self.logo,
                (
                    int(x * self.r - f.getlength(title) / 2 - 34 * self.r - self.logo.width),
                    int(y * self.r - self.logo.height / 2),
                ),
                self.logo,
            )
        if kind == "receipt":
            return
        if s.get("note"):
            ny = {
                "keys": y + size * len(lines) * 0.5 + 59 + rise,
                "counter": 908,
                "type": 591,
                "pair": 935,
                "lock": 649 + a * 143,
            }[kind]
            f = fit(
                self.font, s["note"], int((58 if kind == "lock" else 50) * self.r), m * self.r, 480
            )
            if f.size < 40 * self.r:
                raise ValueError("Shorten note: " + s["note"])
            draw.text(
                (x * self.r, ny * self.r), s["note"], self.hex["silver"], f, anchor=align + "m"
            )

    def inlay(self, side):
        """Two physical leaves carry the brand through the occlusion."""
        name = ("door", side)
        if name in self.maps:
            return name
        full = Image.new("RGBA", (1536, 1580))
        if self.logo:
            mark = Image.open(self.root / self.spec["logo"]).convert("RGBA")
            mark.thumbnail((450, 400), Image.Resampling.LANCZOS)
            full.paste(mark, ((1536 - mark.width) // 2, (1580 - mark.height) // 2))
        else:
            brand = self.spec["brand"]
            f = fit(self.font, brand, 159, 1030)
            ImageDraw.Draw(full).text((768, 779), brand, font=f, fill=self.hex["ink"], anchor="mm")
        x = 0 if side < 0 else 768
        self.transfer(name, full.crop((x, 0, x + 768, 1580)))
        return name

    def frame_at(self, f):
        i = self.i = bisect.bisect_right(self.cuts, f) - 1
        shot = self.spec["shots"][i]
        event = self.T[i]
        t = f - event["frame"]
        self.contact = event["contact"] - event["frame"]
        remaining = event["end"] - f
        q = t / (t + remaining)
        d = 1 - snap((remaining - 1) / 19) if i + 1 < len(self.T) else 0.0
        self.canvas.use()
        self.canvas.clear(0.0, 0.0, 0.0, 0.0)
        self.shader["white"].value = self.cols["ink"]
        self.shader["time"].value = -0.94 + 1.65 * snap(q * 0.46)
        self.object(shot, t, q, d)
        self.ctx.copy_framebuffer(self.frame, self.canvas)
        fg = Image.frombytes(
            "RGBA", (self.w, self.h), self.frame.read(components=4), "raw", "RGBA", 0, -1
        )
        im = (
            self.walls[i % 2].copy()
            if shot["layout"] != "lock"
            else Image.new("RGB", (self.w, self.h), self.hex["ground"])
        )
        im.paste(fg, mask=fg.getchannel("A"))
        self.words(im, shot, t, q, d)
        if i + 1 < len(self.T) and remaining <= 11:
            join = self.spec["shots"][i + 1]["join"]
            dt = -remaining
        else:
            join, dt = shot["join"], t
        if abs(dt) <= 18 and join != "cut":
            self.canvas.use()
            self.canvas.clear(0, 0, 0, 0)
            self.camera(960, 540, 330)
            self.shader["time"].value = -0.38 + 0.52 * (1 - exp(-dt * 0.054))
            u = (1 - exp(-1.72 * clamp(abs(dt) / (18 if dt >= 0 else 12)))) / (1 - exp(-1.72))
            if join == "doors":
                for side in [-1, 1]:
                    is_end = (i if dt >= 0 else i + 1) == len(self.T) - 1
                    self.put(
                        "blade",
                        pose(side * (1.625 + u * 3.55), ry=-side * 40 * u),
                        "surface",
                        None if is_end else self.inlay(side),
                        satin=1.4,
                    )
            else:
                sign = 1 if dt >= 0 else -1
                if join == "whip":
                    self.put(
                        "blade",
                        pose(sign * 7.6 * u, rz=-12, ry=23 * u, sx=2.24),
                        "surface",
                        satin=1.5,
                    )
                if join == "feed":
                    self.put(
                        "blade",
                        pose(y=sign * 6 * u, rx=-34 * u, sx=2.18, sy=0.67),
                        "surface",
                        satin=1.26,
                    )
            self.ctx.copy_framebuffer(self.frame, self.canvas)
            overlay = Image.frombytes(
                "RGBA", (self.w, self.h), self.frame.read(components=4), "raw", "RGBA", 0, -1
            )
            im.paste(overlay, mask=overlay.getchannel("A"))
        return im
