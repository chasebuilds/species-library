# species-library

A checklist of every living species in ten animal groups: 44,166 species, each with its scientific name,
family, IUCN status, old names, common names in every language Wikidata has, and a small portrait drawn
by code. One folder per group. Plain JSON and CSV, no database, no installs.

<!-- table: python build.py table -->
| Group | Folder | Living species | Known only from GBIF | Fossil names set aside | Families | Languages | Built |
|---|---|---:|---:|---:|---:|---:|---|
| Octopuses (order Octopoda) | [`octopuses/`](octopuses/) | 376 | 13 | 32 | 15 | 80 | 2026-12-13 |
| Frogs and toads (order Anura) | [`frogs/`](frogs/) | 7,659 | 130 | 130 | 57 | 178 | 2026-12-13 |
| Birds (class Aves) | [`birds/`](birds/) | 12,616 | 969 | 1,884 | 251 | 370 | 2026-12-13 |
| Mammals (class Mammalia) | [`mammals/`](mammals/) | 8,163 | 1,230 | 12,806 | 214 | 410 | 2026-12-13 |
| Sharks, rays and skates (class Elasmobranchii) | [`sharks/`](sharks/) | 1,588 | 227 | 1,862 | 75 | 164 | 2026-12-13 |
| Turtles, tortoises and terrapins (order Testudines) | [`turtles/`](turtles/) | 474 | 89 | 660 | 14 | 150 | 2026-12-13 |
| Lizards and snakes (Squamata) | [`lizards-snakes/`](lizards-snakes/) | 12,244 | 560 | 453 | 73 | 245 | 2026-12-13 |
| Crocodiles, alligators and gharials (Crocodylia) | [`crocodilians/`](crocodilians/) | 36 | 6 | 201 | 3 | 130 | 2026-12-13 |
| Salamanders and newts (order Caudata) | [`salamanders/`](salamanders/) | 795 | 6 | 117 | 9 | 128 | 2026-12-13 |
| Caecilians (order Gymnophiona) | [`caecilians/`](caecilians/) | 215 | 2 | 19 | 11 | 39 | 2026-12-13 |
<!-- /table -->

Each group folder has its own README with what was checked and what is still wrong.

## Look at it

Download [gallery.html](gallery.html) and open it. It is one offline file: a tab per group, search by name
or family, and a few hundred portraits per group (every octopus). The full set of portraits is in each
group's `svg/` folder, one file per species.

The portraits are stylized. Birds are drawn from real beak, wing, tail and leg measurements where AVONET
has them; other groups use body size where a source gives one, and a shared outline otherwise. Each SVG
says in its `<desc>` which proportions are defaults. Colour comes from Wikidata when it lists one, else
from a palette picked from the family name, so colour alone says nothing about the real animal.

## Read this before you count species

The species list is the GBIF Backbone Taxonomy, and GBIF accepts names that specialist lists reject:
unflagged fossils, names nobody has used in a century, and species named in papers other taxonomists do
not follow. So each record carries a flag:

- `gbifOnly: true` means GBIF is the only source that knows the name. There is no Wikidata item and no
  IUCN assessment. Some of these are real, newly described species. Many are not living species at all.
- For a conservative list, drop them. Turtles go from 474 to 385, in line with the roughly 360 to 385
  that turtle specialists recognise. Lizards and snakes go from 12,244 to 11,684 against about 11,800 in
  The Reptile Database.
- Fossil-only species are kept out of the main list, in `fossils.json`. A species GBIF marks extinct
  stays in the main list when it has any IUCN assessment, because GBIF also puts that mark on living
  species that have a fossil record (the shortfin mako is one).
- Recently extinct species (IUCN status EX or EW) stay in the main list with `extinctionStatus` set. The
  dodo is in `birds/`.

## Files in each group folder

| File | What it is |
|---|---|
| `data/species.json` | One record per living species (full data, see below). |
| `data/checklist.csv` | The same species as a flat table: name, family, genus, IUCN status, IDs, language count, `gbifOnly`. |
| `data/names.csv` | One row per species per language: `id, scientificName, lang, name`. |
| `data/fossils.json` | Fossil-only species, kept out of the main list. |
| `data/stats.json` | Counts: species, families, languages, IUCN breakdown, biggest families. |
| `svg/<id>.svg` | One stylized portrait per species, under 4 KB each. |
| `README.md` | What was checked for this group, and its known gaps. |
| `raw/` | Cached API downloads (local only, not in the repo; `--refresh` recreates them). |

`octopuses/data/worms_names.csv` also links each octopus to the World Register of Marine Species.

## A record

```json
{
 "id": "Haliaeetus_leucocephalus",
 "scientificName": "Haliaeetus leucocephalus",
 "authority": "(Linnaeus, 1766)",
 "en": "bald eagle",
 "taxonomy": {"order": "Accipitriformes", "family": "Accipitridae", "genus": "Haliaeetus"},
 "iucnStatus": "LC",
 "extinctionStatus": null,
 "ids": {"gbif": 2480446, "wikidata": "Q127216", "inaturalist": "5305", "iucn": "22695144", "ncbi": "52644", "eol": "45511401", "...": "..."},
 "gbifOnly": false,
 "synonyms": ["Falco leucocephalus"],
 "names": {"de": "Weißkopfseeadler", "fr": "pygargue à tête blanche", "ja": "ハクトウワシ", "...": "..."},
 "appearance": {"massG": 4700.58, "beakLengthCulmenMm": 76.0, "wingLengthMm": 601.8, "tailLengthMm": 294.0, "...": "..."},
 "sources": ["avonet"],
 "looksNote": "Very large, short-tailed bird, about 4.7 kg; trophic niche: omnivore.",
 "sticker": null
}
```

- `id` is the scientific name with `_`. It is also the portrait's file name.
- `names` uses Wikidata language codes (`en`, `zh-hans`, `pt-br`, ...). A label that is only the
  scientific name, an old scientific name, or a misspelling of one is thrown out, so `names` holds real
  common names.
- `en` is the label of the Wikidata item filed under the accepted name; failing that, the English name
  GBIF's sources use most often; failing that, a label from an item filed under an old name. When no
  GBIF source uses the Wikidata label and three or more agree on another name, GBIF's wins.
- `iucnStatus`: LC, NT, VU, EN, CR, EW, EX, DD, NE, or null when no source has one. It comes from
  Wikidata. Where Wikidata has none it is the value GBIF lists most often, and GBIF mixes national red
  lists with the global one, so treat those as a hint.
- `taxonomy.order` is null wherever GBIF gives none: every crocodilian, lizard, snake and turtle, and a
  few records in other groups.
- `appearance` holds numbers from open trait tables, with `fieldSources` naming the source of each one.
  `looksNote` is one sentence built only from those numbers. No text is copied from any source.
- `sticker` stays null until a real illustration exists.

## More in this repo

- [Kentucky frog atlas](frogs/kentucky-atlas/README.md): an offline county and month explorer and a
  SQLite database. [Open the atlas](frogs/kentucky-atlas/index.html) after downloading.
- [Kentucky butterfly and moth flight calendar](butterflies-moths/kentucky-calendar/README.md): adult
  sightings by county and month.
- [American bullfrog food web](frogs/bullfrog-food-web/README.md): cited feeding records in both
  directions. Machine-extracted; check a record against its paper before you rely on it.

## Build a group

```
python build.py frogs            # uses the cached downloads in frogs/raw/
python build.py frogs --refresh  # download everything again
python render_svg.py frogs       # portraits into frogs/svg/
python render_svg.py gallery     # gallery.html
python build.py table            # the table at the top of this file
python -m unittest test_build    # 22 tests
```

Standard library only. A fresh build takes a few minutes for a small group and over an hour for birds
or mammals (one GBIF request per species for old names, then Wikidata in batches).

To add a group, add it in four places: `ANIMALS` in `build.py` (folder name and the group's GBIF backbone
key, from `https://api.gbif.org/v1/species/match?name=<Group>`), `FIELDS` in `traits.py`, a drawing in
`render_svg.py`, and a tab name in `gallery_template.html`. A test fails if one is missing.

## Where the data comes from

- **Species list:** [GBIF Backbone Taxonomy](https://www.gbif.org/dataset/d7dddbf4-2cf0-4f39-9b2a-bb099caae36c).
  Accepted species only. Hybrids and placeholders such as "Bufo spec" are dropped.
- **Names, IDs, IUCN status:** [Wikidata](https://www.wikidata.org/) (CC0), matched on GBIF ID and on
  scientific name, old names included. Wikidata often keeps the well-known item under an older name (the
  bullfrog's main item is filed as *Rana catesbeiana*). An item found through an old name can fill in
  missing languages, but it cannot make a species extinct: GBIF lists the extinct *Cylindraspis indica*
  as an old name of the living Aldabra giant tortoise.
- **Measurements:** AVONET for birds, EltonTraits for mammals, AmphiBIO for frogs, and Wikidata's mass,
  length and colour for every group.

## Known gaps

- Names come from Wikidata volunteers. Most are right; some are rare or regional, and capital letters
  are not consistent ("bald eagle", "Emperor Penguin"). A few languages are mostly bot-made: Navajo
  (`nv`) and Egyptian Arabic (`arz`) often hold a generic word, not a real local name.
- A fossil that has a Wikidata item and that GBIF does not mark extinct stays in the main list and is
  not caught by `gbifOnly`. The group READMEs name the ones found so far.
- Taxonomy follows GBIF, which lags behind the specialist lists (Amphibian Species of the World, the
  IOC World Bird List, the Mammal Diversity Database, The Reptile Database).
- Outside birds, mammals and frogs, almost no species has measured traits, so those portraits use the
  shared outline.
- IUCN status is whatever Wikidata or GBIF holds, not a fresh copy of the Red List.
- GBIF's search could not reach a few dozen accepted names that sit under families it calls doubtful
  (36 of 21,100 mammal names, 12 of 14,641 bird names). The ones traced are fossils.
- A living species that GBIF marks extinct and that has no status in any source lands in `fossils.json`.
  Two rays are known cases (`sharks/README.md`).

## License and credit

Code and this compilation: MIT. Keep the credit lines when you reuse the data:

- GBIF Secretariat. GBIF Backbone Taxonomy. https://doi.org/10.15468/39omei (CC BY 4.0)
- Wikidata (CC0)
- AVONET: Tobias et al. 2022, Ecology Letters. https://doi.org/10.6084/m9.figshare.16586228.v7 (CC BY 4.0)
- EltonTraits 1.0: Wilman et al. 2014, Ecology. https://doi.org/10.6084/m9.figshare.3559887.v1 (CC0)
- AmphiBIO v1: Oliveira et al. 2017, Scientific Data. https://doi.org/10.6084/m9.figshare.4644424.v5 (CC BY 4.0)
- World Register of Marine Species, through GBIF (octopus name links)
