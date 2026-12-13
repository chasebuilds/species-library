# American bullfrog food web

[Browse the feeding records](interactions.csv). The first taxon is the consumer and the third is its food. Filtering the consumer column to `Lithobates catesbeianus` shows what the source reports the bullfrog eating. Filtering the food column to that name shows reported consumers of the bullfrog.

This snapshot contains 29 distinct citation-bearing rows across 26 consumer, relationship and food combinations. Some taxa are identified only to genus or a broader group. Each row retains GloBI's original relationship label, reference, and contributing dataset citation. Multiple citations for a pair do not measure feeding frequency.

All included rows come from Keck, Broadbent and Altermatt's machine-extracted dataset. These are literature leads. Check the linked study before using a row as evidence for a biological claim. [Source methodology](https://doi.org/10.1101/2025.01.24.634685) · [GloBI data and attribution](https://www.globalbioticinteractions.org/data)

Run `python build_web.py` from this folder to rebuild the CSV. The importer looks up the focal species in the existing frog library and queries GloBI in both directions, keeping explicitly cited feeding records.
