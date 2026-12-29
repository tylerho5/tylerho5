"""Draws the README's floating PR factories. Run `python3 factory.py` to rewrite day.svg and night.svg."""
import heapq
import math
from itertools import groupby

W, H, C = 1240, 1120, 40
BEAT = 1.05          # seconds per conveyor step
OPENING_BEAT = 26.56  # freeze on a hammer strike for reduced motion
MOVE = 0.42          # share of a beat spent moving
HIT = 0.68           # when in a beat a stamp lands
Z = 0.32             # belt height

THEMES = {
    "day": dict(grass="#8fd16a", grass2="#86c962", dirt="#b9814f", rock="#8c7a75", pad="#dfe4ea", pad2="#d5dbe3",
                shadow="#000000", so=.21, belt="#4a5368", tread="#69738a", side="#8d99ad", steel="#b8c3d3",
                dark="#343c50", yellow="#ffc22e", blue="#3f6df2", hole="#262c3d", lamp="#ffe9a8", led="#5be08b",
                screen="#1f2a48", bot="#ffffff", eye="#1f2a48", wood="#d99a5b", smoke="#cfd9e6", cloud="#d9e5f2",
                issue="#ffffff", open="#2da44e", merged="#8250df", closed="#e5484d", ink="#ffffff", note="#ffe45c",
                leaf="#3fa35b", leaf2="#58b86a", water="#58b9f0", foam="#d8f1ff", paper="#ffffff", glow=0),
    "night": dict(grass="#2f6b52", grass2="#2b634c", dirt="#6b4a3a", rock="#4a4458", pad="#3a425c", pad2="#353d56",
                  shadow="#000000", so=.28, belt="#232a40", tread="#465070", side="#56617f", steel="#717c9b",
                  dark="#252b42", yellow="#e6a21f", blue="#3a5bd0", hole="#ffb648", lamp="#ffd36b", led="#6dffa2",
                  screen="#0c1226", bot="#d5ddf2", eye="#10162b", wood="#a46f42", smoke="#5d6886", cloud="#232c42",
                  issue="#e8ebf5", open="#2fb457", merged="#9366f0", closed="#f0525a", ink="#ffffff", note="#ffdf57",
                  leaf="#1f6a50", leaf2="#2a7d5b", water="#2f74c0", foam="#9fd2ff", paper="#eef1fa", glow=1),
}

# 16x16 line icons, centred on 8,8
ICONS = {
    "issue": '<circle cx="8" cy="8" r="6.2"/><circle cx="8" cy="8" r="1.2"/>',
    "pr": '<circle cx="3.8" cy="3.4" r="1.9"/><circle cx="3.8" cy="12.6" r="1.9"/><circle cx="12.2" cy="12.6" r="1.9"/>'
          '<path d="M3.8 5.3v5.4M12.2 10.7V6q0-2.6-2.6-2.6H8M10 .9L7.5 3.4 10 5.9"/>',
    "merge": '<circle cx="3.8" cy="3.4" r="1.9"/><circle cx="3.8" cy="12.6" r="1.9"/><circle cx="12.4" cy="8.6" r="1.9"/>'
             '<path d="M3.8 5.3v5.4M3.8 5.3q.8 3.3 6.7 3.3"/>',
    "x": '<path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/>',
    "check": '<path d="M2.8 8.6l3.6 3.6 6.8-7.6"/>',
    "code": '<path d="M4.6 4L1 8l3.6 4M11.4 4L15 8l-3.6 4M9.3 2.6L6.7 13.4"/>',
}


def f(n):
    return f"{n:.1f}".rstrip("0").rstrip(".") if abs(n) >= .05 else "0"


def iso(x, y, z=0):
    return (x - y) * C, (x + y) * C / 2 - z * C


def pts(ps):
    return " ".join(f"{f(a)},{f(b)}" for a, b in ps)


def rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, k):
    return "#" + "".join(f"{round(p + (q - p) * k):02x}" for p, q in zip(rgb(a), rgb(b)))


def tone(c, k):
    return mix(c, "#ffffff", k) if k > 0 else mix(c, "#000000", -k)


def poly(ps, fill, extra=""):
    return f'<path d="M{pts(ps)}Z" fill="{fill}" {extra}/>'


def tile_path(x0, y0, x1, y1):
    return "M" + pts([iso(x0, y0), iso(x1, y0), iso(x1, y1), iso(x0, y1)]) + "Z"


def top(x0, y0, x1, y1, z, fill, extra=""):
    return poly([iso(x0, y0, z), iso(x1, y0, z), iso(x1, y1, z), iso(x0, y1, z)], fill, extra)


def facey(x0, x1, y, z0, z1, fill, extra=""):
    """A panel on the lower-left side of a box."""
    return poly([iso(x0, y, z0), iso(x1, y, z0), iso(x1, y, z1), iso(x0, y, z1)], fill, extra)


def facex(x, y0, y1, z0, z1, fill, extra=""):
    """A panel on the lower-right side of a box."""
    return poly([iso(x, y0, z0), iso(x, y1, z0), iso(x, y1, z1), iso(x, y0, z1)], fill, extra)


def box(x0, y0, z0, x1, y1, z1, col):
    return (top(x0, y0, x1, y1, z1, tone(col, .28)) + facey(x0, x1, y1, z0, z1, col)
            + facex(x1, y0, y1, z0, z1, tone(col, -.2)))


def cbox(x, y, z, w, l, h, col):
    return box(x - w / 2, y - l / 2, z, x + w / 2, y + l / 2, z + h, col)


def g(body, style="", extra=""):
    if not style and not extra:
        return body
    attrs = (f' style="{style}"' if style else "") + (" " + extra if extra else "")
    return f'<g{attrs}>{body}</g>'


def at(p, body, k=1):
    return f'<g transform="translate({f(p[0])} {f(p[1])}){f" scale({k})" if k != 1 else ""}">{body}</g>'


def tr(p):
    return f"transform:translate({f(p[0])}px,{f(p[1])}px)"


def arm_colors(t, shaded):
    # Match the darker right faces of the isometric bodies.
    base = tone(t["bot"], -.2) if shaded else t["bot"]
    lit = mix(base, t["bot"], .28) if shaded else mix(base, t["steel"], .16)
    return lit, mix(base, t["eye"], .26)


def mitten(t, shaded=False):
    lit, shadow = arm_colors(t, shaded)
    return (f'<circle r="5" fill="{shadow}"/>'
            f'<path d="M-5 0a5 5 0 0 1 9.8-1.4A5.7 5.7 0 0 1-5 0" fill="{lit}"/>')


def sleeve(t, bar, shaded=False):
    lit, shadow = arm_colors(t, shaded)
    return at((1.2, 1.5), g(bar, f'stroke:{shadow}')) + g(bar, f'stroke:{lit}')


def stick(t, shoulder, targets, animate, shaded=False):
    """Stretch a straight arm to the hand without scaling the hand or its tool."""
    frames, angle = [], 0
    for beat, (x, y) in targets:
        dx, dy = x - shoulder[0], y - shoulder[1]
        angle += math.remainder(math.degrees(math.atan2(dy, dx)) - angle, 360)
        frames.append((beat, f"transform:rotate({f(angle)}deg) scaleX({f(math.hypot(dx, dy))})"))
    bar = g('<path d="M0 0h1" stroke-width="6"/>', animate(frames))
    return at(shoulder, sleeve(t, bar, shaded))


def icon(name, col, size, w=2.2):
    return (f'<g transform="scale({size / 16:.2f}) translate(-8 -8)" fill="none" stroke="{col}" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def on_side(x, y, z, body):
    """Lays flat artwork on the lower-left side of a box."""
    a, b = iso(x, y, z)
    return f'<g transform="matrix(1 .5 0 1 {f(a)} {f(b)})">{body}</g>'


def window(spans, life):
    """Keyframes that show something only during the given beat spans."""
    e, merged = .002, []
    for a, b in sorted(spans):
        if merged and a - merged[-1][1] < .01:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    fr = [(0, f"opacity:{int(merged[0][0] == 0)}")]
    for a, b in merged:
        if a:
            fr += [(a - e, "opacity:0"), (a, "opacity:1")]
        fr += [(b - e, "opacity:1"), (b, "opacity:0")] if b < life else [(life, "opacity:1")]
    return fr if fr[-1][0] == life else fr + [(life, "opacity:0")]


def paint_order(things):
    """Sorts boxes (x0, y0, z0, x1, y1, z1) back to front. Two boxes are compared only if they overlap on screen."""
    n, e = len(things), .011
    after, waits = [[] for _ in range(n)], [0] * n
    spans = [((x0 - y1, x1 - y0), (x0 - z1, x1 - z0), (y0 - z1, y1 - z0)) for (x0, y0, z0, x1, y1, z1), *_ in things]
    behind = lambda a, b: any(a[i + 3] <= b[i] + e for i in range(3))
    for i in range(n):
        for j in range(i + 1, n):
            if any(p[1] <= q[0] + e or q[1] <= p[0] + e for p, q in zip(spans[i], spans[j])):
                continue
            a, b = things[i][0], things[j][0]
            ab, ba = behind(a, b), behind(b, a)
            if not ab and not ba:
                # Blocks following each other sweep through the same space, one after the other.
                if not (things[i][2] and things[j][2]):
                    raise ValueError(f"these overlap in space: {a} {b}")
                ab = a[0] + a[1] + a[3] + a[4] <= b[0] + b[1] + b[3] + b[4]
            i2, j2 = (i, j) if ab else (j, i)
            after[i2].append(j2)
            waits[j2] += 1
    key = lambda i: (sum(things[i][0][:2]), i)
    ready = [key(i) for i in range(n) if not waits[i]]
    heapq.heapify(ready)
    out = []
    while ready:
        i = heapq.heappop(ready)[1]
        out.append(things[i])
        for j in after[i]:
            waits[j] -= 1
            if not waits[j]:
                heapq.heappush(ready, key(j))
    if len(out) != n:
        raise ValueError("objects block each other in a circle")
    # Only adjacent belt loads with identical motion and clipping can travel as one layer.
    layers = []
    for motion, items in groupby(out, key=lambda item: item[3]):
        body = "".join(item[1] for item in items)
        if motion:
            step, clip = motion
            body = g(body, step)
            if clip:
                body = g(body, extra=clip)
        layers.append(body)
    return "".join(layers)


class Sheet:
    """Styles and definitions shared by every island."""

    def __init__(self):
        self.names, self.css, self.defs = {}, [], []

    def anim(self, frames, beats, start=0, ease="linear"):
        """frames: [(beat, css)]. Returns a style that loops them every `beats`."""
        body = "".join(f"{b / beats * 100:.3f}".rstrip("0").rstrip(".") + f"%{{{css}}}" for b, css in frames)
        if body not in self.names:
            self.names[body] = f"k{len(self.names)}"
            self.css.append(f"@keyframes {self.names[body]}{{{body}}}")
        duration = round(beats * BEAT, 4)
        delay = round(((start - OPENING_BEAT) % beats - beats) * BEAT, 4)
        return f"animation:{self.names[body]} {duration}s {ease} {delay}s infinite"

    def clip(self, ps):
        self.defs.append(f'<clipPath id="c{len(self.defs)}"><polygon points="{pts(ps)}"/></clipPath>')
        return f'clip-path="url(#c{len(self.defs) - 1})"'


GLIDE = "animation-timing-function:cubic-bezier(.5,0,.3,1)"
EASE = "animation-timing-function:ease-in-out"


class Island:
    def __init__(self, sheet, theme, tag, tiles, pads=(), cycle=6):
        self.s, self.t, self.tag, self.tiles, self.cycle = sheet, theme, tag, tiles, cycle
        self.anim, self.clip = sheet.anim, sheet.clip
        self.ground, self.things, self.over = [], [], []
        self.cast, self.contact, self.deck_shadow = [], [], ""
        self.land(pads)
        self.symbols()

    def put(self, bounds, body, moving=False, motion=None):
        self.things.append((bounds, body, moving, motion))

    def svg(self):
        # Clip both shadow passes to the island, including the gap under the bridge.
        outline = []
        for x, y in sorted(self.tiles):
            if (x - 1, y) in self.tiles:
                continue
            end = x + 1
            while (end, y) in self.tiles:
                end += 1
            outline.append(top(x, y, end, y + 1, 0, "white"))
        self.s.defs.append(f'<clipPath id="{self.tag}land">{"".join(outline)}</clipPath>')
        cast = f'<path d="{"".join(self.cast)}" fill="#12182e"/>' + self.deck_shadow
        shadows = g(cast, f'opacity:{self.t["so"]}') + f'<path d="{"".join(self.contact)}" fill="#17182c" fill-opacity=".16"/>'
        return ("".join(self.ground) + g(shadows, extra=f'clip-path="url(#{self.tag}land)"')
                + paint_order(self.things) + "".join(self.over))

    # Ground
    def land(self, pads):
        t, tiles = self.t, self.tiles
        deep, rough = (.65, 1.9, 3.25, 4.5), (.35, .5, .6, .7)

        def depth(x, y):
            if (x, y) not in tiles:
                return 0
            r = 0
            while r < 3 and all((x + i, y + j) in tiles for i in range(-r - 1, r + 2) for j in range(-r - 1, r + 2)
                                if abs(i) + abs(j) <= r + 1):
                r += 1
            return deep[r] + ((x * 7 + y * 13 + x * y * 3) % 5) / 5 * rough[r]
        order = sorted(tiles, key=sum)
        for x, y in order:
            dep = depth(x, y)
            for side, near, dark in ((lambda *a: facey(x, x + 1, y + 1, *a), depth(x, y + 1), 0),
                                     (lambda *a: facex(x + 1, y, y + 1, *a), depth(x + 1, y), -.2)):
                if near >= dep:
                    continue
                if dep > .8:
                    self.ground.append(side(-dep, -min(near, .8), tone(t["rock"], dark - .05 * ((x * 3 + y * 7) % 4) - .048 * dep)))
                if near < .8:
                    self.ground.append(side(-min(dep, .8), -near, tone(t["dirt"], dark)))
                if not near:
                    self.ground.append(side(-.36, -.18, tone(t["dirt"], dark - .27)))
                    self.ground.append(side(-.2, 0, tone(t["grass2"], dark)))
            if (x, y + 1) not in tiles and (x * 3 + y) % 5 == 0 and (x, y) not in {(-7, 5), (-6, 5), (-5, 5)}:
                for i, length in enumerate((.72, 1.22, .45)):
                    u = x + .16 + .19 * i
                    self.ground.append(facey(u, u + .17, y + 1, -length, -.08, t["leaf2" if i == 1 else "leaf"]))
        floors = {}
        for x, y in order:
            a, b = ("pad", "pad2") if any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in pads) else ("grass", "grass2")
            floors.setdefault(t[a] if (x + y) % 2 else t[b], []).append(tile_path(x, y, x + 1, y + 1))
        self.ground.extend(f'<path d="{"".join(tiles)}" fill="{color}"/>' for color, tiles in floors.items())

    def shadow(self, x0, y0, x1, y1, height=1):
        dx, dy = height * .58, height * .12
        self.cast.append("M" + pts([iso(x0, y0), iso(x1, y0), iso(x1 + dx, y0 + dy), iso(x1 + dx, y1 + dy),
                                   iso(x0 + dx, y1 + dy), iso(x0, y1)]) + "Z")
        self.contact.append(tile_path(x0 - .06, y0 - .06, x1 + .11, y1 + .12))

    def pool(self, x, y, r, col="warm", o=.4):
        if self.t["glow"]:
            a, b = iso(x, y)
            self.ground.append(f'<ellipse cx="{f(a)}" cy="{f(b)}" rx="{r * C:.0f}" ry="{r * C / 2:.0f}" fill="url(#{col})" opacity="{o}"/>')

    # Belts and what rides on them
    def belt(self, x0, y0, x1, y1, dx, dy):
        t = self.t
        self.shadow(x0, y0, x1, y1, Z)
        lines, k = "", int(min(x0, y0)) - 2
        while k < max(x1, y1) + 2:
            a, b = (iso(k, y0 + .1, Z), iso(k, y1 - .1, Z)) if dx else (iso(x0 + .1, k, Z), iso(x1 - .1, k, Z))
            if (x0 if dx else y0) - 1.1 < k < (x1 if dx else y1) + 1.1:
                lines += f"M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}"
            k += .5
        there = tr(iso(dx, dy))
        st = self.anim([(0, f"transform:none;{GLIDE}"), (MOVE, there), (1, there)], 1)
        a0, b0, a1, b1 = (x0, y0 + .06, x1, y1 - .06) if dx else (x0 + .06, y0, x1 - .06, y1)
        c = self.clip([iso(a0, b0, Z), iso(a1, b0, Z), iso(a1, b1, Z), iso(a0, b1, Z)])
        lights = ""
        if t["glow"]:
            for i in range(int(max(x1 - x0, y1 - y0))):
                x, y = (x0 + i + .5, y1) if dx else (x1, y0 + i + .5)
                lights += at(iso(x, y, .14), f'<circle r="9" fill="url(#warm)"/><circle r="1.8" fill="{t["lamp"]}"/>')
        self.put((x0, y0, 0, x1, y1, Z), box(x0, y0, 0, x1, y1, Z, t["side"]) + top(a0, b0, a1, b1, Z, t["belt"])
                 + g(g(f'<path d="{lines}" stroke="{t["tread"]}" stroke-width="2.5"/>', st), extra=c) + lights)

    def symbols(self):
        t = self.t
        note = top(-.24, -.24, .24, .24, 0, t["note"])
        note += "".join(top(-.16, -.14 + i * .14, end, -.09 + i * .14, 0, t["dark"]) for i, end in enumerate((.16, .08, .13)))
        self.s.defs.append(f'<g id="{self.tag}note">{note}</g>')
        for name, col, ic, ink in (("issue", t["issue"], "issue", t["open"]), ("pr", t["open"], "pr", t["ink"]),
                                   ("merged", t["merged"], "merge", t["ink"]), ("sent", t["closed"], "x", t["ink"]),
                                   ("hot", "#ff9a3c", "pr", t["ink"]), ("fixed", t["open"], "pr", t["ink"])):
            body = cbox(0, 0, Z, .76, .76, .72, col) + on_side(0, .38, Z + .36, icon(ic, ink, 21))
            if name != "sent":
                body += top(-.38, -.07, .38, .07, Z + .72, tone(col, -.1 if name == "issue" else .5))
            if name in ("sent", "fixed"):
                body += at(iso(0, 0, Z + .72), self.use("note"))
            self.s.defs.append(f'<g id="{self.tag}{name}">{body}</g>')

    def use(self, name):
        return f'<use href="#{self.tag}{name}"/>'

    def ride(self, sym, path, beat, slots=(0,), show=0, hide=1, lo=(-99, -99), hi=(99, 99), clip=""):
        """Blocks stepping along path. The step into path[i] starts at beat + i, once per slot per cycle.

        Each step is its own box, so blocks sort by where they are. `lo` and `hi` are the mouths of the
        buildings at either end. `show` and `hide` trim the first and last step.
        """
        for i in range(1, len(path)):
            (ax, ay), (bx, by) = path[i - 1], path[i]
            x0, y0 = max(min(ax, bx) - .38, lo[0]), max(min(ay, by) - .38, lo[1])
            x1, y1 = min(max(ax, bx) + .38, hi[0]), min(max(ay, by) + .38, hi[1])
            if x0 >= x1 or y0 >= y1:
                continue
            a, b = show if i == 1 else 0, hide if i == len(path) - 1 else 1
            there = tr(iso(bx - ax, by - ay))
            step = self.anim([(0, f"transform:none;{GLIDE}"), (MOVE, there), (1, there)], 1)
            block = at(iso(ax, ay), self.use(sym))
            if a or b != 1 or len(slots) != self.cycle:
                spans = [(s + a, s + b) for s in slots]
                block = g(block, self.anim(window(spans, self.cycle), self.cycle, beat + i))
            self.put((x0, y0, Z, x1, y1, Z + .72), block, moving=True, motion=(step, clip))

    def mouth(self, x=None, y=None, mid=0):
        """Clip for blocks leaving a building through its x or y side."""
        a, b, zh, far = mid - .46, mid + .46, 1.2, (x if y is None else y) + 14
        p = (lambda u, v, z: iso(u, v, z)) if y is None else (lambda u, v, z: iso(v, u, z))
        q = x if y is None else y
        return self.clip([p(q, b, Z), p(q, b, zh), p(q, a, zh), p(far, a, zh), p(far, a, Z), p(far, b, Z)])

    def shed(self, x0, y0, x1, y1, h, col, door, extra="", out="x", roof=None):
        """A building with a belt opening on one of its two visible sides."""
        t = self.t
        self.shadow(x0, y0, x1, y1, h)
        body = box(x0, y0, 0, x1, y1, h, col) + facey(x0, x1, y1, 0, .2, t["dark"]) + facex(x1, y0, y1, 0, .2, tone(t["dark"], -.2))
        side = (lambda a, b, *r: facex(x1, a, b, *r)) if out == "x" else (lambda a, b, *r: facey(a, b, y1, *r))
        if door is not None:
            body += side(door - .54, door + .54, Z, 1.28, tone(t["dark"], -.1)) + side(door - .46, door + .46, Z, 1.2, t["hole"])
        if t["glow"] and door is not None:
            body += side(door - .38, door + .38, 1.34, 1.43, t["lamp"])
        if roof:
            body += box(x0 - .08, y0 - .08, h, x1 + .08, y1 + .08, h + .15, roof)
        self.put((x0, y0, 0, x1, y1, h + .15), body + extra)

    def stamp(self, x, y, col, along="x"):
        """The press that turns approved PRs into merges."""
        t = self.t
        dx, dy = (0, .72) if along == "x" else (.72, 0)
        w, l = (.44, .2) if along == "x" else (.2, .44)
        for k in (-1, 1):
            px, py = x + dx * k, y + dy * k
            self.shadow(px - w / 2, py - l / 2, px + w / 2, py + l / 2)
            self.put((px - w / 2, py - l / 2, 0, px + w / 2, py + l / 2, 2.1), cbox(px, py, 0, w, l, 2.1, col))
        down = f"transform:translateY({f(.44 * C)}px)"
        st = self.anim([(0, "transform:none"), (MOVE + .06, "transform:none;animation-timing-function:ease-in"), (HIT - .02, down),
                        (HIT + .1, down + ";animation-timing-function:ease-out"), (.98, "transform:none"), (1, "transform:none")], 1)
        self.put((x - .37, y - .37, 1.05, x + .37, y + .37, 2.1),
                 g(cbox(x, y, 1.75, .16, .16, .6, t["steel"]) + cbox(x, y, 1.5, .74, .74, .26, t["dark"]), st))
        bw, bl = (.7, 1.64) if along == "x" else (1.64, .7)
        self.put((x - bw / 2, y - bl / 2, 2.1, x + bw / 2, y + bl / 2, 2.5), cbox(x, y, 2.1, bw, bl, .4, col))

    # Robots
    def face(self, x, y, z, side, sleep=False, start=0, gaze=""):
        t = self.t
        z0, z1 = (z + .9, z + .94) if sleep else (z + .86, z + 1.04)
        blink = "" if sleep else self.anim([(0, "opacity:1"), (4.6, "opacity:1"), (4.62, "opacity:0"), (4.75, "opacity:0"),
                                           (4.77, "opacity:1"), (7, "opacity:1")], 7, start * 1.7)
        if side == "y":
            p = lambda a, b, lo, hi, c: facey(x + a, x + b, y + .28, lo, hi, c)
        else:
            p = lambda a, b, lo, hi, c: facex(x + .33, y + a * .85, y + b * .85, lo, hi, c)
        return (p(-.26, .26, z + .8, z + 1.12, t["eye"])
                + g(g(p(-.17, -.06, z0, z1, t["led"]) + p(.06, .17, z0, z1, t["led"]), blink), gaze))

    def robot(self, x, y, side="y", z=0, sleep=False, beat=1, start=0, walk=False, face=None, col=None, arms="", glance="", turn=""):
        t = self.t
        l, r = (cbox(x + dx, y, z, .16, .22, .2, t["dark"]) for dx in (-.13, .15))
        if walk:
            step = [(0, "transform:none"), (.12, "transform:translateY(-4px)"), (.25, "transform:none"), (.5, "transform:none")]
            l, r = g(l, self.anim(step, .5)), g(r, self.anim(step, .5, .25))
        near = ""
        if not arms:
            for sign in (-1, 1):
                ax, ay = (x + sign * .28, y) if side == "y" else (x, y + sign * .21)
                sx, sy = iso(ax, ay, z + .56)
                shaded = (side == "y") == (sign > 0)
                if walk:
                    swing = lambda frames: self.anim(frames, .5, sign * .125, "ease-in-out")
                    targets = [(0, (sx - 6, sy + 15)), (.25, (sx + 6, sy + 13)), (.5, (sx - 6, sy + 15))]
                    arm = stick(t, (sx, sy), targets, swing, shaded) + g(mitten(t, shaded), swing([(beat, tr(pos)) for beat, pos in targets]))
                else:
                    arm = at((sx, sy), sleeve(t, '<path d="M0 0v14" stroke-width="6"/>', shaded) + at((0, 14), mitten(t, shaded)))
                if sign < 0:
                    arms = arm
                else:
                    near = arm
        a, b = iso(x, y, z + 1.2)
        bob = self.anim([(0, "transform:none"), (beat * .5, f"transform:translateY({1.5 if sleep else 2.5}px)"),
                         (beat, "transform:none")], beat, start, "ease-in-out")
        face = self.face(x, y, z, side, sleep, start) if face is None else face
        return (l + r + arms + cbox(x, y, z + .18, .56, .42, .5, col or t["bot"]) + near
                + g(g(g(cbox(x, y, z + .74, .66, .56, .46, t["bot"]) + face
                    + f'<path d="M{f(a)} {f(b)}v-9" stroke="{t["dark"]}" stroke-width="2.5"/>'
                      f'<circle cx="{f(a)}" cy="{f(b - 11)}" r="3.5" fill="{t["yellow"]}"/>', bob), glance), turn))

    def stand(self, x, y, side="y", **k):
        self.shadow(x - .28, y - .2, x + .28, y + .2)
        self.put((x - .33, y - .28, 0, x + .33, y + .28, 1.3), self.robot(x, y, side, **k))

    def sleeper(self, x, y):
        period, wake = 120 / BEAT, OPENING_BEAT + 60 / BEAT
        visible = lambda *spans: self.anim(window(spans, period), period, wake)
        move = lambda frames: self.anim(frames, period, wake, "ease-in-out")
        asleep = visible((0, .18), (3.05, period))
        peek = move([(.18, tr((0, 0))), (.45, tr((-3, -1))), (1.1, tr((-3, -1))),
                     (1.24, tr((2, 1))), (2.5, tr((2, 1))), (2.85, tr((0, 2)))])
        eyes = g(self.face(x, y, 0, "y", sleep=True), asleep)
        eyes += g(self.face(x, y, 0, "y", gaze=peek), visible((.18, 1.22), (2.46, 3.05)))
        eyes += g(self.face(x, y, 0, "x", gaze=peek), visible((1.22, 2.46)))
        glance = move([(0, tr((0, 0))), (.18, tr((0, 2))), (.32, tr((0, -4))), (.5, tr((-3, -1))),
                       (1.1, tr((-3, -1))), (1.35, tr((4, -2))), (2.35, tr((4, -2))),
                       (2.6, tr((0, 0))), (3.12, tr((0, 4))), (3.5, tr((0, 0))), (period, tr((0, 0)))])
        self.stand(x, y, "y", sleep=True, beat=4, face=eyes, glance=glance)
        snores = ""
        for i in range(3):
            st = self.anim([(0, "transform:scale(.5);opacity:0"), (1.2, "opacity:1"),
                            (6, "transform:translate(20px,-40px) scale(1.2);opacity:0")], 6, i * 2)
            snores += f'<path d="M0 0h9l-9 10h9" fill="none" stroke="{self.t["paper"]}" stroke-width="3" style="{st}"/>'
        fade = move([(0, "opacity:1"), (.18, "opacity:0"), (3.15, "opacity:0"), (3.8, "opacity:1"), (period, "opacity:1")])
        self.over.append(at(iso(x + .3, y, 1.4), g(snores, fade)))

    def stroll(self, x0, x1, y, beats=16, load=""):
        """A robot walking back and forth along x."""
        far, half = tr(iso(x1 - x0, 0)), beats / 2
        st = self.anim([(0, "transform:none"), (half - 2, far), (half, far), (beats - 2, "transform:none"), (beats, "transform:none")], beats)
        ahead = self.anim(window([(0, half), (beats - 1.2, beats)], beats), beats)
        body = self.robot(x0, y, side="x", walk=True, face=g(self.face(x0, y, 0, "x"), ahead)) + load
        self.put((x0 - .33, y - .28, 0, x1 + .33, y + .28, 1.3),
                 g(top(x0 - .3, y - .15, x0 + .3, y + .4, 0, self.t["shadow"], f'opacity="{self.t["so"]}"') + body, st))

    # Props
    def puff(self, x, y, z, r, n, beats, rise, drift, col=None):
        st = [(0, "transform:translate(0,0) scale(.4);opacity:0"), (beats * .15, "opacity:.75"),
              (beats, f"transform:translate({drift}px,{-rise}px) scale(1.7);opacity:0")]
        return "".join(at(iso(x, y, z), f'<circle r="{r}" fill="{col or self.t["smoke"]}" style="{self.anim(st, beats, i * beats / n)}"/>')
                       for i in range(n))

    def crate(self, x, y, z=0, s=.8, col=None):
        col, h = col or self.t["wood"], s / 2
        if not z:
            self.shadow(x - h, y - h, x + h, y + h, h * 2)
        self.put((x - h, y - h, z, x + h, y + h, z + s * .85), cbox(x, y, z, s, s, s * .85, col)
                 + facey(x - h, x + h, y + h, z + s * .36, z + s * .48, tone(col, -.25))
                 + facex(x + h, y - h, y + h, z + s * .36, z + s * .48, tone(col, -.4)))

    def parcel(self, x, y, sym, z=0):
        """A finished block standing on the ground or on another one."""
        if not z:
            self.shadow(x - .38, y - .38, x + .38, y + .38)
        self.put((x - .38, y - .38, z, x + .38, y + .38, z + .72), at(iso(x, y, z - Z), self.use(sym)))

    def rack(self, x, y, k, lights):
        t = self.t
        s = box(x, y, 0, x + .9, y + 1, 2.3, t["dark"])
        for r in range(6):
            z = .25 + r * .33
            s += facey(x + .1, x + .8, y + 1, z, z + .22, tone(t["dark"], -.35))
            for j in range(3):
                on = (k * 5 + r * 3 + j * 2) % 7
                st = self.anim([(0, "opacity:1"), (.5 + on * .2, "opacity:1"), (.52 + on * .2, "opacity:.15"),
                                (1 + on * .25, "opacity:.15"), (1.02 + on * .25, "opacity:1"), (4, "opacity:1")], 4, on * .6)
                lights.setdefault(st, []).append(facey(x + .17 + j * .15, x + .26 + j * .15, y + 1, z + .07, z + .15,
                                                    t["led"] if (r + k + j) % 5 else t["yellow"]))
        self.shadow(x, y, x + .9, y + 1, 2.3)
        self.put((x, y, 0, x + .9, y + 1, 2.3), s)

    def tree(self, x, y, s=1, kind="pine"):
        t, w = self.t, .475 * s
        body = cbox(x, y, 0, .2 * s, .2 * s, .45 * s, tone(t["wood"], -.3))
        if kind == "round":
            body += cbox(x, y, .4 * s, .95 * s, .95 * s, .75 * s, t["leaf2"]) + cbox(x, y, 1.15 * s, .6 * s, .6 * s, .3 * s, t["leaf2"])
        elif kind == "cactus":
            w = .4 * s
            body = (cbox(x - .28 * s, y, .55 * s, .2 * s, .2 * s, .5 * s, t["leaf"]) + cbox(x - .2 * s, y, .5 * s, .3 * s, .2 * s, .18 * s, t["leaf"])
                    + cbox(x, y, 0, .3 * s, .3 * s, 1.45 * s, t["leaf"])
                    + cbox(x + .22 * s, y, .75 * s, .26 * s, .2 * s, .18 * s, t["leaf"]) + cbox(x + .3 * s, y, .8 * s, .2 * s, .2 * s, .45 * s, t["leaf"]))
        else:
            for ww, z in ((.95, .35), (.7, .8), (.42, 1.25)):
                body += cbox(x, y, z * s, ww * s, ww * s, .46 * s, t["leaf"])
        self.shadow(x - w * .7, y - w * .7, x + w * .7, y + w * .7, 1.5 * s)
        self.put((x - w, y - w, 0, x + w, y + w, 1.75 * s), body)


# The big island at the front

MAIN, BACK = 2, -2   # y of the main belt and of the belt for sent-back PRs
JOIN, REVIEW, STAMP = -5, 2, 5   # x of the stops on the main belt
REVIEW_INTERVAL = 6
FORGE_RETURN = 10    # beats from rejection to the first step on the return belt
DIRECT_RETURN = 3
PEEL = .45           # start lifting the note once the belt stops
STEP = .55           # height of the box the reviewer stands on


LAUNCH_PERIOD = 12


class Home(Island):
    def __init__(self, sheet, theme):
        cut = {(-9, -5), (-8, -5), (-9, -4), (8, -5), (7, -5), (8, -4), (-9, 5), (-8, 5), (-9, 4), (8, 5), (7, 5), (8, 4),
               (-1, 5), (0, 5), (-9, -1), (3, -5)}
        tiles = {(x, y) for x in range(-9, 9) for y in range(-5, 6)} - cut
        tiles -= {(x, y) for x in (-1, 0, 1) for y in range(1, 6)}
        tiles -= {(-2, 5), (8, 3), (7, 4), (-8, 4)}
        tiles |= {(x, y) for x in range(2, 7) for y in range(5, 8)}
        super().__init__(sheet, theme, "a", tiles, [(-6, -3, 4, 3), (4, -1, 9, 3), (6, -2, 7, -1), (2, 3, 6, 8)], cycle=3 * REVIEW_INTERVAL)
        t = self.t
        for p in ((-1.5, -.6, 2.6), (2.5, .5, 2.4), (-4, 3.3, 2.4), (7, 3.4, 2.2), (4.4, 6.4, 2.7)):
            self.pool(*p)
        self.pool(0, -3.2, 3, "cool")
        for x, y, k in [(-7.7, 3.17, .43), (-2.9, 5.6, .43), (6.43, 5.26, .42), (3.5, -3.45, .43), (-5.75, -3.15, .43)]:
            self.tree(x, y, k, "round")
        self.pond()
        if t["glow"]:
            for i in range(7):
                point = iso(-7 + i * .45, 4 + (i % 3) * .6, .65 + (i % 2) * .55)
                blink = self.anim([(0, "opacity:0;transform:none"), (2, "opacity:1;transform:translate(9px,-15px)"),
                                   (4, "opacity:0;transform:translate(-9px,-23px)")], 4, i * .74, "ease-in-out")
                self.over.append(at(point, g('<circle r="13" fill="url(#warm)"/><circle r="2.4" fill="#fff7a0"/>', blink)))
        self.bridge()
        for i in range(8):
            x = 2.2 + i * .48
            self.ground.append(top(x, 7.63, x + .24, 7.95, 0, t["yellow"] if i % 2 else t["dark"]))
        for x, y in [(-6.8, 3.6), (-4.65, 5.45), (-2.95, 4.7), (3.5, -3.9), (-6.2, -3.15), (7.4, 3.32), (6.68, 6.8)]:
            for dx, dy, h, col in [(0, 0, .24, "lamp"), (.21, .04, .16, "paper"), (-.05, .23, .13, "paper")]:
                self.ground.append(cbox(x + dx, y + dy, 0, .07, .07, h, t["leaf"]) + cbox(x + dx, y + dy, h, .13, .13, .1, t[col]))
        self.line()
        self.desk(-1.2, -.75)
        self.rocket(6.6, -1.6)
        self.smithy(4.38, 6.45)
        lights = {}
        for k in range(4):
            self.rack(-2.9 + k * 1.05, -4.7, k, lights)
        self.put((-2.9, -3.7, 0, 1.15, -3.7, 2.3), "".join(g("".join(dots), st) for st, dots in lights.items()))
        self.sleeper(-7.4, -.6)
        self.stroll(-4.2, -1.6, 3.75)
        for x, y, s, kind in ((-7.3, -3.6, 1.15, "pine"), (-5.7, -4.3, .95, "round"), (-8.2, -2.4, .9, "pine"), (-4.3, -4.2, .8, "pine"),
                              (2.3, -4.2, 1.05, "pine"), (4.4, -4, .85, "round"), (5.7, -4.2, 1.1, "pine"), (4.6, -2.6, .7, "pine"),
                              (-7.6, 3.88, .85, "pine"), (-3.6, 5.2, .95, "round"), (6.49, 7.52, .45, "round"), (6.7, 4.5, .95, "pine"),
                              (-2.62, 4.55, .7, "pine")):
            self.tree(x, y, s, kind)

    def bridge(self):
        t = self.t
        self.ground.append(top(-1, 1.5, 2, 2.5, 0, t["steel"]))
        self.ground.append(facey(-1, 2, 2.5, -.86, 0, t["dark"]))
        for i in range(6):
            x = -1 + i * .5
            a, b = (-.08, -.75) if i % 2 == 0 else (-.75, -.08)
            self.ground.append(poly([iso(x, 2.5, a), iso(x + .5, 2.5, b), iso(x + .5, 2.5, b - .12), iso(x, 2.5, a - .12)], t["yellow"]))
        for x in (-1.18, 2.18):
            for y in (1.4, 2.64):
                self.ground.append(cbox(x, y, 0, .18, .18, .56, t["dark"]) + cbox(x, y, .56, .18, .18, .16, t["lamp"]))

    def line(self):
        t, w = self.t, .48
        inbox, coder, main = (-8.5, -6.5), (-3.6, -1.4), (7.3, 8.85)
        y0, y1 = MAIN - .85, MAIN + .85
        self.belt(JOIN - w, BACK - w, REVIEW + w, BACK + w, -1, 0)
        self.belt(JOIN - w, BACK + w, JOIN + w, MAIN - w, 0, 1)
        self.belt(inbox[1], MAIN - w, coder[0], MAIN + w, 1, 0)
        self.belt(coder[1], MAIN - w, main[0], MAIN + w, 1, 0)

        # The block in slot s steps into main-belt cell x at beat x + s.
        cells = lambda a, b: [(x, MAIN) for x in range(a, b + 1)]
        back = [(x, BACK) for x in range(REVIEW, JOIN - 1, -1)] + [(JOIN, y) for y in range(BACK + 1, MAIN + 1)]
        rejected = range(0, self.cycle, REVIEW_INTERVAL)
        good = [s for s in range(self.cycle) if s not in rejected]
        # Reserve a gap in the issue feed exactly when each returned box turns onto the main belt.
        gaps, returns = [], {}
        for slot in rejected:
            forge = slot == 0
            departure = REVIEW + slot + (FORGE_RETURN if forge else DIRECT_RETURN)
            gaps.append((departure + len(back) - 2 - JOIN) % self.cycle)
            symbol = "fixed" if forge else "sent"
            returns.setdefault(symbol, []).append(departure)
        for symbol, slots in returns.items():
            self.ride(symbol, back, -1, slots)
            self.ride(symbol, cells(JOIN, -2), len(back) - 2, slots, hi=(coder[0], 99))
        gaps.sort()
        assert len(set(gaps)) == len(gaps) and set(gaps).issubset(good)
        self.ride("issue", cells(-7, -2), -7, [s for s in range(self.cycle) if s not in gaps], lo=(inbox[1], -99), hi=(coder[0], 99),
                  clip=self.mouth(x=inbox[1], mid=MAIN))
        c = self.mouth(x=coder[1], mid=MAIN)
        self.ride("pr", cells(-2, REVIEW), -2, rejected, hide=.55, lo=(coder[1], -99), clip=c)
        self.ride("pr", cells(-2, STAMP), -2, [s for s in good if s not in gaps], hide=HIT, lo=(coder[1], -99), clip=c)
        self.ride("fixed", cells(-2, REVIEW), -2, gaps, hide=PEEL, lo=(coder[1], -99), clip=c)
        self.ride("pr", cells(REVIEW - 1, STAMP), REVIEW - 1, gaps, show=PEEL, hide=HIT)
        self.ride("merged", cells(STAMP - 1, 8), STAMP - 1, good, show=HIT, hi=(main[0], 99))
        self.stamp(STAMP, MAIN, t["merged"])
        self.reviewer(gaps)

        x = sum(inbox) / 2
        self.shed(inbox[0], y0, inbox[1], y1, 1.75, t["issue"], MAIN, roof=t["open"],
                  extra=on_side(x, y1, .98, f'<circle r="21" fill="{t["open"]}"/>' + icon("issue", t["ink"], 27)))
        x = sum(coder) / 2
        typing = self.anim([(0, "opacity:1"), (.5, "opacity:0"), (1, "opacity:1")], 1, 0, "steps(1)")
        self.shed(coder[0], y0, coder[1], y1, 1.9, t["yellow"], MAIN,
                  extra=facey(x - .8, x + .8, y1, .62, 1.55, t["screen"]) + on_side(x, y1, 1.085, icon("code", t["led"], 30, 2))
                  + facey(x + .55, x + .63, y1, .85, 1.3, t["led"], f'style="{typing}"')
                  + cbox(x - .5, MAIN - .3, 1.9, .42, .42, .7, t["steel"]) + cbox(x - .5, MAIN - .3, 2.6, .54, .54, .12, t["dark"])
                  + self.puff(x - .5, MAIN - .3, 2.8, 8, 4, 4, 54, 20))
        x = sum(main) / 2
        self.shed(main[0], y0, main[1], y1, 1.7, t["issue"], MAIN, roof=t["merged"],
                  extra=on_side(x, y1, .93, f'<text text-anchor="middle" y="7" font-size="22" font-weight="700" fill="{t["merged"]}" '
                                f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">main</text>'))

    def watch_launch(self, work, watching, turn, resume):
        show = lambda *spans: self.anim(window(spans, LAUNCH_PERIOD), LAUNCH_PERIOD)
        look = self.anim([(0, tr((0, 0))), (turn - .12, tr((0, 0))), (turn, tr((1, 1))),
                          (turn + .16, tr((3, -1))), (resume - .15, tr((3, -4))),
                          (resume + .12, tr((0, 0))), (LAUNCH_PERIOD, tr((0, 0)))], LAUNCH_PERIOD, 0, "ease-in-out")
        return g(work, show((0, turn), (resume, LAUNCH_PERIOD))) + g(watching, show((turn, resume))), look

    def reviewer(self, returns):
        """Each rejected PR goes to the back station, where the belt or drone takes it."""
        t, x, y, far, n = self.t, REVIEW, .85, -1.05, REVIEW_INTERVAL
        loop = lambda fr: self.anim(fr, n, REVIEW)
        seen = lambda *spans: loop(window(spans, n))
        edge = .2
        spot = lambda yy, z: tr(iso(0, yy - y, z))
        # He leaves the box over its back edge, so the walk is split there: on the box, then behind it.
        walk = loop([(0, spot(y, STEP)), (.88, f"{spot(y, STEP)};{EASE}"), (1.04, spot(edge, STEP)), (1.13, spot(edge - .1, 0)),
                     (1.45, spot(far, 0)), (1.74, spot(far, 0)), (2, spot(edge - .1, 0)), (2.09, spot(edge, STEP)),
                     (2.26, spot(y, STEP)), (n, spot(y, STEP))])
        self.shadow(x - .45, y - .4, x + .45, y + .45)
        self.put((x - .47, y - .4, 0, x + .47, y + .45, STEP), cbox(x, y + .025, 0, .94, .85, STEP, t["wood"]))
        scan = [(0, "transform:none")]
        glance = [(0, "transform:none")]
        for slot in returns:
            scan.extend([(slot + .3, "transform:none"), (slot + .44, tr((-1, 1))),
                         (slot + .78, tr((-1.5, -2))), (slot + .96, tr((-1.5, -2))), (slot + 1.2, "transform:none")])
            glance.extend([(slot + .54, "transform:none"), (slot + .75, tr((-3, 2))),
                           (slot + .96, tr((-3, 2))), (slot + 1.2, "transform:none")])
        blink = self.anim([(0, "opacity:1"), (4.6, "opacity:1"), (4.62, "opacity:0"), (4.75, "opacity:0"),
                           (4.77, "opacity:1"), (7, "opacity:1")], 7)
        eyes = g(g(f'<path d="M-8-3v7M8-3v7" stroke="{t["led"]}" stroke-width="4"/>', blink),
                 self.anim(scan, self.cycle, REVIEW))
        rims = ('<g fill="#304662" stroke="#101627" stroke-width="2.8" stroke-linejoin="round">'
                '<rect x="-15" y="-7" width="13" height="14" rx="3"/><rect x="2" y="-7" width="13" height="14" rx="3"/>'
                '<path d="M-2-2h4M15-4l17-17"/><path d="M-17-7h5M12-7h5"/></g>'
                '<path d="M-13-4h3M4-4h3" stroke="#fff" stroke-width="1.5"/>')
        front = on_side(x, y + .28, .96, rims + eyes)
        a, b = iso(x + .33, y, .96)
        profile = f'<g transform="matrix(-.85 .425 0 1 {f(a)} {f(b)})">{rims}{at((-1, -2), eyes)}</g>'
        front, turn = self.watch_launch(front, profile, 7.02, 7.94)
        front = g(front, seen((0, .94), (1.75, n)))
        hold = 1.13
        arms = ""
        for dx in (-.28, .28):
            grip = [(beat, iso(x + dx, y + offset, height + Z)) for beat, offset, height in
                    ((.65, MAIN - y, 0), (.76, 1.72 - y, 1.5 - STEP), (.88, 0, hold),
                     (1.45, 0, hold), (1.6, BACK - far, hold), (1.76, BACK - far, 0))]
            arms += stick(t, iso(x + dx, y, .5), grip, loop) + g(mitten(t), loop([(beat, tr(pos)) for beat, pos in grip]))
        arms = g(arms, seen((.65, 1.76)))
        pause = loop([(0, "transform:none"), (.18, "transform:translate(-4px,3px)"), (.37, "transform:translate(3px,1px)"),
                      (.54, "transform:none"), (n, "transform:none")])
        body = self.robot(x, y, walk=True, face=front, col=t["blue"], arms=arms,
                          glance=self.anim(glance, self.cycle, REVIEW, "ease-in-out"), turn=turn)
        body = g(body, pause)
        board = cbox(x - .1, y + .5, .6, .8, .66, .05, t["yellow"]) + top(x - .44, y + .23, x + .24, y + .78, .65, t["paper"])
        for i in range(4):
            yy = y + .705 - i * .125
            a, b = iso(x + .18, yy, .65), iso(x + .18 - (.54, .36, .48, .28)[i], yy, .65)
            st = loop([(0, "stroke-dashoffset:0"), (.7, "stroke-dashoffset:0"), (1, "stroke-dashoffset:28"), (4.34 + i * .4, "stroke-dashoffset:28"),
                       (4.67 + i * .4, "stroke-dashoffset:0"), (n, "stroke-dashoffset:0")])
            board += (f'<path d="M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}" stroke="{t["closed"] if i == 3 else t["dark"]}" '
                      f'stroke-width="2" stroke-dasharray="28" style="{st}"/>')
        rest = iso(.14, .67, .67)
        strokes = [(0, rest), (4.3, rest)]
        for i, length in enumerate((.54, .36, .48, .28)):
            for j in range(7):
                strokes.append((4.34 + i * .4 + j * .055, iso(.18 - length * j / 6, .705 - i * .125 + .035 * (j % 2), .67)))
        strokes.append((n, rest))
        pencil = f'<path d="M0 0l9-17" stroke="{t["yellow"]}" stroke-width="5"/><path d="M0 0l2-4" stroke="{t["dark"]}" stroke-width="4"/>'
        board += at(iso(x, y), g(g(pencil, "transform:rotate(30deg)"), loop([(beat, tr(pos)) for beat, pos in strokes])))
        grip = [(beat, (px + 12, py - 7)) for beat, (px, py) in strokes]
        writing = stick(t, iso(.28, 0, .45), grip, loop) + g(mitten(t), loop([(beat, tr(pos)) for beat, pos in grip]))
        spans = zip([0] + [s + 1.3 for s in returns], [s + .3 for s in returns] + [self.cycle])
        board += at(iso(x, y), g(writing, self.anim(window([(a, b) for a, b in spans if a < b], self.cycle), self.cycle, REVIEW)))
        self.file_notes(returns, x, y)
        self.put((x - .47, y - .4, STEP, x + .47, y + .45, STEP + 1.3), g(g(body + g(board, seen((0, .65), (2.26, n))), walk), seen((0, 1.04), (2.09, n))))
        self.put((x - .47, far - .28, 0, x + .47, y - .4, 1.3), g(g(body, walk), seen((1.04, 2.09))))

        # The block he carries: up off the belt, over his head, then down behind him.
        spot = lambda yy, z: tr(iso(x, yy, z))
        path = loop([(0, spot(MAIN, 0)), (.62, f"{spot(MAIN, 0)};{EASE}"), (.76, spot(1.72, 1.5)), (.88, f"{spot(y, hold + STEP)};{EASE}"),
                     (1.04, spot(edge, hold + STEP)), (1.13, spot(edge - .1, hold)), (1.45, spot(far, hold)),
                     (1.6, spot(BACK, hold)), (1.76, spot(BACK, 0)), (n, spot(BACK, 0))])
        block = g(self.use("sent"), path)
        self.put((x - .38, MAIN - .38, Z, x + .38, MAIN + .38, Z + .72), g(block, seen((.55, .74))), True)
        self.put((x - .38, BACK - .38, STEP + 1.31, x + .38, MAIN + .38, 2.9), g(block, seen((.74, 1.6))), True)
        self.put((x - .38, BACK - .38, Z, x + .38, BACK + .38, Z + 1.8), g(block, seen((1.6, DIRECT_RETURN))), True)
        for ic, col, beat in (("x", t["closed"], .22), ("check", t["open"], 5.4)):
            pop = loop([(0, "transform:scale(0)"), (beat, "transform:scale(0);animation-timing-function:cubic-bezier(.3,1.7,.6,1)"),
                        (beat + .2, "transform:none"), (beat + .5, "transform:none"), (beat + .58, "transform:scale(0)"), (n, "transform:scale(0)")])
            self.over.append(at(iso(x, y, 1.75 + STEP), f'<g style="{pop}"><path d="M-6-9L0 0 6-9z" fill="{col}"/><rect x="-19" y="-42" width="38" '
                                f'height="34" rx="9" fill="{col}"/>{at((0, -25), icon(ic, t["ink"], 20, 2.8))}</g>'))

    def file_notes(self, returns, x, y):
        t, n = self.t, self.cycle
        lid = iso(x, MAIN, Z + .72)
        shoulder = iso(x + .28, y, STEP + .45)
        # The clip follows the diagonal edge of the paper on the clipboard.
        pocket = self.clip([(-60, -80), (80, -80), (80, -23), (-60, 47)])
        for slot in returns:
            loop = lambda frames: self.anim(frames, n, REVIEW + slot, "ease-in-out")
            seen = lambda start, end: loop(window([(start, end)], n))
            lift = loop([(0, tr(lid)), (PEEL, tr(lid)), (.56, "transform:translate(-3px,27px) rotate(-12deg)"),
                         (.75, "transform:translate(-6px,-5px) rotate(-23deg) scale(.9,1.4)"),
                         (.96, "transform:translate(-4px,-3px) rotate(-23deg) scale(.9,1.4)"),
                         (1.05, tr((5, 4))), (1.27, tr((25, 21))), (n, tr((25, 21)))])
            note = g(self.use("note"), lift)
            reach = [(.3, (37, 17)), (.375, (28, 27)), (PEEL, (13, 39)), (.56, (10, 29)), (.75, (1, 2)),
                     (.96, (3, 4)), (1.05, (16, 8)), (1.24, (35, 19)), (1.3, (37, 17))]
            hand = loop([(beat, tr(pos)) for beat, pos in reach])
            active = seen(.3, 1.3)
            self.over.append(g(stick(t, shoulder, reach, loop), active))
            self.over.append(g(note, seen(PEEL, 1.02)) + g(note, seen(1.02, 1.28), pocket))
            self.over.append(g(g(mitten(t), hand), active))
            approve = loop([(0, "transform:scale(0)"), (1.28, "transform:scale(0)"), (1.4, "transform:scale(1)"),
                            (1.72, "transform:scale(1)"), (1.84, "transform:scale(0)"), (n, "transform:scale(0)")])
            self.over.append(at(iso(x, y, 1.75 + STEP), g(f'<path d="M-6-9L0 0 6-9z" fill="{t["open"]}"/>'
                                f'<rect x="-19" y="-42" width="38" height="34" rx="9" fill="{t["open"]}"/>'
                                + at((0, -25), icon("check", t["ink"], 20, 2.8)), approve)))

    def smithy(self, x, y):
        """A robot blacksmith beating a broken PR back into shape."""
        t, n = self.t, self.cycle
        fx, stone = x - 1.61, "#bb4930"
        flick = self.anim([(0, "opacity:.75"), (.2, "opacity:1"), (.45, "opacity:.6"), (.7, "opacity:1"), (1, "opacity:.75")], 1)
        self.shadow(fx - .55, y - .5, fx + .55, y + .5, 1.9)
        self.ground.append(at(iso(fx, y + .55), '<ellipse rx="56" ry="26" fill="url(#warm)" opacity=".65"/>'))
        self.put((fx - .55, y - .5, 0, fx + .55, y + .5, 1.9),
                 cbox(fx, y, 0, 1.1, 1, 1, stone) + cbox(fx, y, 1, 1.18, 1.08, .14, t["dark"])
                 + cbox(fx, y - .1, 1.14, .6, .6, .39, stone) + cbox(fx, y - .1, 1.53, .63, .63, .12, t["yellow"])
                 + cbox(fx, y - .1, 1.65, .6, .6, .15, stone) + cbox(fx, y - .1, 1.8, .7, .7, .1, t["dark"])
                 + facey(fx - .34, fx + .34, y + .5, .18, .8, t["dark"]) + facey(fx - .27, fx + .27, y + .5, .18, .7, "#ff7a2f", f'style="{flick}"')
                 + facey(fx - .15, fx + .15, y + .5, .18, .48, "#ffd35a", f'style="{flick}"') + self.puff(fx, y - .1, 1.95, 6, 3, 4, 40, 12))
        self.shadow(x - .28, y - .2, x + .28, y + .2)
        for i in range(2):
            self.crate(2.56 + i * .89, 4.23, s=.69)
        loop = lambda fr: self.anim(fr, n, REVIEW, "ease-in-out")
        wipe = loop([(0, "transform:rotate(102deg)"), (8, "transform:rotate(102deg)"),
                     (8.3, "transform:rotate(-50deg)"), (8.6, "transform:rotate(-82deg)"),
                     (8.88, "transform:rotate(-49deg)"), (9.2, "transform:rotate(102deg)"), (n, "transform:rotate(102deg)")])
        free_arm = sleeve(t, '<path d="M0 0H16" stroke-width="6"/>')
        free_arm += at((16, 0), mitten(t))
        ax, ay = x + 1.91, y - .5
        boots = (cbox(x + .1, y - .15, 0, .32, .2, .2, t["dark"])
                 + cbox(x - .08, y + .15, 0, .32, .2, .2, t["dark"]))
        torso = cbox(x, y, .18, .42, .56, .5, t["wood"])
        blink = self.anim([(0, "opacity:1"), (4.6, "opacity:1"), (4.62, "opacity:0"), (4.75, "opacity:0"), (4.77, "opacity:1"), (7, "opacity:1")], 7, .51)
        brace = self.anim(window([(i + .32, i + .66) for i in (5, 6, 7)], n), n, REVIEW)
        visor = facex(x + .28, y - .27, y + .27, .8, 1.12, t["eye"])
        for dy in (-.13, .13):
            visor += g(facex(x + .28, y + dy - .06, y + dy + .06, .86, 1.04, t["led"]), blink)
        visor += g(facex(x + .28, y - .27, y + .27, .8, 1.12, t["eye"])
                   + at(iso(x + .28, y, .96), f'<path d="M-8 1l5 1-5 5M8-7l-5 5 5 1" fill="none" stroke="{t["led"]}" stroke-width="2"/>'), brace)
        head = (cbox(x, y, .72, .56, .66, .46, t["bot"]) + visor
                + at(iso(x, y, 1.18), f'<path d="M0 0v-9" stroke="{t["dark"]}" stroke-width="2.5"/>'
                     f'<circle cy="-11" r="3.5" fill="{t["yellow"]}"/>'))
        smith = boots + torso + head + at(iso(x, y + .28, .46), g(free_arm, wipe))
        self.shadow(ax - .4, ay - .35, ax + .4, ay + .35, .46)
        anvil = (cbox(ax, ay, 0, .56, .5, .16, t["dark"]) + cbox(ax, ay, .16, .34, .32, .14, t["dark"])
                 + cbox(ax, ay, .3, .88, .56, .16, t["steel"]))
        hit, press, compression = .5, .54, .86
        pivot = iso(x + .115, y - .28, .46)
        reach = 25

        def contact(scale):
            # The center of the striking face is (24.5, -57) relative to the grip.
            tx, ty = iso(ax, ay, .46 + .72 * scale)
            dx, dy = tx - pivot[0], ty - pivot[1]
            distance = math.hypot(dx, dy)
            radius = math.hypot(24.5, 57)
            angle = math.atan2(dy, dx) + math.acos((distance**2 + reach**2 - radius**2) / (2 * distance * reach))
            head = math.atan2(dy - reach * math.sin(angle), dx - reach * math.cos(angle)) + math.atan2(57, 24.5)
            return math.degrees(angle), math.degrees(head)

        strike, pressed = contact(1), contact(compression)
        squash = self.anim([(0, "transform:none"), (hit, f"transform:none;{EASE}"), (press, f"transform:scale(1.06,{compression})"),
                            (hit + .2, "transform:none"), (1, "transform:none")], 1)
        looks = "".join(g(self.use(sym), self.anim(window([span], n), n, REVIEW))
                        for sym, span in (("sent", (4.95, 5.5)), ("hot", (5.5, 7.5)), ("fixed", (7.5, 8.1))))
        blocks = at(iso(ax, ay, .46), g(at((0, Z * C), looks), squash))
        self.repair_flight(ax, ay)
        # Beat, body tilt about the back foot, upper arm angle, absolute hammer angle.
        rest = (0, 55, -4)
        poses = [(0, *rest), (4.78, *rest)]
        for i in (5, 6, 7):
            poses += [(i + .16, -8, 10, -7), (i + .28, -10, -4, -11),
                      (i + .36, -6, 2, 1), (i + hit, 0, *strike),
                      (i + press, 0, *pressed), (i + .65, -2, 17, 35), (i + .77, 0, 25, 41)]
        poses += [(8.06, *rest), (n, *rest)]
        lean = loop([(beat, f"transform:rotate({tilt}deg)") for beat, tilt, _, _ in poses])
        swing = loop([(beat, f"transform:rotate({angle}deg)") for beat, _, angle, _ in poses])
        wrist = loop([(beat, f"transform:rotate({head - tilt - angle}deg)") for beat, tilt, angle, head in poses])
        hammer = (f'<path d="M0 10V-49" stroke="{tone(t["wood"], -.3)}" stroke-width="8" stroke-linecap="round"/>'
                  f'<path d="M-1-8V-43" stroke="{t["wood"]}" stroke-width="4"/>'
                  '<g transform="translate(0 -5)">'
                  f'<path d="M-23-62l7-6h44l-7 6z" fill="{tone(t["steel"], .45)}"/>'
                  f'<path d="M21-62l7-6v26l-7 6z" fill="{t["dark"]}"/>'
                  f'<rect x="-23" y="-62" width="44" height="26" rx="2" fill="{t["steel"]}"/>'
                  f'<path d="M-23-42h44v6h-44z" fill="{tone(t["steel"], -.22)}"/>'
                  f'<path d="M-17-62v26M15-62v26" stroke="{t["dark"]}" stroke-width="4"/>'
                  f'<path d="M-22-61h42" stroke="{tone(t["steel"], .65)}" stroke-width="2"/>'
                  f'<rect x="-12" y="-60" width="22" height="21" rx="4" fill="{t["eye"]}"/>'
                  f'<path d="M-8-55l5 5-5 5M-1-45h6" fill="none" stroke="{t["yellow"]}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></g>')
        grip = [(0, (reach, 0))]
        for i in (5, 6, 7):
            grip.extend([(i, (reach, 0)), (i + .28, (21, 0)), (i + hit, (reach, 0)),
                         (i + press, (reach, 0)), (i + .7, (27, 0))])
        grip.extend([(8, (reach, 0)), (n, (reach, 0))])
        arm = stick(t, (0, 0), grip, loop, shaded=True) + g(g(hammer + mitten(t, shaded=True), wrist), loop([(beat, tr(pos)) for beat, pos in grip]))
        smith = at(pivot, g(arm, swing)) + smith
        foot = iso(x - .24, y + .25)
        rocking = at(foot, g(at((-foot[0], -foot[1]), smith), lean))
        self.put((x - .33, ay - .38, 0, ax + .45, y + .46, 1.3), anvil + blocks + rocking)
        sx, sy = iso(ax, ay, .46 + .72)
        for dx, dy in ((-24, -16), (-12, -28), (6, -30), (22, -20), (28, -4), (-26, 2)):
            st = self.anim([(0, "opacity:0"), (hit - .01, "opacity:0;transform:none"), (hit, "opacity:1;transform:none;animation-timing-function:ease-out"),
                            (hit + .32, f"opacity:0;transform:translate({dx}px,{dy}px)"), (1, "opacity:0")], 1)
            quiet = self.anim(window([(5, 8)], n), n, REVIEW)
            self.over.append(at((sx, sy), g(f'<circle r="2.8" fill="{t["yellow"]}" style="{st}"/>', quiet)))

    def repair_flight(self, ax, y):
        n = self.cycle
        pick, drop = iso(REVIEW, BACK), iso(ax, y, .46 - Z)
        hover = (drop[0] + 75, drop[1] + 33)
        parked = (pick[0] + 54, pick[1] - 88)
        # Coordinates track the parcel base, including the unloaded legs.
        route = [(0, parked), (2.6, parked), (DIRECT_RETURN, pick), (3.52, (pick[0], -98)),
                 (4.14, (165, 135)), (4.63, (drop[0], drop[1] - 66)), (4.95, drop), (5.36, hover), (7.73, hover),
                 (8.1, drop), (8.42, (103, drop[1] - 58)), (8.86, (165, 135)), (9.29, (pick[0], -96)),
                 (9.65, pick), (FORGE_RETURN, parked), (n, parked)]
        flight = self.anim([(beat, tr(pos)) for beat, pos in route], n, REVIEW, "ease-in-out")
        cargo = "".join(g(self.use(sym), self.anim(window([span], n), n, REVIEW))
                        for sym, span in (("sent", (DIRECT_RETURN, 4.95)), ("fixed", (8.1, 9.65))))
        # Pay out the winch at the forge to keep the rotors above the mallet.
        winch = [(0, 16), (4.18, 16), (4.76, 87), (5.04, 87), (5.43, 16),
                 (7.72, 16), (8.02, 87), (8.35, 87), (8.82, 16), (n, 16)]
        spool = self.anim([(beat, f"transform:scaleY({length})") for beat, length in winch], n, REVIEW, "ease-in-out")
        altitude = self.anim([(beat, f"transform:translateY({-length}px)") for beat, length in winch], n, REVIEW, "ease-in-out")
        cable = "".join(f'<rect x="{dx}" y="-1" width="2.5" height="1" fill="{self.t["dark"]}"/>' for dx in (-12, 10))
        rig = g(cable, spool) + g(at((0, 0), drone(self.s, self.t), .76), altitude)
        self.over.append(g(cargo + at((0, -40), rig), flight))
        self.put((REVIEW - .38, BACK - .38, Z, REVIEW + .38, BACK + .38, Z + .72),
                 at(pick, g(self.use("fixed"), self.anim(window([(9.65, FORGE_RETURN)], n), n, REVIEW))), True)

    def pond(self):
        t, x0, x1, lip = self.t, -6.3, -4.8, 6
        self.ground += [top(x0 - .5, 4, x1 + .3, 5.4, 0, tone(t["dirt"], .2)), top(x0 - .4, 4.1, x1 + .2, 5.3, 0, t["water"]),
                        top(x0, 5.2, x1, lip, 0, t["water"]), facey(x0, x1, lip, -3.5, 0, t["water"])]
        for i in range(5):
            a, b = iso(x0 + .12 + i * .29, lip)
            st = self.anim([(0, "stroke-dashoffset:44"), (1.2, "stroke-dashoffset:0")], 1.2, i * .37)
            self.ground.append(f'<path d="M{f(a)} {f(b)}v{f(3.5 * C)}" stroke="{t["foam"]}" stroke-width="3" opacity=".75" '
                               f'stroke-dasharray="{14 + i * 3} {30 - i * 3}" style="{st}"/>')
        self.ground += [self.puff(x0 + .2 + i * .38, lip, -3.55, 8, 2, 3, 12, 5 - i * 3) for i in range(4)]
        x, y = -5.7, 4.65   # rubber duck
        duck = (cbox(x, y, 0, .5, .36, .24, t["yellow"]) + cbox(x + .1, y, .24, .28, .28, .26, t["yellow"])
                + cbox(x + .3, y, .3, .14, .16, .08, "#ff8a3c") + facey(x + .12, x + .18, y + .14, .37, .43, t["eye"]))
        st = self.anim([(0, "transform:none"), (2, "transform:translate(7px,5px)"), (4, "transform:none")], 4, 0, "ease-in-out")
        self.put((x - .34, y - .25, 0, x + .6, y + .35, .5), g(top(x - .34, y - .22, x + .36, y + .3, 0, t["foam"], 'opacity=".6"') + duck, st))

    def desk(self, x, y):
        t = self.t
        a0, a1, yy = x - .51, x + .51, y - .23
        body = (cbox(x - .85, y, 0, .12, .8, .56, t["dark"]) + cbox(x + .85, y, 0, .12, .8, .56, t["dark"])
                + cbox(x, y, .56, 1.95, 1, .1, t["wood"]) + cbox(x, y - .28, .66, .3, .2, .14, t["dark"])
                + cbox(x, y - .28, .8, 1.15, .1, .74, t["dark"]) + facey(a0, a1, yy, .87, 1.47, t["screen"]))
        rows = ""
        for i in range(12):
            ln, ind = (.55, .3, .7, .42)[i % 4], (0, .12, .12, .24)[i % 4]
            zz = 1.37 - i * .13
            rows += facey(a0 + .07 + ind, min(a0 + .07 + ind + ln, a1 - .06), yy, zz, zz + .055, (t["led"], t["lamp"], t["closed"], t["bot"])[i % 4])
        c = self.clip([iso(a0, yy, .87), iso(a1, yy, .87), iso(a1, yy, 1.47), iso(a0, yy, 1.47)])
        st = self.anim([(0, "transform:none"), (1, f"transform:translateY({f(-.52 * C)}px)")], 1, 0, "steps(8)")
        period, start, restored = 20 / BEAT, 32, 2.35
        during = lambda a, b: self.anim(window([(a, b)], period), period, start)
        # GitHub's Primer Octicons mark-github-16.
        mark = ('M6.766 11.328c-2.063-.25-3.516-1.734-3.516-3.656 0-.781.281-1.625.75-2.188-.203-.515-.172-1.609.063-2.062.625'
                '-.078 1.468.25 1.968.703.594-.187 1.219-.281 1.985-.281.765 0 1.39.094 1.953.265.484-.437 1.344-.765 1.969'
                '-.687.218.422.25 1.515.046 2.047.5.593.766 1.39.766 2.203 0 1.922-1.453 3.375-3.547 3.64.531.344.89 1.094.89'
                ' 1.954v1.625c0 .468.391.734.86.547C13.781 14.359 16 11.53 16 8.03 16 3.61 12.406 0 7.984 0 3.563 0 0 3.61 0'
                ' 8.031a7.88 7.88 0 0 0 5.172 7.422c.422.156.828-.125.828-.547v-1.25c-.219.094-.5.156-.75.156-1.031 0-1.64-.562'
                '-2.078-1.609-.172-.422-.36-.672-.719-.719-.187-.015-.25-.093-.25-.187 0-.188.313-.328.625-.328.453 0 .844.281'
                ' 1.25.86.313.452.64.655 1.031.655s.641-.14 1-.5c.266-.265.47-.5.657-.656')
        warning = ('<rect x="-20.4" y="-12" width="40.8" height="24" fill="#bd263b"/>'
                   f'<path transform="translate(-19 -9.5) scale(1.18)" fill="white" d="{mark}"/>'
                   '<path d="M10-8l8 15H2z" fill="#fff1b2" stroke="#fff1b2" stroke-linejoin="round"/>'
                   '<path d="M10-3v5m0 1.5v2" stroke="#8d192d" stroke-width="2"/>')
        body += g(g(rows, st), extra=c) + g(on_side(x, yy, 1.17, warning), during(0, restored))
        body += cbox(x + .7, y + .15, .66, .18, .18, .22, t["merged"]) + self.puff(x + .7, y + .15, .96, 3.5, 3, 3, 22, 4)
        self.shadow(x - 1, y - .5, x + 1, y + .5)
        self.put((x - 1, y - .5, 0, x + 1, y + .5, 1.6), body)
        self.shadow(x - .25, y + .7, x + .25, y + 1.2)
        chair = cbox(x, y + .95, 0, .12, .12, .34, t["dark"]) + cbox(x, y + .95, .34, .6, .56, .1, t["blue"])
        keys = cbox(x, y + .28, .66, .92, .34, .05, t["dark"])
        for i in range(6):
            keys += top(x - .39 + i * .14, y + .19, x - .31 + i * .14, y + .36, .71, t["steel"])
        typing, panic = [], []
        for side in (-1, 1):
            tap = lambda frames: self.anim(frames, .16, .04 * side)
            key = iso(x + side * .35, y + .36, .775)
            shoulder = iso(x + side * .275, y + .8, .8)
            targets = [(0, key), (.08, (key[0], key[1] - 5)), (.16, key)]
            typing.append(stick(t, shoulder, targets, tap, side < 0)
                          + g(mitten(t, side < 0), tap([(beat, tr(pos)) for beat, pos in targets])))
            fist = (key[0] - 5, key[1] - 9)
            bar = f'<path d="M{pts([shoulder, fist])}" stroke-width="6"/>'
            panic.append(sleeve(t, bar, side < 0) + at(fist, mitten(t, side < 0)))
        torso = cbox(x, y + .9, .44, .55, .44, .49, t["bot"])
        shell = (cbox(x, y + .86, .95, .66, .56, .46, t["bot"])
                + at(iso(x, y + .86, 1.41), f'<path d="M0 0v-9" stroke="{t["dark"]}" stroke-width="2.5"/><circle cy="-11" r="3.5" fill="{t["yellow"]}"/>'))
        head = shell + facey(x - .22, x + .22, y + 1.14, 1.09, 1.16, t["steel"])
        # Headphones straddle the antenna and wrap down both sides.
        head += at(iso(x, y + .86, 1.41), f'<path d="M-15-7L14 6V23" fill="none" stroke="{t["dark"]}" stroke-width="5"/>'
                   f'<path d="M-15-9L14 5" stroke="{t["merged"]}" stroke-width="3"/>')
        for side in (-1, 1):
            cup = cbox(x + side * .36, y + .89, 1.01, .13, .29, .31, t["dark"])
            cup += cbox(x + side * .43, y + .89, 1.06, .05, .2, .21, t["merged"])
            head = cup + head if side < 0 else head + cup
        nod = self.anim([(0, tr((-2, 0))), (.18, tr((0, 3))), (.4, tr((2, 0))),
                         (.58, tr((0, 3))), (.8, tr((-2, 0)))], .8, 0, "ease-in-out")
        back = cbox(x, y + 1.2, .44, .56, .12, .42, t["blue"])
        normal = self.anim(window([(0, .12), (restored + .12, period)], period), period, start)
        startled = during(.12, restored + .12)
        # Hold each offset for a frame. Only the seated bot moves.
        offsets = [(-2, 1), (1, -2), (2, 1), (-1, 0), (2, -1), (-2, -2), (0, 1), (1, -1),
                   (-2, 0), (2, 0), (0, -2), (-1, 1), (1, 0)]
        shake = [(.12, tr((0, -2))), (.22, tr((0, 0)))]
        for onset, count in ((.32, 29), (1.42, 26)):
            shake.extend((onset + i / (30 * BEAT), tr(offsets[i % len(offsets)])) for i in range(count))
            shake.append((onset + count / (30 * BEAT), tr((0, 0))))
        jitter = self.anim(shake, period, start, "steps(1, end)")
        alarm = at(iso(x, y + .86, 1.41), f'<path d="M-12-12l-5-8M-4-17l-1-10M5-15l5-8" stroke="{t["closed"]}" stroke-width="3" stroke-linecap="round"/>')
        turned = (shell + self.face(x, y + .86, .21, "x", gaze=tr((1, -1)))
                  + at(iso(x, y + .86, 1.41), f'<path d="M14-7L-14 6V23" fill="none" stroke="{t["dark"]}" stroke-width="5"/>'
                       f'<path d="M14-8L-14 5" stroke="{t["merged"]}" stroke-width="3"/>')
                  + cbox(x, y + 1.19, 1.01, .29, .13, .31, t["dark"])
                  + cbox(x, y + 1.26, 1.06, .2, .05, .21, t["merged"]))
        working, turn = self.watch_launch(g(head, nod), turned, 7.26, 8.83)
        routine = typing[0] + torso + typing[1] + g(working, turn)
        reaction = panic[0] + torso + panic[1] + head + g(alarm, during(.25, restored))
        self.put((x - .45, y + .51, 0, x + .45, y + 1.26, 1.7),
                 keys + chair + g(routine, normal) + g(g(reaction, jitter), startled) + back)

    def rocket(self, x, y):
        t, n = self.t, LAUNCH_PERIOD
        self.shadow(x - .8, y - .8, x + .8, y + .8, .16)
        body = (cbox(x, y, 0, 1.6, 1.6, .16, t["steel"]) + top(x - .55, y - .55, x + .55, y + .55, .16, t["yellow"])
                + top(x - .42, y - .42, x + .42, y + .42, .16, t["dark"]))
        lift = "animation-timing-function:cubic-bezier(.6,0,.9,.5)"
        pulse = self.anim([(0, "transform:scaleY(.85)"), (.08, "transform:scaleY(1)"), (.16, "transform:scaleY(.85)")], .16)
        burn = self.anim([(0, "transform:scaleY(0)"), (7.2, f"transform:scaleY(0);{lift}"),
                          (8.05, "transform:scaleY(1)"), (9.4, "transform:scaleY(1)"), (9.5, "transform:scaleY(0)"), (n, "transform:scaleY(0)")], n)
        jet = ('<path d="M-10 0L-9 21 -5 38 0 60 5 38 9 21 10 0Z" fill="#f76b32"/>'
               '<path d="M-7 0L-6 19 0 43 6 19 7 0Z" fill="#ffbf39"/><path d="M-4 0L0 24 4 0Z" fill="#fff6bd"/>')
        exhaust = g(g(jet, pulse), burn)

        def booster(side):
            bx = side * .37
            return (cbox(bx, -bx, .03, .18, .18, .16, t["dark"])
                    + cbox(bx, -bx, .19, .24, .24, .49, t["merged"])
                    + cbox(bx, -bx, .68, .17, .17, .14, tone(t["merged"], .22)))

        ship = cbox(0, 0, 0, .36, .36, .21, t["dark"])
        ship += cbox(0, 0, .21, .53, .53, .14, t["bot"]) + cbox(0, 0, .35, .56, .56, .14, t["merged"])
        ship += cbox(0, 0, .49, .53, .53, 1.27, t["bot"])
        for k, width in enumerate((.53, .42, .31, .19, .09)):
            ship += cbox(0, 0, 1.76 + k * .16, width, width, .16, t["merged"])
        ship += on_side(0, .266, 1.25, f'<circle r="9" fill="{t["dark"]}"/><circle r="6.5" fill="{t["water"]}"/>'
                        '<path d="M-4-1l4-4" stroke="white" stroke-width="2.5"/>')
        ship += on_side(0, .266, .79, icon("merge", t["merged"], 15, 2.4))
        for i in range(3):
            ship += facex(.266, -.12, .12, .78 + .13 * i, .84 + .13 * i, t["steel"])
        ship += booster(-1) + booster(1)
        gone = "transform:translate(560px,-490px) rotate(56deg)"
        fly = self.anim([(0, "transform:none"), (6.6, "transform:none"), (6.75, "transform:translateX(-1.5px)"), (6.9, "transform:translateX(1.5px)"),
                         (7.05, "transform:translateX(-1.5px)"), (7.2, f"transform:none;{lift}"),
                         (8.05, "transform:translate(42px,-100px) rotate(32deg)"),
                         (8.63, "transform:translate(186px,-235px) rotate(51deg)"), (9.4, gone), (9.5, gone + " scale(0)"), (9.51, "transform:scale(0)"),
                         (10.4, "transform:scale(0);animation-timing-function:cubic-bezier(.3,1.6,.6,1)"), (11.1, "transform:none"), (n, "transform:none")], n)
        shade = self.anim([(0, "opacity:.24"), (7.2, "opacity:.24"), (8, "opacity:0"), (10.4, "opacity:0"), (11.1, "opacity:.24"), (n, "opacity:.24")], n)
        body += g(poly([iso(x, y - .4, .16), iso(x + .8, y - .15, .16), iso(x + .8, y + .54, .16),
                        iso(x, y + .37, .16)], "#12182e"), shade)
        self.ground.append(g(poly([iso(x + .8, y - .15), iso(x + 1.38, y), iso(x + 1.62, y + .4),
                                   iso(x + 1.12, y + .62), iso(x + .8, y + .54)], "#12182e"), shade))
        a, b = iso(x, y, .16)
        # Keep the pad plane fixed while the nozzle translates and tilts.
        sky = self.clip([(-120, -800), (720, -800), (720, 0), (-120, 0)])
        body += at((a, b), g(g(exhaust, fly), extra=sky) + g(ship, fly))
        for i, dx in enumerate((-34, -18, 0, 17, 33)):
            st = self.anim([(0, "opacity:0"), (6.7 + i * .06, "opacity:0;transform:scale(.3)"), (7.1, "opacity:.9;transform:scale(1)"),
                            (9.6, f"opacity:0;transform:translate({dx}px,-8px) scale(2)"), (n, "opacity:0")], n)
            body += at((a + dx * .7, b + 6 - abs(dx) * .2), f'<circle r="13" fill="{t["smoke"]}" style="{st}"/>')
        self.put((x - .8, y - .8, 0, x + .8, y + .8, 2.8), body)


class Mill(Island):
    """Autumn island: one straight line out of a sawtooth-roofed mill, with stock piled beside it."""

    def __init__(self, sheet, theme):
        cut = {(-5, -4), (-5, -3), (4, -4), (-5, 4), (-4, 4), (4, 4), (4, 3), (-5, 1), (1, 4)}
        tiles = {(x, y) for x in range(-5, 5) for y in range(-4, 5)} - cut
        tiles |= {(x, y) for x in range(4, 8) for y in range(-4, 0)}
        super().__init__(sheet, theme, "b", tiles, [(-4, -4, 1, 4), (1, 0, 4, 3)])
        t, w, lx = self.t, .48, -1
        self.pool(-1, 0, 3)
        self.pool(2.5, 1.5, 2)
        x0, x1, y0, y1, h = -4.2, .6, -3.6, -1.4, 1.8
        roof, tooth = "", (x1 - x0) / 4
        for i in range(4):
            a, b = x0 + i * tooth, x0 + (i + 1) * tooth
            roof += (poly([iso(a, y1, h), iso(b, y1, h), iso(b, y1, h + .75)], t["closed"])
                     + poly([iso(a, y0, h), iso(b, y0, h + .75), iso(b, y1, h + .75), iso(a, y1, h)], tone(t["closed"], .22))
                     + facex(b, y0, y1, h, h + .75, tone(t["closed"], -.2)) + facex(b, y0 + .15, y1 - .15, h + .12, h + .62, t["lamp"]))
        glass = "".join(facey(x, x + .5, y1, .7, 1.3, t["lamp"]) for x in (-3.9, -3.1, -2.3))
        self.shed(x0, y0, x1, y1, h, t["issue"], lx, out="y", extra=glass + roof)
        self.belt(lx - w, y1, lx + w, 2.7, 0, 1)
        path = [(lx, y) for y in range(-2, 4)]
        c = self.mouth(y=y1, mid=lx)
        self.ride("pr", path[:4], -2, range(6), hide=HIT, lo=(-99, y1), clip=c)
        self.ride("merged", path[2:], 0, range(6), show=HIT, hi=(99, 2.7))
        self.stamp(lx, 1, t["blue"], along="y")
        self.shed(lx - .85, 2.7, lx + .85, 4, 1.35, t["merged"], None, roof=tone(t["merged"], -.25),
                  extra=on_side(lx, 4, .75, icon("merge", t["ink"], 26)))
        # Water tower
        x, y = 2.6, -2.2
        self.shadow(x - .6, y - .6, x + .6, y + .6, 2.6)
        legs = "".join(cbox(x + a, y + b, 0, .12, .12, 1.5, t["dark"]) for a, b in ((-.45, -.45), (.45, -.45), (-.45, .45), (.45, .45)))
        self.put((x - .65, y - .65, 0, x + .65, y + .65, 3.1), legs + cbox(x, y, 1.5, 1.3, 1.3, 1, t["steel"]) + cbox(x, y, 2.5, .9, .9, .3, t["closed"])
                 + facey(x - .65, x + .65, y + .65, 1.85, 2.05, t["blue"]) + facex(x + .65, y - .65, y + .65, 1.85, 2.05, tone(t["blue"], -.2)))
        for x, y, z, s in ((1.8, .6, 0, "merged"), (2.7, .6, 0, "merged"), (2.7, 1.5, 0, "merged"), (1.8, 1.5, 0, "pr"), (2.25, .6, .72, "merged"), (2.7, 1.5, .72, "pr")):
            self.parcel(x, y, s, z)
        self.crate(7.35, -3.36)
        self.crate(7.35, -2.42)
        self.stand(.4, .7, "y", start=.4)
        self.stroll(.6, 3.2, 2.6, 12)
        for x, y, s, k in ((-3.4, .6, 1, "round"), (-4.2, -.6, .8, "pine"), (-3, 2.6, .85, "pine"), (3.9, -.7, .95, "round"), (1.4, -3.3, .8, "round"),
                           (3.7, -3.4, .8, "pine"), (2.6, 4.1, .75, "round")):
            self.tree(x, y, s, k)


class Loop(Island):
    """Desert island: a belt that goes in a circle around a windmill, so every PR becomes a new issue."""

    def __init__(self, sheet, theme):
        tiles = {(x, y) for x in range(-5, 5) for y in range(-5, 5) if (x + .5) ** 2 + (y + .5) ** 2 < 24}
        tiles |= {(x, y) for x in range(-8, -3) for y in range(0, 4)}
        super().__init__(sheet, theme, "c", tiles, [(-3, -3, 3, 3)], cycle=4)
        t, w, r = self.t, .48, 2
        self.pool(0, 0, 3)
        a0, a1 = -1.1, 1.1
        self.belt(-r - w, r - w, a0, r + w, 1, 0)
        self.belt(a1, r - w, r + w, r + w, 1, 0)
        self.belt(r - w, -r + w, r + w, r - w, 0, -1)
        self.belt(a1, -r - w, r + w, -r + w, -1, 0)
        self.belt(-r - w, -r - w, a0, -r + w, -1, 0)
        self.belt(-r - w, -r + w, -r + w, r - w, 0, 1)
        # Both doors on the right-hand side face the viewer, so blocks are clipped to them.
        self.ride("pr", [(x, r) for x in range(0, r + 1)], 0, lo=(a1, -99), clip=self.mouth(x=a1, mid=r))
        self.ride("pr", [(r, y) for y in range(r, -r - 1, -1)], r)
        self.ride("pr", [(x, -r) for x in range(r, -1, -1)], 3 * r, lo=(a1, -99), clip=self.mouth(x=a1, mid=-r))
        self.ride("issue", [(0, -r), (-1, -r), (-r, -r)] + [(-r, y) for y in range(-r + 1, r + 1)] + [(-1, r), (0, r)], 8, hi=(a0, 99))
        self.shed(a0, r - .85, a1, r + .85, 1.7, t["blue"], r,
                  extra=facey(-.75, .75, r + .85, .6, 1.4, t["screen"]) + on_side(0, r + .85, 1, icon("code", t["led"], 28, 2)))
        self.shed(a0, -r - .85, a1, -r + .85, 1.5, t["issue"], -r, roof=t["open"])
        # Windmill
        self.shadow(-.6, -.6, .6, .6, 2.8)
        spin = self.anim([(0, "transform:rotate(0deg)"), (6, "transform:rotate(360deg)")], 6)
        blade = "".join(f'<g transform="rotate({k * 90})"><path d="M-2 0V-62H2V0z" fill="{t["dark"]}"/><path d="M2-14H15V-60H2z" fill="{t["paper"]}"/></g>' for k in range(4))
        self.put((-.6, -.6, 0, .6, .6, 4.2), cbox(0, 0, 0, 1.2, 1.2, .9, t["yellow"]) + cbox(0, 0, .9, 1, 1, .9, t["yellow"]) + cbox(0, 0, 1.8, .8, .8, .9, t["yellow"])
                 + cbox(0, 0, 2.7, .95, .95, .35, t["closed"]) + facey(-.18, .18, .6, 0, .6, t["dark"]))
        self.over.append(on_side(0, .5, 2.55, g(blade, spin) + f'<circle r="5" fill="{t["dark"]}"/>'))
        # Solar panels
        for x, y in ((3.3, -1.6), (3.3, -.2), (3.3, 1.2)):
            self.shadow(x - .4, y - .5, x + .4, y + .5)
            panel = [iso(x - .45, y - .5, .85), iso(x + .45, y - .5, .3), iso(x + .45, y + .5, .3), iso(x - .45, y + .5, .85)]
            mid = [iso(x - .45, y, .85), iso(x + .45, y, .3), iso(x, y - .5, .575), iso(x, y + .5, .575)]
            self.put((x - .45, y - .5, 0, x + .45, y + .5, .9), cbox(x - .2, y, 0, .1, .1, .6, t["dark"]) + poly(panel, t["blue"], f'stroke="{t["steel"]}" stroke-width="3"')
                     + f'<path d="M{pts(mid[:2])}M{pts(mid[2:])}" stroke="{t["steel"]}" stroke-width="2"/>')
        self.crate(-7.35, 1.63)
        self.crate(-7.35, .66)
        self.stand(-3.4, .2, "x", start=.6)
        self.stand(1.05, .3, "y", start=.2)
        for x, y, s in ((-3.6, -1.6, 1), (-1.6, -3.9, .85), (1.4, -3.8, 1.1), (-2.2, 3.6, 1), (.6, 4, .8), (2.6, 3.4, .7)):
            self.tree(x, y, s, "cactus")


def drone(sheet, t):
    spin = sheet.anim([(0, "transform:scaleX(1)"), (.05, "transform:scaleX(.25)"), (.1, "transform:scaleX(1)")], .1)
    rotors = "".join(cbox(x, y, .3, .08, .08, .14, t["dark"]) + at(iso(x, y, .46), f'<ellipse rx="15" ry="5" fill="{t["steel"]}" opacity=".85" style="{spin}"/>')
                     for x, y in ((-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)))
    arms = "".join(cbox(x, y, .2, w, l, .1, t["dark"]) for x, y, w, l in ((0, -.5, 1.1, .1), (0, .5, 1.1, .1), (-.5, 0, .1, 1.1), (.5, 0, .1, 1.1)))
    return (arms + cbox(0, 0, .1, .6, .6, .3, t["bot"]) + facey(-.2, .2, .3, .17, .33, t["eye"])
            + facey(-.1, .1, .3, .21, .29, t["led"]) + rotors)


def dock_worker(sheet, t, cycle):
    # Build one worker facing the car, then mirror the whole assembly at the opposite dock.
    boots = cbox(.05, -.16, 0, .29, .17, .2, t["dark"]) + cbox(.05, .16, 0, .29, .17, .2, t["dark"])
    torso = cbox(0, 0, .18, .44, .56, .52, t["blue"])
    head = cbox(0, 0, .7, .56, .66, .46, t["bot"]) + facex(.28, -.27, .27, .78, 1.08, t["eye"])
    blink = sheet.anim([(0, "opacity:1"), (4.6, "opacity:1"), (4.62, "opacity:0"), (4.75, "opacity:0"), (4.77, "opacity:1"), (7, "opacity:1")], 7)
    head += g(facex(.28, -.18, -.06, .84, 1.02, t["led"]) + facex(.28, .06, .18, .84, 1.02, t["led"]), blink)
    head += f'<path d="M0-46v-9" stroke="{t["dark"]}" stroke-width="2.5"/><circle cy="-56" r="3.5" fill="{t["yellow"]}"/>'
    proud = cycle(window([(1.46, 2.12), (3.6, 4.46)], 20))
    smile = facex(.28, -.27, .27, .78, 1.08, t["eye"])
    smile += at(iso(.28, 0, .93), f'<path d="M-8 7l3-6 3 3M2 2l3-6 3 3" stroke="{t["led"]}" stroke-width="2.4" fill="none"/>')
    nod = cycle([(0, tr((0, 0))), (.2, tr((0, 0))), (.62, tr((3, 2))), (1.42, tr((0, 0))),
                 (1.62, tr((0, 4))), (1.85, tr((0, 0))), (2.4, tr((0, 0))), (3.25, tr((3, 2))),
                 (3.55, tr((0, 0))), (3.8, tr((0, 4))), (4, tr((0, 0))), (20, tr((0, 0)))])
    worker = at((0, 0), boots + torso + g(head + g(smile, proud), nod), .77)
    field = cycle(window([(.22, 1.42), (2.43, 3.62)], 20))
    pulse = sheet.anim([(0, "opacity:.45"), (.16, "opacity:1"), (.32, "opacity:.45")], .32, 0, "ease-in-out")
    flux = (f'<path d="M40-6q4 6 0 12M45-9q6 9 0 18" fill="none" stroke="{t["lamp"] if t["glow"] else t["blue"]}" '
            'stroke-width="2.5" stroke-linecap="round"/>')
    motion = [(0, False), (.38, False), (.67, True), (1.4, False), (2.48, False), (3.24, True), (3.55, False), (20, False)]
    lift = cycle([(beat, "transform:translateY(-6px) rotate(6deg)" if raised else "transform:rotate(18deg)") for beat, raised in motion])
    horseshoe = ('<path d="M33-6H24a6 6 0 0 0 0 12h9" stroke="#922e3c" stroke-width="8" fill="none"/>'
                 '<path d="M33-8H24a6 6 0 0 0 0 12h9" stroke="#ff4a50" stroke-width="7" fill="none"/>'
                 '<path d="M30-8h6M30 4h6" stroke="#eef6ff" stroke-width="7"/>'
                 '<path d="M30-4.5h6M30 7.5h6" stroke="#8696b1" stroke-width="2"/>')
    glove = at((15, -1), mitten(t))
    grip = [(beat, (15, -12 if raised else -6)) for beat, raised in motion]
    arm = stick(t, (-8.6, -9), grip, cycle)
    magnet = at((-14, 0), horseshoe + glove + g(g(flux, pulse), field))
    return worker + arm + at((14, -5), g(magnet, lift))


def tram(sheet, t, mill, loop, placements):
    steel = t["steel"] if t["glow"] else t["dark"]

    def point(u):
        return 418 + 404 * u, 85 + 194 * u * (1 - u)

    wire = f'<path d="M418 85Q620 182 822 85" stroke="{steel}" stroke-width="3" fill="none"/>'
    for i in range(1, 10):
        wire += at(point(i / 10), f'<path d="M0 0v7" stroke="{steel}" stroke-width="2"/><circle cy="9" r="3.5" fill="{t["lamp"]}"/>')
    car = f'<path d="M-9 0H9M0 0V14L-19 33V59M0 14L19 33V59" stroke="{steel}" fill="none" stroke-width="4" stroke-linejoin="round"/>'
    for dx in (-8, 8):
        car += f'<circle cx="{dx}" r="5" fill="{t["dark"]}"/><circle cx="{dx}" r="2" fill="{t["steel"]}"/>'
    car += at((0, 59), cbox(0, 0, -.18, 1, 1, .18, t["yellow"]), .62)
    travel, docks, freight = [], "", ""
    offset = 8
    for side, island, sym, incoming, start in ((-1, mill, "pr", "merged", 0), (1, loop, "merged", "pr", 10)):
        x, y = point((side + 1) / 2)
        travel.append((start, tr((x, y))))
        for i in range(25):
            u = .5 - .5 * math.cos(math.pi * i / 24)
            travel.append((start + 4 + i / 4, tr(point(u if side < 0 else 1 - u))))
        # A dock bot lowers one parcel into the lift and raises the next before departure.
        cycle = lambda frames: sheet.anim(frames, 20, start - offset, "ease-in-out")
        center = x + side * 62
        deck = y + 63
        origin, scale, base = placements[island]
        px, py = (center - origin[0]) / scale, (base - origin[1]) / scale
        foot = ((py + px / 2) / C, (py - px / 2) / C)
        height = (base - deck) / (.66 * C)
        island.shadow(foot[0] - .55, foot[1] - .55, foot[0] + .55, foot[1] + .55, height)
        # Extend the back edge so the workers stand clear of the cargo lifts.
        deck_x, deck_y = side * .37 - .36, -side * .37 - .36
        w, l = 3.52 - side * .36, 3.52 + side * .36
        shadow = top(deck_x - w / 2, deck_y - l / 2, deck_x + w / 2, deck_y + l / 2, 0, "#10192d")
        island.deck_shadow = at((px + (base - deck) * .46 / scale, py + (base - deck) * .35 / scale), shadow, .66 / scale)
        dock = (cbox(0, 0, -height, 1.04, 1.04, .19, t["dark"])
                + cbox(0, 0, -height + .19, .74, .74, height - .88, t["steel"])
                + cbox(0, 0, -.69, .74, .74, .16, tone(t["steel"], -.3))
                + cbox(0, 0, -.53, 1.32, 1.32, .26, t["dark"])
                + cbox(deck_x, deck_y, -.27, w, l, .27, t["steel"]))
        deck_clip = sheet.clip([(a * .66, b * .66) for a, b in
                                (iso(deck_x + i * w / 2, deck_y + j * l / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))])
        post_x = -side * 40
        shade = poly([(post_x - 5, -2), (post_x + 1, -6), (post_x + 33, 17), (post_x + 24, 21)], "#141c33")
        dock += g(shade, "opacity:.32", deck_clip)
        dock += cbox(0, 0, 0, 1.05, 1.05, .1, t["dark"])
        for dx, dy in ((1.35, .8), (.8, 1.35)):
            dock += cbox(dx, dy, 0, .17, .17, .27, t["yellow"]) + cbox(dx, dy, .27, .17, .17, .1, t["lamp"])
        docks += at((center, deck), dock, .66)
        pole = cbox(0, 0, -.12, .45, .45, .22, t["dark"]) + cbox(0, 0, .1, .22, .22, 2.38, t["steel"]) + cbox(0, 0, 2.48, .35, .35, .2, t["yellow"])
        docks += at((x + side * 22, y + 60), pole, .6)
        docks += f'<path d="M{x + side * 22} {y}H{x}" stroke="{steel}" stroke-width="5"/>'
        # Keep a visible gap between the energized poles and the edge of the parcel.
        home, pickup = 103, 65
        drop = pickup + abs(center - x)
        pos = lambda distance: tr((side * (distance - home), 0))
        walk = cycle([(0, pos(home)), (.38, pos(pickup)), (.67, pos(pickup)), (1.4, pos(drop)),
                      (2.48, pos(drop)), (3.24, pos(pickup)), (3.55, pos(pickup)), (4, pos(home)), (20, pos(home))])
        feet = at((side * (home - 62), -22), '<ellipse cx="4" cy="2" rx="17" ry="7" fill="#0e172a" opacity=".27"/>')
        docks += at((center, deck), g(g(feet, walk), extra=deck_clip))
        worker = g(dock_worker(sheet, t, cycle), extra=f'transform="scale({-side} 1)"')
        docks += at((x + side * home, y + 41), g(worker, walk))
        here, raised = tr((x, y + 59)), tr((x, y + 45))
        lift, below = tr((center, y + 59)), tr((center, y + 108))
        unload = cycle([(0, here), (.38, here), (.67, raised), (1.4, lift), (1.78, below), (20, below)])
        load = cycle([(0, below), (2.12, below), (2.48, lift), (3.24, raised), (3.55, here), (4, here), (20, here)])
        hatch = sheet.clip([(center - 106, y - 12), (center + 106, y - 12), (center + 106, y + 70),
                            (center + 22, y + 60), (center, y + 71), (center - 22, y + 60), (center - 106, y + 70)])
        for symbol, motion, span in ((incoming, unload, (0, 1.8)), (sym, load, (2, 4))):
            parcel = at((0, 0), at((0, Z * C), mill.use(symbol)), .62)
            freight += g(g(parcel, motion), sheet.anim(window([span], 20), 20, start - offset), hatch)
        car += g(at((0, 59), at((0, Z * C), mill.use(sym)), .62), sheet.anim(window([(4, 10)], 20), 20, start - offset))
    return docks + wire + g(car, sheet.anim(travel, 20, -offset)) + freight


def cloud(sheet, t, x, y, k, sway, beats):
    st = sheet.anim([(0, "transform:none"), (beats / 2, f"transform:translateX({sway}px)"), (beats, "transform:none")], beats, 0, "ease-in-out")
    return at((x, y), f'<path d="M-60 0a22 22 0 0 1 8-42a34 34 0 0 1 62-10a26 26 0 0 1 40 16a19 19 0 0 1 6 36z" fill="{t["cloud"]}" style="{st}"/>', k)


def recolour(theme, haze, **colours):
    """A copy of the theme with some colours swapped, faded toward the sky to push it into the distance."""
    sky = "#0d1117" if theme["glow"] else "#dcebf8"
    return {k: mix(v, sky, haze) if isinstance(v, str) else v for k, v in {**theme, **colours}.items()}


def draw(t):
    s, night, sky = Sheet(), t["glow"], []
    autumn = dict(grass="#5a5a35", grass2="#53522f", leaf="#a34e2c", leaf2="#b8762f") if night else \
        dict(grass="#d8c667", grass2="#cfbb5c", leaf="#e0703a", leaf2="#f0a23c", dirt="#a8744c")
    desert = dict(grass="#6d5a5c", grass2="#655355", dirt="#5a3f45", leaf="#2f7d62", rock="#4b3d50") if night else \
        dict(grass="#f3d9a4", grass2="#edcf95", dirt="#d08f62", leaf="#4fa974", rock="#a8786a")
    home = Home(s, t)
    mill = Mill(s, recolour(t, .12, **autumn))
    loop = Loop(s, recolour(t, .16, **desert))
    if night:
        for i in range(46):
            x, y = (i * 397 + 60) % W, (i * 211 + 31) % 420
            st = s.anim([(0, "opacity:.9"), (3, "opacity:.25"), (6, "opacity:.9")], 6, i * .7)
            sky.append(f'<circle cx="{x}" cy="{y}" r="{1.3 + i % 3 * .5:.1f}" fill="#dfe7ff" style="{st}"/>')
    # Only loose stones drift independently of the cable anchors.
    drift = lambda body, px, beats, start: g(body, s.anim([(0, "transform:none"), (beats / 2, f"transform:translateY({px}px)"), (beats, "transform:none")],
                                                         beats, start, "ease-in-out"))
    stones = [drift(at((x, y), cbox(0, 0, 0, size, size, size, t["rock"])), 9, 7, i)
              for i, (x, y, size) in enumerate(((298, 291, .25), (330, 276, .14), (1051, 406, .22),
                                               (292, 805, .32), (325, 826, .15), (945, 946, .24)))]
    placements = {mill: ((203, 177), .51, 211), loop: ((1034, 232), .54, 210)}
    cable = tram(s, t, mill, loop, placements)
    islands = [at(origin, island.svg(), scale) for island, (origin, scale, _) in placements.items()]
    body = [*sky, *stones, cloud(s, t, 630, 65, .62, 25, 34), cloud(s, t, 1150, 440, .68, -30, 30),
            cloud(s, t, 79, 432, .6, 26, 28), *islands,
            cable, at((637, 586), home.svg()),
            cloud(s, t, 1080, 990, .85, -36, 26), cloud(s, t, 130, 889, .8, 30, 34)]
    glow = "".join(f'<radialGradient id="{n}"><stop stop-color="{c}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
                   for n, c in (("warm", "#ffb648"), ("cool", "#4d7dff")))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">'
            f'<title>Three floating islands where robots turn issues into merged pull requests</title><style>{"".join(s.css)}'
            f'@media (prefers-reduced-motion:reduce){{*{{animation-play-state:paused!important}}}}</style>'
            f'<defs>{glow}{"".join(s.defs)}</defs>{"".join(body)}</svg>\n')


if __name__ == "__main__":
    for name, theme in THEMES.items():
        with open(f"{name}.svg", "w") as fh:
            fh.write(draw(theme))
