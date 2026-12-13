# Octopus species library

Browse the Octopuses tab in the downloaded [offline gallery](../gallery.html). It searches all 376 checklist species by English name, scientific name, family and linked synonyms. The [checklist](data/checklist.csv) includes 15 families and 62 genera. [names.csv](data/names.csv) has names in 80 languages, including English labels for 183 species.

The checklist follows GBIF Backbone Taxonomy, order Octopoda (key 459). Thirty-two records marked fossil-only by the library's filter are in [fossils.json](data/fossils.json). The main checklist can include species whose fossil status is unknown. Thirteen species carry `gbifOnly: true`: GBIF is the only source that knows the name (no Wikidata item, no IUCN assessment). Leave them out for a conservative list of 363. [species.json](data/species.json) includes names, identifiers, synonyms, and source fields. Its appearance coverage is sparse: only two species have sourced colour data. The SVGs use a shared stylized outline.

[worms_names.csv](data/worms_names.csv) contains the species-rank names from the World Register of Marine Species dataset on GBIF, with their status, AphiaID and accepted name where available. Exact name matches link records to the library. Blank library IDs indicate unresolved matches or differences between the checklists. An AphiaID can be opened at `https://www.marinespecies.org/aphia.php?p=taxdetails&id=APHIA_ID`.

From the repository root, run `python build.py octopuses`, `python render_svg.py octopuses` and `python render_svg.py gallery`. Pass `--refresh` to the first command to download current source data.

Sources: [GBIF Backbone Taxonomy](https://doi.org/10.15468/39omei), [WoRMS Editorial Board via GBIF](https://www.gbif.org/dataset/2d59e5db-57ad-41ff-97d6-11f5fb264527), and [Wikidata](https://www.wikidata.org/). Retain original dataset attribution when reusing the records.
