"""Open trait data -> `appearance` objects, plus the deterministic `looksNote` templates.

Everything here is standard library. A value is only ever copied from a source file or computed from
those copied numbers; anything unknown stays None.
"""
import csv
import json
import statistics
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from xlsx_min import sheet_rows

ROOT = Path(__file__).parent
TRAITS_RAW = ROOT / "traits_raw"
UA = "species-library-builder/0.2 (open data script)"

SOURCES = {
    "avonet": {"name": "AVONET (Tobias et al. 2022, Ecology Letters)", "license": "CC BY 4.0",
               "url": "https://doi.org/10.6084/m9.figshare.16586228.v7"},
    "elton": {"name": "EltonTraits 1.0 (Wilman et al. 2014, Ecology)", "license": "CC0 1.0",
              "url": "https://doi.org/10.6084/m9.figshare.3559887.v1"},
    "amphibio": {"name": "AmphiBIO v1 (Oliveira et al. 2017, Scientific Data)", "license": "CC BY 4.0",
                 "url": "https://doi.org/10.6084/m9.figshare.4644424.v5"},
    "wikidata": {"name": "Wikidata (properties P2067 mass, P2043 length, P462 colour)", "license": "CC0 1.0",
                 "url": "https://www.wikidata.org/"},
}
FILES = {
    "avonet": ("avonet/avonet.xlsx", "https://ndownloader.figshare.com/files/34480856"),
    "elton": ("elton/MamFuncDat.txt", "https://ndownloader.figshare.com/files/5631084"),
    "amphibio": ("amphibio/AmphiBIO_v1.zip", "https://ndownloader.figshare.com/files/8828578"),
}

# fields every record of a group carries (None when unknown)
COMMON = ["massG", "lengthCm", "colors"]
FIELDS = {
    "birds": COMMON + ["beakLengthCulmenMm", "beakLengthNaresMm", "beakWidthMm", "beakDepthMm", "wingLengthMm",
                       "tailLengthMm", "tarsusLengthMm", "habitat", "trophicNiche", "traitsInferred"],
    "mammals": COMMON + ["dietMain", "diet"],
    "frogs": COMMON,
    "sharks": COMMON,
    "turtles": COMMON,
    "octopuses": COMMON,
    "lizards-snakes": COMMON,
    "crocodilians": COMMON,
    "salamanders": COMMON,
    "caecilians": COMMON,
}
TRAIT_SOURCE = {"birds": "avonet", "mammals": "elton", "frogs": "amphibio"}


def download(key):
    rel, url = FILES[key]
    path = TRAITS_RAW / rel
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"  downloading {url}")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=300) as r:
            path.write_bytes(r.read())
        time.sleep(1)
    return path


def num(s, digits=2):
    """'8.8000000000000007' -> 8.8; 'NA', '' and junk -> None."""
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return None if v != v else round(v, digits)


def text(s):
    s = (s or "").strip()
    return None if s in ("", "NA") else s


# ---- birds: AVONET -------------------------------------------------------------------------------
AVONET_COLS = {
    "Beak.Length_Culmen": "beakLengthCulmenMm", "Beak.Length_Nares": "beakLengthNaresMm",
    "Beak.Width": "beakWidthMm", "Beak.Depth": "beakDepthMm", "Wing.Length": "wingLengthMm",
    "Tail.Length": "tailLengthMm", "Tarsus.Length": "tarsusLengthMm", "Mass": "massG",
}


def parse_avonet_rows(rows):
    """rows: iterable of lists, first is the header. Returns {scientific name: appearance fields}."""
    it = iter(rows)
    header = next(it)
    name_col = next(i for i, h in enumerate(header) if h in ("Species1", "Species2"))
    idx = {h: i for i, h in enumerate(header)}
    out = {}
    for r in it:
        if len(r) <= name_col or not r[name_col]:
            continue
        get = lambda c: r[idx[c]] if c in idx and idx[c] < len(r) else ""
        rec = {field: num(get(col)) for col, field in AVONET_COLS.items()}
        rec["habitat"] = text(get("Habitat"))
        rec["trophicNiche"] = text(get("Trophic.Niche"))
        # "Inference" says the numbers were estimated from relatives instead of measured on this species
        rec["traitsInferred"] = {"YES": True, "NO": False}.get(get("Inference").strip().upper())
        out[r[name_col].strip()] = rec
    return out


def load_avonet():
    path = download("avonet")
    first = parse_avonet_rows(sheet_rows(path, "AVONET1_BirdLife"))
    second = parse_avonet_rows(sheet_rows(path, "AVONET2_eBird"))
    return [first, second]  # BirdLife names first, then the eBird/Clements names


# ---- mammals: EltonTraits ------------------------------------------------------------------------
DIET_GROUPS = {
    "invertebrates": ["Diet-Inv"], "vertebrates": ["Diet-Vend", "Diet-Vect", "Diet-Vfish", "Diet-Vunk"],
    "carrion": ["Diet-Scav"], "fruit": ["Diet-Fruit"], "nectar": ["Diet-Nect"], "seeds": ["Diet-Seed"],
    "other plants": ["Diet-PlantO"],
}


def parse_elton_rows(rows):
    out = {}
    for r in rows:
        name = (r.get("Scientific") or "").strip()
        if not name:
            continue
        diet = {g: num(sum(num(r.get(c), 4) or 0 for c in cols), 1) for g, cols in DIET_GROUPS.items()}
        diet = {g: v for g, v in diet.items() if v}
        main = None
        if diet:
            top, share = max(diet.items(), key=lambda kv: (kv[1], kv[0]))
            main = top if share >= 50 else "mixed"
        out[name] = {"massG": num(r.get("BodyMass-Value")), "dietMain": main, "diet": diet or None}
    return out


def load_elton():
    with open(download("elton"), encoding="utf-8", errors="replace", newline="") as f:
        return [parse_elton_rows(csv.DictReader(f, delimiter="\t"))]


# ---- frogs: AmphiBIO -----------------------------------------------------------------------------
def parse_amphibio_rows(rows):
    out = {}
    for r in rows:
        name = (r.get("Species") or "").strip()
        size, mass = num(r.get("Body_size_mm")), num(r.get("Body_mass_g"))
        if name and (size or mass):
            out[name] = {"lengthCm": round(size / 10, 2) if size else None, "massG": mass}
    return out


def load_amphibio():
    z = zipfile.ZipFile(download("amphibio"))
    with z.open("AmphiBIO_v1.csv") as f:
        lines = f.read().decode("utf-8", errors="replace").splitlines()
    return [parse_amphibio_rows(csv.DictReader(lines))]


LOADERS = {"birds": load_avonet, "mammals": load_elton, "frogs": load_amphibio}


# ---- Wikidata properties -------------------------------------------------------------------------
def fetch_wikidata_traits(qids, get_json, batch=300):
    """{qid: {"massG", "lengthCm", "colors"}} from P2067 / P2043 / P462 (SI-normalised values)."""
    raw = {}
    for i in range(0, len(qids), batch):
        vals = " ".join("wd:" + q for q in qids[i:i + batch])
        query = f"""
        SELECT ?item ?mass ?length ?colorLabel WHERE {{
          VALUES ?item {{ {vals} }}
          OPTIONAL {{ ?item p:P2067/psn:P2067/wikibase:quantityAmount ?mass . }}
          OPTIONAL {{ ?item p:P2043/psn:P2043/wikibase:quantityAmount ?length . }}
          OPTIONAL {{ ?item wdt:P462 ?color . ?color rdfs:label ?colorLabel . FILTER(LANG(?colorLabel) = "en") }}
        }}"""
        d = get_json("https://query.wikidata.org/sparql",
                     data=urllib.parse.urlencode({"query": query, "format": "json"}).encode())
        for b in d["results"]["bindings"]:
            q = b["item"]["value"].rsplit("/", 1)[-1]
            rec = raw.setdefault(q, {"mass": set(), "length": set(), "colors": set()})
            if "mass" in b:
                rec["mass"].add(float(b["mass"]["value"]))
            if "length" in b:
                rec["length"].add(float(b["length"]["value"]))
            if "colorLabel" in b:
                rec["colors"].add(b["colorLabel"]["value"].lower())
        print(f"  wikidata traits {min(i + batch, len(qids))}/{len(qids)}")
        time.sleep(1.5)
    return {q: wikidata_fields(r) for q, r in raw.items()}


def wikidata_fields(r):
    """Median of the values on the item. kg -> g, m -> cm; absurd zeros are dropped."""
    mass = [v for v in r["mass"] if v > 0]
    length = [v for v in r["length"] if v > 0]
    return {"massG": round(statistics.median(mass) * 1000, 2) if mass else None,
            "lengthCm": round(statistics.median(length) * 100, 2) if length else None,
            "colors": sorted(r["colors"]) or None}


# ---- combine -------------------------------------------------------------------------------------
def build_appearance(group, dataset_rec, wd_rec):
    """Dataset values win; Wikidata only fills gaps. Returns (appearance, sources) with fieldSources."""
    app = {f: None for f in FIELDS[group]}
    src = {}
    for f, v in (dataset_rec or {}).items():
        if f in app and v is not None:
            app[f] = v
            src[f] = TRAIT_SOURCE[group]
    for f, v in (wd_rec or {}).items():
        if f in app and v is not None and app[f] is None:
            app[f] = v
            src[f] = "wikidata"
    if src:
        app["fieldSources"] = dict(sorted(src.items()))
    return app, sorted(set(src.values()))


def has_data(app):
    return bool(app and app.get("fieldSources"))


# ---- looksNote templates -------------------------------------------------------------------------
NOTE_SOURCE = "templated from the numeric traits in `appearance` (no text copied from any source)"


def _cm(mm):
    return f"{mm / 10:.1f} cm"


def _size_phrase(value, steps):
    for limit, word in steps:
        if value < limit:
            return word
    return steps[-1][1]


def _mass_text(g):
    return f"{g:.0f} g" if g < 1000 else f"{g / 1000:.1f} kg" if g < 100000 else f"{g / 1000:.0f} kg"


def _length_text(cm):
    return f"{cm:.1f} cm" if cm < 100 else f"{cm / 100:.1f} m"


BIRD_SIZES = [(15, "Tiny"), (60, "Small"), (400, "Medium-sized"), (3000, "Large"), (1e9, "Very large")]
MAMMAL_SIZES = [(30, "Tiny"), (1000, "Small"), (30000, "Medium-sized"), (500000, "Large"), (1e12, "Very large")]
FROG_SIZES = [(2, "Tiny"), (4.5, "Small"), (9, "Medium-sized"), (1e9, "Large")]
SHARK_SIZES = [(50, "Small"), (150, "Medium-sized"), (300, "Large"), (1e9, "Very large")]
TURTLE_SIZES = [(15, "Small"), (35, "Medium-sized"), (80, "Large"), (1e9, "Very large")]


def bird_proportions(a):
    """Words for tail and beak shape, from ratios to wing length. Missing numbers give no word."""
    wing, tail = a.get("wingLengthMm"), a.get("tailLengthMm")
    beak, depth = a.get("beakLengthCulmenMm"), a.get("beakDepthMm")
    tail_word = beak_len = beak_shape = None
    if wing and tail:
        r = tail / wing
        tail_word = "long-tailed" if r >= 1.0 else "short-tailed" if r <= 0.55 else None
    if wing and beak:
        r = beak / wing
        beak_len = "long" if r >= 0.30 else "short" if r <= 0.12 else None
    if beak and depth:
        r = depth / beak
        beak_shape = "deep" if r >= 0.55 else "slender" if r <= 0.28 else None
    return tail_word, beak_len, beak_shape


def looks_note(group, a):
    """One sentence built only from numbers in `a`. None when there is nothing to say."""
    parts = None
    colors = a.get("colors")
    colour_text = f" Wikidata lists its colour as {', '.join(colors)}." if colors else ""
    if group == "birds":
        mass = a.get("massG")
        tail_word, beak_len, beak_shape = bird_proportions(a)
        size = _size_phrase(mass, BIRD_SIZES) if mass else None
        beak_words = " ".join(w for w in (beak_len, beak_shape) if w)
        lead = ", ".join(w for w in (size, tail_word) if w)
        if not (lead or beak_words):
            return None
        s = (lead + " bird") if lead else "Bird"
        if beak_words:
            s += f" with a {beak_words} beak"
            if a.get("beakLengthCulmenMm"):
                s += f" (about {_cm(a['beakLengthCulmenMm'])})"
        if mass:
            s += f", about {_mass_text(mass)}"
        if a.get("trophicNiche"):
            s += f"; trophic niche: {a['trophicNiche'].lower()}"
        s = s[0].upper() + s[1:]
        return s + "." + colour_text
    if group == "mammals":
        mass = a.get("massG")
        if not (mass or a.get("dietMain")):
            return None
        s = (f"{_size_phrase(mass, MAMMAL_SIZES)} mammal" if mass else "Mammal")
        if mass:
            s += f", about {_mass_text(mass)}"
        d = a.get("dietMain")
        if d:
            s += "; diet is mixed" if d == "mixed" else f"; eats mostly {d}"
        return s + "." + colour_text
    kinds = {"frogs": ("frog", FROG_SIZES), "sharks": ("shark or ray", SHARK_SIZES), "turtles": ("turtle", TURTLE_SIZES)}
    if group not in kinds:  # no size scale agreed for the group: state the numbers, no size word
        values = []
        if a.get("lengthCm"):
            values.append(f"reported length {_length_text(a['lengthCm'])}")
        if a.get("massG"):
            values.append(f"reported mass {_mass_text(a['massG'])}")
        if colors:
            values.append("recorded colour " + ", ".join(colors))
        return (", ".join(values).capitalize() + ".") if values else None
    kind = kinds[group]
    length, mass = a.get("lengthCm"), a.get("massG")
    if not (length or mass):
        return ("Colour per Wikidata: " + ", ".join(colors) + ".") if colors else None
    s = (f"{_size_phrase(length, kind[1])} {kind[0]}" if length else kind[0].capitalize())
    bits = []
    if length:
        bits.append(f"about {_length_text(length)} long")
    if mass:
        bits.append(f"about {_mass_text(mass)}")
    return s + ", " + ", ".join(bits) + "." + colour_text
