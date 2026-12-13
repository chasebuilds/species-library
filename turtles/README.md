# Turtle species library

Browse the Turtles tab in the downloaded [offline gallery](../gallery.html). It searches the checklist by English name, scientific name and family. The [checklist](data/checklist.csv) holds 474 species in 14 families and 106 genera. [names.csv](data/names.csv) has names in 150 languages, including English names for 379 species.

The checklist follows the GBIF Backbone Taxonomy, taxon 11418114 (turtles, tortoises and terrapins, order Testudines). 660 records marked fossil-only by the library's filter are set aside in [fossils.json](data/fossils.json). [species.json](data/species.json) has names, identifiers, synonyms and source fields. 384 species have a Wikidata item and 354 have an iNaturalist ID. 293 have an IUCN Red List status; 181 have none. Counts by status: CR 70, VU 59, LC 57, EN 47, NT 40, DD 10, EX 6, NE 4. Appearance coverage is empty: no species has mass, length or colour data, so the SVGs use a shared stylized outline with default proportions.

`taxonomy.order` is null for every record because GBIF gives turtles no order.

IUCN status prefers a Wikidata item (the one filed under the accepted name first), then GBIF. Where only GBIF has a status, the value is the one GBIF lists most often, which can be a national listing rather than the global IUCN one: `Chelonoidis carbonarius` (red-footed tortoise) shows CR this way, so check it before relying on it. English names prefer that same Wikidata item, then the name GBIF's sources use most often. A label that is a Latin name with author and year, or a Latin name in another genus, no longer counts as a common name. Placeholder names of the form "Genus spec" are dropped.

## The count is higher than published lists, and the gbifOnly flag

The checklist has 474 species. The Turtle Taxonomy Working Group lists roughly 360 living species. The gap comes from GBIF, which accepts names that specialist lists reject or that are not living turtles. This library keeps them but marks them.

Each record has a boolean `gbifOnly` in `species.json` (and a `gbifOnly` column in `checklist.csv`, set to `yes`). It is true when the species has no Wikidata item and no IUCN status. `stats.json` reports `gbif_only`: 89 of the 474 species.

**For a conservative list, take the species minus `gbifOnly`.** That leaves 385 species, near the 360 to 385 that specialist lists give. It is a filter, not a verdict: some real species may be flagged and some non-species may pass.

What sits in the `gbifOnly` bucket (examples read from the files; GBIF reported a sample of these names as ACCEPTED when checked against `api.gbif.org/v1/species/<id>`):

- **Disputed names from one author.** 53 of the 89 carry the authority Hoser (2013 to 2021), for example `Cuora oxyslopp`, `Pelomedusa darrenkeilleri` and `Kinixys varians`. Specialist lists do not recognise them. A 54th Hoser name, `Macrochelys maxhoseri`, has a Wikidata item and is not flagged.
- **Fossil species the filter missed.** Examples: `Allaeochelys libyca`, `Allaeochelys liliae`, `Allaeochelys parayrei`, `Ctenochelys tennuitesta`, `Chrysemys corniculata`, `Batagar affinis`.
- **Old synonyms listed as species.** Examples: `Thalassochelys caouana`, `Testudo coriacea`, `Testudo terrestris`, `Euchelys macropus`, `Kachuga punctata`, `Chinemys nigricans`.
- **Recent splits some lists reject.** `Elseya nabire` and `Elseya papua` are flagged. They are 2 of 13 records with the authority Joseph-Ouni; the other 11, such as `Chelodina gunaleni`, have a Wikidata item and are not flagged.

**Not flagged but probably not living turtles.** Having a Wikidata item lets some fossil or extinct names through: `Lomalatachelys nuequina`, `Macrochelys suwanniensis`, `Podocnemis tatacoensis`, `Mesoclemmys jurutiensis`, `Caretta patriciae`, `Mauremys oshiroi` and `Chelonoidis marcanoi` all have a Wikidata item, no IUCN status and no `gbifOnly` flag. `Testudo pusilla` (an old synonym) is also unflagged. The conservative list still contains these.

## Other known gaps

- **Extinct species.** `stats.json` counts 6 species with IUCN status EX, and each carries `extinctionStatus: extinct`: `Pelusios seychellensis`, `Chelonoidis abingdonii`, `Cylindraspis inepta`, `Cylindraspis peltastes`, `Cylindraspis triserrata` and `Cylindraspis vosmaeri`. `Aldabrachelys gigantea` (VU) and `Chelonoidis niger` (VU) are no longer marked extinct.
- **English names.** `Chelonoidis abingdonii` is now "Pinta Giant Tortoise" (EX) and `Chelonoidis guntheri` is "Sierra Negra Giant Tortoise" (CR). `Trachemys scripta` is "Pond Slider", and the red-eared slider (subspecies `T. s. elegans`) has no species-level record. The eastern box turtle appears only as `Terrapene carolina`, "common box turtle". 95 species have no English name, and capitalisation varies between names ("Green Turtle", "leatherback sea turtle", "Alligator snapping turtle").
- **Famous fossils.** `Stupendemys geographicus` is in `fossils.json`. `Archelon ischyros` (family Protostegidae) and `Meiolania platyceps` (family Meiolaniidae) are in neither file: GBIF gives them no order, so they sit outside the GBIF Testudines key the build reads.
- **Well-known species present** with family and IUCN status: green turtle, leatherback, loggerhead, hawksbill, Kemp's ridley, olive ridley and flatback sea turtles, common and alligator snapping turtles, pond slider, painted turtle, desert tortoise (`Gopherus agassizii`), African spurred tortoise, Chinese softshell turtle, radiated tortoise, Hermann's tortoise, leopard tortoise, spiny softshell turtle, Aldabra giant tortoise (VU) and Galapagos tortoise (VU). The alligator snapping turtle is EN.
- **Integrity checks.** No duplicate `id` or GBIF values, no empty families, no overlap between the living list and `fossils.json`, and no local paths or user names in any data file.

## Rebuild

From the repository root, run `python build.py turtles` and `python render_svg.py turtles`. Pass `--refresh` to the first command to download current source data. `render_svg.py turtles` writes one small portrait per species into `svg/`.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei) for the species list and [Wikidata](https://www.wikidata.org/) (CC0) for names and identifiers. Retain original dataset attribution when reusing the records.
