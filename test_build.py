"""Unit tests (standard library): trait parsing, the looksNote templates, SVG determinism and size.

    python -m unittest test_build -v
"""
import io
import unittest
import zipfile

import render_svg
import traits
from xlsx_min import sheet_rows


def tiny_xlsx():
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns}><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<sst {ns}><si><t>Species1</t></si><si><t>Parus major</t></si></sst>')
        z.writestr("xl/worksheets/sheet1.xml",
                   f'<worksheet {ns}><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1"><v>5</v></c></row>'
                   '<row r="2"><c r="A2" t="s"><v>1</v></c><c r="B2"><v>1.5</v></c></row></sheetData></worksheet>')
    return buf


class XlsxTest(unittest.TestCase):
    def test_rows_with_gaps(self):
        rows = list(sheet_rows(tiny_xlsx(), "S"))
        self.assertEqual(rows[0], ["Species1", "", "5"])
        self.assertEqual(rows[1], ["Parus major", "1.5"])


class ParsingTest(unittest.TestCase):
    def test_num_and_text(self):
        self.assertEqual(traits.num("8.8000000000000007"), 8.8)
        self.assertIsNone(traits.num("NA"))
        self.assertIsNone(traits.num(""))
        self.assertIsNone(traits.text("NA"))
        self.assertEqual(traits.text(" Forest "), "Forest")

    def test_avonet(self):
        header = ["Species1", "Beak.Length_Culmen", "Beak.Width", "Beak.Depth", "Wing.Length", "Tail.Length",
                  "Tarsus.Length", "Mass", "Habitat", "Trophic.Niche", "Inference"]
        rows = [header, ["Parus major", "10.2", "NA", "6", "74", "58", "19.5", "17.5", "Woodland", "Invertivore", "NO"]]
        out = traits.parse_avonet_rows(rows)["Parus major"]
        self.assertEqual(out["beakLengthCulmenMm"], 10.2)
        self.assertIsNone(out["beakWidthMm"])
        self.assertEqual(out["massG"], 17.5)
        self.assertEqual(out["trophicNiche"], "Invertivore")
        self.assertIs(out["traitsInferred"], False)

    def test_elton_diet(self):
        row = {"Scientific": "Mus musculus", "Diet-Inv": "30", "Diet-Vend": "0", "Diet-Vect": "0", "Diet-Vfish": "0",
               "Diet-Vunk": "0", "Diet-Scav": "0", "Diet-Fruit": "0", "Diet-Nect": "0", "Diet-Seed": "70",
               "Diet-PlantO": "0", "BodyMass-Value": "19.5"}
        out = traits.parse_elton_rows([row])["Mus musculus"]
        self.assertEqual(out["dietMain"], "seeds")
        self.assertEqual(out["massG"], 19.5)
        row.update({"Diet-Inv": "40", "Diet-Seed": "40", "Diet-Fruit": "20"})
        self.assertEqual(traits.parse_elton_rows([row])["Mus musculus"]["dietMain"], "mixed")

    def test_amphibio(self):
        out = traits.parse_amphibio_rows([{"Species": "Rana temporaria", "Body_size_mm": "90", "Body_mass_g": "NA"},
                                          {"Species": "Nothing known", "Body_size_mm": "NA", "Body_mass_g": "NA"}])
        self.assertEqual(out, {"Rana temporaria": {"lengthCm": 9.0, "massG": None}})

    def test_wikidata_units(self):
        out = traits.wikidata_fields({"mass": {0.5, 0.7}, "length": {0.25}, "colors": {"green"}})
        self.assertEqual(out, {"massG": 600.0, "lengthCm": 25.0, "colors": ["green"]})

    def test_dataset_wins_and_wikidata_fills(self):
        app, sources = traits.build_appearance("frogs", {"lengthCm": 4.0, "massG": None},
                                               {"lengthCm": 9.0, "massG": 12.0, "colors": None})
        self.assertEqual((app["lengthCm"], app["massG"]), (4.0, 12.0))
        self.assertEqual(app["fieldSources"], {"lengthCm": "amphibio", "massG": "wikidata"})
        self.assertEqual(sources, ["amphibio", "wikidata"])

    def test_unknown_stays_null(self):
        app, sources = traits.build_appearance("birds", None, None)
        self.assertTrue(all(v is None for v in app.values()))
        self.assertEqual(sources, [])
        self.assertFalse(traits.has_data(app))


BIRD = {"massG": 12, "wingLengthMm": 60, "tailLengthMm": 70, "beakLengthCulmenMm": 12, "beakDepthMm": 8,
        "trophicNiche": "Invertivore"}


class TemplateTest(unittest.TestCase):
    def test_bird(self):
        self.assertEqual(traits.looks_note("birds", BIRD),
                         "Tiny, long-tailed bird with a deep beak (about 1.2 cm), about 12 g; trophic niche: invertivore.")

    def test_bird_empty_is_none(self):
        self.assertIsNone(traits.looks_note("birds", {}))

    def test_only_numbers_given_are_used(self):
        note = traits.looks_note("birds", {"massG": 300})
        self.assertEqual(note, "Medium-sized bird, about 300 g.")

    def test_mammal_frog_shark_turtle(self):
        self.assertEqual(traits.looks_note("mammals", {"massG": 20, "dietMain": "seeds"}),
                         "Tiny mammal, about 20 g; eats mostly seeds.")
        self.assertEqual(traits.looks_note("frogs", {"lengthCm": 3.0, "massG": None}),
                         "Small frog, about 3.0 cm long.")
        self.assertEqual(traits.looks_note("sharks", {"lengthCm": 400}), "Very large shark or ray, about 4.0 m long.")
        self.assertEqual(traits.looks_note("turtles", {"colors": ["green"]}), "Colour per Wikidata: green.")

    def test_deterministic(self):
        self.assertEqual(traits.looks_note("birds", BIRD), traits.looks_note("birds", dict(BIRD)))


def rec(group, family, **app):
    full = {f: None for f in traits.FIELDS[group]}
    full.update(app)
    return {"scientificName": "Genus species", "en": "Example <b>", "taxonomy": {"family": family, "order": "Orderidae"},
            "appearance": full}


SAMPLES = {
    "octopuses": rec("octopuses", "Octopodidae"),
    "birds": rec("birds", "Paridae", **BIRD),
    "frogs": rec("frogs", "Hylidae", lengthCm=4.0),
    "mammals": rec("mammals", "Muridae", massG=20),
    "sharks": rec("sharks", "Carcharhinidae", lengthCm=250),
    "turtles": rec("turtles", "Testudinidae", lengthCm=40),
}


class SvgTest(unittest.TestCase):
    def test_deterministic_and_small(self):
        for group, r in SAMPLES.items():
            a, b = render_svg.render(group, r), render_svg.render(group, dict(r))
            self.assertEqual(a, b, group)
            self.assertLess(len(a.encode("utf-8")), render_svg.MAX_BYTES, group)
            self.assertIn("Stylized", a)
            self.assertTrue(a.startswith("<svg") and a.rstrip().endswith("</svg>"))

    def test_title_is_escaped(self):
        self.assertIn("Example &lt;b&gt;", render_svg.render("frogs", SAMPLES["frogs"]))

    def test_traits_change_the_shape(self):
        long_tail = dict(BIRD, tailLengthMm=120)
        self.assertNotEqual(render_svg.render("birds", SAMPLES["birds"]),
                            render_svg.render("birds", rec("birds", "Paridae", **long_tail)))
        self.assertNotEqual(render_svg.render("sharks", SAMPLES["sharks"]),
                            render_svg.render("sharks", rec("sharks", "Carcharhinidae", lengthCm=60)))

    def test_missing_traits_are_declared(self):
        svg = render_svg.render("birds", rec("birds", "Paridae"))
        self.assertIn("Default proportions used for", svg)

    def test_wikidata_colour_wins_else_family_palette(self):
        green = rec("frogs", "Hylidae", colors=["green"])
        self.assertIn("#4f9a4a", render_svg.render("frogs", green))
        self.assertEqual(render_svg.palette(rec("frogs", "Hylidae"))[:3], render_svg.palette(rec("frogs", "Hylidae"))[:3])
        self.assertNotEqual(render_svg.palette(rec("frogs", "Hylidae"))[0], render_svg.palette(rec("frogs", "Bufonidae"))[0])


class EveryGroupIsWired(unittest.TestCase):
    """A group added to build.ANIMALS must also have trait fields, a note template and a drawing."""

    def test_each_group_has_fields_note_and_portrait(self):
        import xml.dom.minidom
        import build
        for group in build.ANIMALS:
            with self.subTest(group=group):
                self.assertIn(group, traits.FIELDS)
                self.assertIn(group, render_svg.GROUPS)
                svg = render_svg.render(group, rec(group, "Testidae"))
                xml.dom.minidom.parseString(svg)
                self.assertLess(len(svg.encode("utf-8")), render_svg.MAX_BYTES)
                self.assertIsNone(traits.looks_note(group, {}))

    def test_groups_without_a_size_scale_state_numbers_only(self):
        self.assertEqual(traits.looks_note("crocodilians", {"lengthCm": 420}), "Reported length 4.2 m.")

    def test_english_name_is_the_one_sources_use_most(self):
        import build
        self.assertEqual(build.most_used(["Bastard Sea Turtle", "Olive Ridley", "olive ridley", "Pacific Ridley"]), "Olive Ridley")
        self.assertEqual(build.most_used(["Pond Slider", "Slider"]), "Pond Slider")
        self.assertIsNone(build.most_used([]))

    def test_snake_families_get_the_legless_outline(self):
        snake = render_svg.render("lizards-snakes", rec("lizards-snakes", "Elapidae"))
        lizard = render_svg.render("lizards-snakes", rec("lizards-snakes", "Varanidae"))
        self.assertIn("legless form", snake)
        self.assertIn("four-legged form", lizard)


if __name__ == "__main__":
    unittest.main()
