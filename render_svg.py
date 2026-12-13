"""Draw a stylized SVG portrait per species from its recorded traits (standard library only).

    python render_svg.py frogs        # writes frogs/svg/<id>.svg
    python render_svg.py all          # every group that has data/species.json
    python render_svg.py gallery      # writes gallery.html (a few hundred portraits, frosted glass)

The drawings are STYLIZED. Proportions follow the numbers in `appearance`; anything unknown uses a fixed
default and the SVG's <desc> says so. Colour: Wikidata colour (P462) when known, else a palette picked from
the family name. Output is deterministic: the same record always gives the same bytes (no randomness, no
Python hash(), which changes between runs).
"""
import csv
import json
import math
import sys
import zlib
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent
GROUPS = ["frogs", "salamanders", "caecilians", "lizards-snakes", "turtles", "crocodilians", "birds", "mammals",
          "sharks", "octopuses"]
MAX_BYTES = 4096

COLOR_WORDS = {
    "white": "#f1ede2", "black": "#2b2b2e", "grey": "#8c8f94", "gray": "#8c8f94", "brown": "#7b5233",
    "red": "#c2402f", "orange": "#e08a2c", "yellow": "#e4c53c", "green": "#4f9a4a", "blue": "#3f74b8",
    "purple": "#7c4fa0", "pink": "#e18fa9", "tan": "#c9ad7f", "beige": "#cdb994", "cream": "#ebe0be",
    "golden": "#d3a62c", "gold": "#d3a62c", "silver": "#b9bdc3", "olive": "#7d8442", "rufous": "#a8522d",
}
SHARKS_RAYS = {"Myliobatiformes", "Rajiformes", "Torpediniformes", "Rhinopristiformes"}  # flat-bodied orders
MARINE_TURTLES = {"Cheloniidae", "Dermochelyidae"}
FLAT_TURTLES = {"Trionychidae", "Carettochelyidae"}
DOME_TURTLES = {"Testudinidae"}
# Snakes, worm lizards and the limbless lizard families: drawn as a coil, everything else with four legs.
LEGLESS_FAMILIES = {
    "Acrochordidae", "Aniliidae", "Anomalepididae", "Anomochilidae", "Atractaspididae", "Boidae", "Bolyeriidae",
    "Calabariidae", "Candoiidae", "Charinidae", "Colubridae", "Cyclocoridae", "Cylindrophiidae", "Dipsadidae",
    "Elapidae", "Erycidae", "Gerrhopilidae", "Homalopsidae", "Lamprophiidae", "Leptotyphlopidae", "Loxocemidae",
    "Natricidae", "Pareidae", "Prosymnidae", "Psammophiidae", "Pseudaspididae", "Pseudoxenodontidae",
    "Pseudoxyrhophiidae", "Pythonidae", "Sanziniidae", "Tropidophiidae", "Typhlopidae", "Ungaliophiidae",
    "Uropeltidae", "Viperidae", "Xenodermidae", "Xenopeltidae", "Xenophidiidae", "Xenotyphlopidae",
    "Amphisbaenidae", "Bipedidae", "Blanidae", "Cadeidae", "Rhineuridae", "Trogonophidae",
    "Anniellidae", "Dibamidae", "Pygopodidae",
}


def _f(v):
    """Short number: one decimal, no trailing .0."""
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _hsl(h, s, l):
    s, l = s / 100, l / 100
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(h // 60) % 6]
    return "#%02x%02x%02x" % tuple(round((v + m) * 255) for v in (r, g, b))


def _shade(hex_color, factor):
    """Lighter (factor > 1) or darker (< 1) version of a #rrggbb colour."""
    rgb = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    if factor > 1:
        rgb = [v + (255 - v) * (factor - 1) for v in rgb]
    else:
        rgb = [v * factor for v in rgb]
    return "#%02x%02x%02x" % tuple(round(_clamp(v, 0, 255)) for v in rgb)


def palette(rec):
    """(main, light, dark, accent). Wikidata colour when it names a known colour word, else family palette."""
    app = rec.get("appearance") or {}
    named = []
    for c in app.get("colors") or []:
        for word in c.replace("-", " ").split():
            if word in COLOR_WORDS:
                named.append(COLOR_WORDS[word])
    if named:
        main = named[0]
        accent = named[1] if len(named) > 1 else _shade(main, 0.7)
        return main, _shade(main, 1.45), _shade(main, 0.6), accent, True
    fam = rec["taxonomy"]["family"]
    hue = zlib.crc32(fam.encode("utf-8")) % 360
    tweak = zlib.crc32(rec["scientificName"].encode("utf-8")) % 9  # same family, slightly different species
    main = _hsl(hue, 42, 44 + tweak)
    return main, _shade(main, 1.5), _shade(main, 0.6), _hsl((hue + 40) % 360, 55, 55), False


def _wrap(rec, body, defaults, bg):
    sci = escape(rec["scientificName"])
    en = escape(rec.get("en") or "")
    title = f"{en} ({sci})" if en else sci
    note = "Stylized portrait drawn by code from recorded traits; not an exact depiction."
    if defaults:
        note += " Default proportions used for: " + ", ".join(defaults) + "."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 100" role="img">'
            f'<title>{title}</title><desc>{escape(note)}</desc>'
            f'<rect width="120" height="100" rx="10" fill="{bg}"/>{body}</svg>\n')


def _bg(rec, group):
    hue = zlib.crc32(group.encode("utf-8")) % 360
    return _hsl(hue, 30, 92)


# ---- birds -------------------------------------------------------------------------------------
def draw_bird(rec):
    a = rec.get("appearance") or {}
    main, light, dark, accent, _ = palette(rec)
    defaults = []

    def ratio(num_key, den_key, default, name):
        n, d = a.get(num_key), a.get(den_key)
        if n and d:
            return n / d
        defaults.append(name)
        return default

    beak_r = ratio("beakLengthCulmenMm", "wingLengthMm", 0.2, "beak length")
    depth_r = ratio("beakDepthMm", "wingLengthMm", 0.08, "beak depth")
    tail_r = ratio("tailLengthMm", "wingLengthMm", 0.8, "tail")
    tars_r = ratio("tarsusLengthMm", "wingLengthMm", 0.25, "legs")
    beak_len = _clamp(60 * beak_r, 4, 26)
    beak_h = _clamp(60 * depth_r, 2.5, 13)
    tail_len = _clamp(38 * tail_r, 9, 52)
    leg_len = _clamp(60 * tars_r, 6, 20)
    mass = a.get("massG")
    scale = _clamp(0.72 + 0.1 * math.log10(mass / 10), 0.62, 1.1) if mass else 0.85
    if not mass:
        defaults.append("size")
    hx, hy = 80, 36  # head centre
    bx = hx + 9  # beak root
    beak = (f'<path d="M{_f(bx)} {_f(hy - beak_h / 2)}L{_f(bx + beak_len)} {_f(hy + beak_h * 0.15)}'
            f'L{_f(bx)} {_f(hy + beak_h / 2)}Z" fill="{accent}" stroke="{dark}" stroke-width=".6"/>')
    tail = (f'<path d="M38 42L{_f(38 - tail_len)} {_f(46 + tail_len * 0.18)}L{_f(38 - tail_len + 3)} '
            f'{_f(53 + tail_len * 0.18)}L38 54Z" fill="{dark}"/>')
    legs = "".join(f'<path d="M{x} 62V{_f(62 + leg_len)}M{x - 4} {_f(62 + leg_len)}H{x + 4}" stroke="{dark}" '
                   f'stroke-width="1.6" fill="none" stroke-linecap="round"/>' for x in (54, 62))
    body = (f'<g transform="translate({_f(60 - 60 * scale)} {_f(50 - 50 * scale + 8)}) scale({_f(scale)})">'
            f'{legs}{tail}<ellipse cx="58" cy="48" rx="26" ry="16" fill="{main}"/>'
            f'<ellipse cx="62" cy="55" rx="17" ry="8" fill="{light}"/>'
            f'<path d="M36 46Q54 34 76 50Q56 62 36 46Z" fill="{dark}" opacity=".75"/>'
            f'<circle cx="{hx}" cy="{hy}" r="10" fill="{main}"/>{beak}'
            f'<circle cx="{hx + 2}" cy="{hy - 2}" r="1.8" fill="#1d1d1d"/></g>')
    return _wrap(rec, body, defaults, _bg(rec, "birds"))


# ---- frogs -------------------------------------------------------------------------------------
def draw_frog(rec):
    a = rec.get("appearance") or {}
    main, light, dark, accent, _ = palette(rec)
    defaults = []
    length = a.get("lengthCm")
    if length:
        scale = _clamp(0.55 + 0.45 * (math.log10(length) - math.log10(1.5)) / (math.log10(12) - math.log10(1.5)), 0.5, 1.0)
    else:
        scale, defaults = 0.75, ["size"]
    s = _f(scale)
    body = (f'<g transform="translate({_f(60 - 60 * scale)} {_f(98 - 98 * scale)}) scale({s})">'
            f'<ellipse cx="32" cy="82" rx="14" ry="8" fill="{dark}"/><ellipse cx="88" cy="82" rx="14" ry="8" fill="{dark}"/>'
            f'<ellipse cx="60" cy="68" rx="34" ry="24" fill="{main}"/><ellipse cx="60" cy="76" rx="22" ry="14" fill="{light}"/>'
            f'<ellipse cx="60" cy="46" rx="26" ry="16" fill="{main}"/>'
            f'<circle cx="46" cy="34" r="8" fill="{main}"/><circle cx="74" cy="34" r="8" fill="{main}"/>'
            f'<circle cx="46" cy="34" r="4.4" fill="#f4f0d8"/><circle cx="74" cy="34" r="4.4" fill="#f4f0d8"/>'
            f'<ellipse cx="46" cy="34" rx="1.6" ry="3.4" fill="#1d1d1d"/><ellipse cx="74" cy="34" rx="1.6" ry="3.4" fill="#1d1d1d"/>'
            f'<path d="M44 52Q60 60 76 52" stroke="{dark}" stroke-width="1.6" fill="none" stroke-linecap="round"/></g>')
    return _wrap(rec, body, defaults, _bg(rec, "frogs"))


# ---- sharks and rays ---------------------------------------------------------------------------
def draw_shark(rec):
    a = rec.get("appearance") or {}
    main, light, dark, accent, _ = palette(rec)
    defaults = []
    length = a.get("lengthCm")
    if length:
        L = 28 + 60 * _clamp((math.log10(length) - 1.5) / 2.0, 0, 1)  # 30 cm .. 3 m+ -> 28..88 units
    else:
        L, defaults = 58, ["length"]
    x0, x1 = 60 - L / 2, 60 + L / 2
    if rec["taxonomy"].get("order") in SHARKS_RAYS:
        w = _clamp(L * 0.55, 22, 46)
        body = (f'<path d="M60 {_f(50 - w / 2)}L{_f(60 + w * 0.9)} 50L60 {_f(50 + w / 2)}L{_f(60 - w * 0.9)} 50Z" fill="{main}"/>'
                f'<path d="M60 {_f(50 + w / 2)}L{_f(60 + w * 0.5)} 50L{_f(60 - w * 0.5)} 50Z" fill="{light}" opacity=".7"/>'
                f'<path d="M{_f(60 - w * 0.9)} 50L{_f(x0 - 4)} {_f(50 + L * 0.2)}" stroke="{dark}" stroke-width="2" stroke-linecap="round"/>'
                f'<circle cx="55" cy="46" r="1.8" fill="#1d1d1d"/><circle cx="65" cy="46" r="1.8" fill="#1d1d1d"/>')
    else:
        h = _clamp(L * 0.2, 7, 15)
        body = (f'<path d="M{_f(x0)} 54Q{_f(x0 + L * 0.3)} {_f(50 - h)} {_f(x1)} 52Q{_f(x0 + L * 0.5)} {_f(50 + h)} {_f(x0)} 54Z" fill="{main}"/>'
                f'<path d="M{_f(x0 + L * 0.12)} 56Q{_f(x0 + L * 0.5)} {_f(50 + h * 0.8)} {_f(x1 - 2)} 54Q{_f(x0 + L * 0.5)} {_f(52 + h * 0.4)} {_f(x0 + L * 0.12)} 56Z" fill="{light}"/>'
                f'<path d="M{_f(x0 + L * 0.42)} {_f(50 - h * 0.9)}L{_f(x0 + L * 0.5)} {_f(50 - h * 1.9)}L{_f(x0 + L * 0.6)} {_f(50 - h * 0.7)}Z" fill="{dark}"/>'
                f'<path d="M{_f(x0)} 54L{_f(x0 - 8)} {_f(44)}L{_f(x0 - 4)} 54L{_f(x0 - 8)} 64Z" fill="{dark}"/>'
                f'<path d="M{_f(x0 + L * 0.5)} {_f(50 + h * 0.6)}L{_f(x0 + L * 0.4)} {_f(50 + h * 1.6)}L{_f(x0 + L * 0.6)} {_f(50 + h * 0.7)}Z" fill="{dark}"/>'
                f'<circle cx="{_f(x1 - L * 0.12)}" cy="49" r="1.6" fill="#1d1d1d"/>')
    return _wrap(rec, body, defaults, _bg(rec, "sharks"))


# ---- turtles -----------------------------------------------------------------------------------
def draw_turtle(rec):
    a = rec.get("appearance") or {}
    main, light, dark, accent, _ = palette(rec)
    defaults = []
    length = a.get("lengthCm")
    if length:
        w = 24 + 22 * _clamp((math.log10(length) - 1.0) / 1.2, 0, 1)  # 10 cm .. 160 cm -> 24..46
    else:
        w, defaults = 34, ["shell size"]
    fam = rec["taxonomy"]["family"]
    h = w * (0.95 if fam in DOME_TURTLES else 0.3 if fam in FLAT_TURTLES else 0.6)
    cy = 64
    legs = ""
    if fam in MARINE_TURTLES:
        legs = (f'<path d="M{_f(60 + w * 0.3)} {cy}L{_f(60 + w * 0.7)} {cy + 14}L{_f(60 + w * 0.15)} {cy + 4}Z" fill="{dark}"/>'
                f'<path d="M{_f(60 - w * 0.4)} {cy}L{_f(60 - w * 0.9)} {cy + 12}L{_f(60 - w * 0.2)} {cy + 3}Z" fill="{dark}"/>')
    else:
        legs = "".join(f'<rect x="{_f(60 + dx - 4)}" y="{cy - 2}" width="8" height="12" rx="3" fill="{dark}"/>' for dx in (-w * 0.55, w * 0.5))
    scutes = "".join(f'<path d="M{_f(60 + dx * w)} {_f(cy - h * 0.15)}Q{_f(60 + dx * w * 1.1)} {_f(cy - h * 0.7)} {_f(60 + dx * w * 0.6)} {_f(cy - h * 0.92)}" '
                     f'stroke="{dark}" stroke-width=".9" fill="none"/>' for dx in (-0.6, -0.2, 0.2, 0.6))
    body = (f'{legs}<path d="M{_f(60 + w * 0.85)} {cy - 4}L{_f(60 + w * 1.25)} {cy - 8}Q{_f(60 + w * 1.4)} {cy - 4} {_f(60 + w * 1.2)} {cy + 1}Z" fill="{light}"/>'
            f'<circle cx="{_f(60 + w * 1.2)}" cy="{cy - 6}" r="1.2" fill="#1d1d1d"/>'
            f'<path d="M{_f(60 - w)} {cy}Q60 {_f(cy - h * 2.1)} {_f(60 + w)} {cy}Z" fill="{main}"/>{scutes}'
            f'<rect x="{_f(60 - w)}" y="{cy}" width="{_f(2 * w)}" height="3.5" rx="1.7" fill="{light}"/>')
    return _wrap(rec, body, defaults, _bg(rec, "turtles"))


# ---- mammals -----------------------------------------------------------------------------------
def draw_mammal(rec):
    a = rec.get("appearance") or {}
    main, light, dark, accent, _ = palette(rec)
    defaults = []
    mass = a.get("massG")
    if mass:
        scale = _clamp(0.55 + 0.1 * (math.log10(mass) - 1.0), 0.5, 1.05)  # 10 g .. 10 t
    else:
        scale, defaults = 0.78, ["size"]
    s = _f(scale)
    body = (f'<g transform="translate({_f(60 - 60 * scale)} {_f(100 - 100 * scale - 2)}) scale({s})">'
            f'<path d="M30 56Q14 52 12 36" stroke="{dark}" stroke-width="5" fill="none" stroke-linecap="round"/>'
            + "".join(f'<rect x="{x}" y="64" width="7" height="22" rx="3" fill="{dark}"/>' for x in (34, 44, 70, 80)) +
            f'<ellipse cx="58" cy="56" rx="30" ry="16" fill="{main}"/><ellipse cx="60" cy="63" rx="20" ry="8" fill="{light}"/>'
            f'<circle cx="92" cy="42" r="12" fill="{main}"/><ellipse cx="102" cy="46" rx="7" ry="5" fill="{light}"/>'
            f'<path d="M84 33L86 20L93 31Z" fill="{dark}"/><circle cx="95" cy="40" r="1.7" fill="#1d1d1d"/></g>')
    return _wrap(rec, body, defaults, _bg(rec, "mammals"))


def draw_octopus(rec):
    main, light, dark, _, _ = palette(rec)
    arms = []
    for side in (-1, 1):
        for i in range(4):
            end = 60 + side * (48 - i * 11)
            y = 64 + i * 6
            arms.append(f'<path d="M60 51 Q{end} {y+21} {end} {y} q{side*2} -8 {side*5} -6" '
                        f'fill="none" stroke="{main}" stroke-width="5" stroke-linecap="round"/>')
    body = ("".join(arms) + f'<ellipse cx="60" cy="34" rx="19" ry="24" fill="{main}"/>'
            f'<ellipse cx="54" cy="26" rx="5" ry="10" fill="{light}"/>'
            f'<path d="M47 48h5m16 0h5" stroke="{dark}" stroke-width="3" stroke-linecap="round"/>')
    return _wrap(rec, body, ["mantle and arms"], _bg(rec, "octopuses"))


# ---- lizards and snakes ------------------------------------------------------------------------
def _legless(rec):
    fam = rec["taxonomy"]["family"]
    return fam in LEGLESS_FAMILIES or rec["taxonomy"].get("order") == "Serpentes"


def draw_squamate(rec):
    main, light, dark, accent, _ = palette(rec)
    if _legless(rec):
        curve = "M16 72Q30 44 48 62T80 56Q92 50 98 42"
        body = (f'<path d="{curve}" fill="none" stroke="{main}" stroke-width="7.5" stroke-linecap="round"/>'
                f'<path d="{curve}" fill="none" stroke="{light}" stroke-width="2" stroke-linecap="round" opacity=".7" transform="translate(0 2.2)"/>'
                f'<path d="M104 36l6 -4m-6 4l7 0" stroke="{accent}" stroke-width="1" stroke-linecap="round"/>'
                f'<ellipse cx="100" cy="39" rx="6.5" ry="4.6" fill="{main}" transform="rotate(-35 100 39)"/>'
                f'<circle cx="101.5" cy="37.5" r="1.3" fill="#1d1d1d"/>')
        return _wrap(rec, body, ["body shape (legless form)"], _bg(rec, "lizards-snakes"))
    legs = "".join(f'<path d="M{x} 62L{x + dx} 73h{dx}" stroke="{dark}" stroke-width="3.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                   for x, dx in ((50, -5), (74, 5)))
    body = (f'<path d="M44 55Q20 52 8 72Q26 61 44 63Z" fill="{dark}"/>{legs}'
            f'<ellipse cx="62" cy="58" rx="22" ry="8" fill="{main}"/><ellipse cx="64" cy="61.5" rx="15" ry="3.6" fill="{light}"/>'
            f'<ellipse cx="89" cy="54" rx="9.5" ry="6" fill="{main}"/><circle cx="92" cy="52" r="1.5" fill="#1d1d1d"/>'
            f'<path d="M48 52l4 -4 4 4 4 -4 4 4 4 -4 4 4" stroke="{accent}" stroke-width="1.1" fill="none" stroke-linejoin="round"/>')
    return _wrap(rec, body, ["body shape (four-legged form)"], _bg(rec, "lizards-snakes"))


# ---- crocodilians ------------------------------------------------------------------------------
def draw_crocodilian(rec):
    main, light, dark, _, _ = palette(rec)
    snout_h = 3.6 if rec["taxonomy"]["family"] == "Gavialidae" else 6.4  # gharials: thin snout
    scutes = "".join(f'<path d="M{x} 53l3 -4.5 3 4.5Z" fill="{dark}"/>' for x in range(34, 76, 7))
    legs = "".join(f'<rect x="{x}" y="62" width="9" height="9" rx="3" fill="{dark}"/>' for x in (38, 66))
    body = (f'<path d="M32 54L4 64L32 67Z" fill="{dark}"/>{legs}{scutes}'
            f'<ellipse cx="56" cy="60" rx="28" ry="8" fill="{main}"/><ellipse cx="58" cy="64" rx="20" ry="3.4" fill="{light}"/>'
            f'<rect x="80" y="{_f(61 - snout_h)}" width="33" height="{_f(snout_h)}" rx="{_f(snout_h / 2)}" fill="{main}"/>'
            f'<ellipse cx="82" cy="57" rx="9" ry="7" fill="{main}"/><circle cx="84" cy="52.5" r="2.6" fill="{main}"/>'
            f'<circle cx="84.4" cy="52.3" r="1.2" fill="#1d1d1d"/>')
    return _wrap(rec, body, ["body shape"], _bg(rec, "crocodilians"))


# ---- salamanders and caecilians ----------------------------------------------------------------
def draw_salamander(rec):
    main, light, dark, accent, _ = palette(rec)
    legs = "".join(f'<path d="M{x} 61L{x + dx} 71h{dx}" stroke="{dark}" stroke-width="3.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                   for x, dx in ((48, -4), (74, 4)))
    spots = "".join(f'<circle cx="{x}" cy="{y}" r="1.7" fill="{accent}"/>' for x, y in ((50, 55), (58, 53), (66, 55), (74, 53)))
    body = (f'<path d="M44 53Q22 50 8 64Q24 66 44 64Z" fill="{main}"/>{legs}'
            f'<ellipse cx="62" cy="58" rx="22" ry="7.5" fill="{main}"/><ellipse cx="62" cy="61.5" rx="15" ry="3.2" fill="{light}"/>'
            f'<ellipse cx="90" cy="56" rx="10" ry="7.5" fill="{main}"/><circle cx="94" cy="53" r="1.9" fill="#1d1d1d"/>{spots}')
    return _wrap(rec, body, ["body shape"], _bg(rec, "salamanders"))


def draw_caecilian(rec):
    main, light, dark, _, _ = palette(rec)
    curve = "M14 62Q30 82 48 62T82 60Q94 52 102 56"
    body = (f'<path d="{curve}" fill="none" stroke="{main}" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="{curve}" fill="none" stroke="{dark}" stroke-width="9" stroke-dasharray="1 4.5" opacity=".4"/>'
            f'<circle cx="101" cy="54.5" r="1" fill="#1d1d1d"/>')
    return _wrap(rec, body, ["body shape"], _bg(rec, "caecilians"))


RENDER = {"birds": draw_bird, "frogs": draw_frog, "sharks": draw_shark, "turtles": draw_turtle,
          "mammals": draw_mammal, "octopuses": draw_octopus, "lizards-snakes": draw_squamate,
          "crocodilians": draw_crocodilian, "salamanders": draw_salamander, "caecilians": draw_caecilian}


def render(group, rec):
    return RENDER[group](rec)


# ---- IO ----------------------------------------------------------------------------------------
def load_species(group):
    """All living species of a group, reading the per-family files when species.json is split."""
    index = json.loads((ROOT / group / "data" / "species.json").read_text(encoding="utf-8"))
    if not index.get("split"):
        return index["species"]
    out = []
    for info in index["files"].values():
        out.extend(json.loads((ROOT / group / "data" / info["file"]).read_text(encoding="utf-8"))["species"])
    return out


def render_group(group):
    out = ROOT / group / "svg"
    out.mkdir(exist_ok=True)
    total, biggest, n = 0, 0, 0
    written = set()
    for rec in load_species(group):
        svg = render(group, rec)
        size = len(svg.encode("utf-8"))
        assert size < MAX_BYTES, (rec["id"], size)
        (out / f"{rec['id']}.svg").write_text(svg, encoding="utf-8", newline="\n")
        written.add(f"{rec['id']}.svg")
        total, biggest, n = total + size, max(biggest, size), n + 1
    stale = [f for f in out.glob("*.svg") if f.name not in written]  # species dropped since the last render
    for f in stale:
        f.unlink()
    print(f"{group}: {n} svg, {total / 1e6:.1f} MB total, largest {biggest} bytes, {len(stale)} stale removed")


# ---- gallery -----------------------------------------------------------------------------------
def pick_sample(recs, k):
    """k species spread over families (round-robin, biggest families first), preferring real trait data and an English name."""
    by_family = {}
    for r in recs:
        by_family.setdefault(r["taxonomy"]["family"], []).append(r)
    for fam in by_family:
        by_family[fam].sort(key=lambda r: (not (r.get("appearance") or {}).get("fieldSources"), not r.get("en"), r["scientificName"]))
    order = sorted(by_family, key=lambda f: (-len(by_family[f]), f))
    chosen, i = [], 0
    while len(chosen) < k and any(i < len(v) for v in by_family.values()):
        for fam in order:
            if i < len(by_family[fam]) and len(chosen) < k:
                chosen.append(by_family[fam][i])
        i += 1
    return chosen


def build_gallery(per_group=70):
    cards = []
    for g in GROUPS:
        if not (ROOT / g / "data" / "species.json").exists():
            continue
        records = load_species(g)
        worms_names = {}
        if g == "octopuses":
            with (ROOT / g / "data/worms_names.csv").open(encoding="utf8", newline="") as f:
                for row in csv.DictReader(f):
                    if row["library_id"]:
                        worms_names.setdefault(row["library_id"], set()).add(row["worms_name"])
        for r in (records if g == "octopuses" else pick_sample(records, per_group)):
            app = r.get("appearance") or {}
            cards.append({"g": g, "id": r["id"], "sci": r["scientificName"], "en": r.get("en") or "",
                          "fam": r["taxonomy"]["family"], "note": r.get("looksNote") or "",
                          "real": bool(app.get("fieldSources")), "svg": render(g, r),
                          "synonyms": sorted(set(r["synonyms"]) | worms_names.get(r["id"], set())) if g == "octopuses" else []})
    html = (ROOT / "gallery_template.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(cards, ensure_ascii=False).replace("</", "<\\/"))
    (ROOT / "gallery.html").write_text(html, encoding="utf-8")
    print(f"gallery.html: {len(cards)} portraits, {len(html) / 1e6:.2f} MB")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "gallery":
        build_gallery()
    elif arg == "all":
        for g in GROUPS:
            if (ROOT / g / "data" / "species.json").exists():
                render_group(g)
    elif arg in GROUPS:
        render_group(arg)
    else:
        sys.exit(f"usage: python render_svg.py <{'|'.join(GROUPS)}|all|gallery>")
