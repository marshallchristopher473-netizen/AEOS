"""Unit tests for build.py (stdlib unittest; the slide-layout tests skip without python-pptx).

Run from the repository root:
    python -m unittest discover -s study/mat-sped/tools -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402


class RenderWorkbookTests(unittest.TestCase):
    SRC = "\n".join([
        "Term: {{least restrictive environment}}",
        "<!-- ANSWER -->",
        "FAPE means a free appropriate public education.",
        "<!-- /ANSWER -->",
        "<!-- COMPLETED-ONLY -->",
        "Model tree goes here",
        "<!-- /COMPLETED-ONLY -->",
        "```mermaid",
        "flowchart TD",
        '  A{{"hexagon stays"}} --> B',
        "```",
    ])

    def test_completed_shows_answers(self):
        out, errors = build.render_workbook(self.SRC, blank=False)
        self.assertEqual(errors, [])
        self.assertIn("**least restrictive environment**", out)
        self.assertIn("> ✅ **Answer**", out)
        self.assertIn("> FAPE means a free appropriate public education.", out)
        self.assertIn("Model tree goes here", out)

    def test_blank_hides_answers(self):
        out, errors = build.render_workbook(self.SRC, blank=True)
        self.assertEqual(errors, [])
        self.assertNotIn("least restrictive environment", out)
        self.assertNotIn("FAPE means", out)
        self.assertNotIn("Model tree goes here", out)
        self.assertIn("✍️ Your answer:", out)
        self.assertIn("________", out)

    def test_code_fences_are_untouched(self):
        for blank in (True, False):
            out, _ = build.render_workbook(self.SRC, blank=blank)
            self.assertIn('A{{"hexagon stays"}} --> B', out)

    def test_unclosed_marker_is_an_error(self):
        _, errors = build.render_workbook("<!-- ANSWER -->\nno close", blank=True)
        self.assertTrue(any("never closed" in e for e in errors))

    def test_mismatched_close_is_an_error(self):
        _, errors = build.render_workbook("<!-- ANSWER -->\nx\n<!-- /COMPLETED-ONLY -->", blank=True)
        self.assertTrue(errors)

    def test_unclosed_fence_is_an_error(self):
        _, errors = build.render_workbook("```mermaid\nflowchart TD", blank=False)
        self.assertTrue(any("fence" in e for e in errors))


class SlideParserTests(unittest.TestCase):
    def test_parses_titles_bullets_and_notes(self):
        text = "---\nmarp: true\n---\n# Deck title\nSubtitle\n---\n# Slide two\n- point\n  - sub\nNotes: say this\n"
        slides, errors = build.parse_slides(text)
        self.assertEqual(errors, [])
        self.assertEqual([s.title for s in slides], ["Deck title", "Slide two"])
        self.assertEqual(slides[1].items, [(0, "point"), (1, "sub")])
        self.assertEqual(slides[1].notes, ["say this"])

    def test_missing_title_is_an_error(self):
        _, errors = build.parse_slides("just text\n")
        self.assertTrue(errors)


class CardTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _pack(self, tsv: str) -> build.Pack:
        (self.dir / "cards.tsv").write_text(tsv, encoding="utf-8")
        return build.Pack(self.dir, "t", "T", "D")

    def test_valid_cards(self):
        pack = self._pack("front\tback\ttags\nWhat is LRE?\tLeast restrictive environment\tlaw m01\n")
        cards = build.parse_cards(pack)
        self.assertEqual(pack.errors, [])
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].tags, ["law", "m01"])

    def test_wrong_column_count(self):
        pack = self._pack("Only one column\n")
        build.parse_cards(pack)
        self.assertTrue(any("3 tab-separated" in e for e in pack.errors))

    def test_duplicate_front(self):
        pack = self._pack("Q\tA\tt\nq\tB\tt\n")
        build.parse_cards(pack)
        self.assertTrue(any("duplicate" in e for e in pack.errors))

    def test_stable_ids_are_deterministic(self):
        self.assertEqual(build.stable_id("x"), build.stable_id("x"))
        self.assertNotEqual(build.stable_id("x"), build.stable_id("y"))


class LinkRebaseTests(unittest.TestCase):
    SRC_DIR = Path("/r/study/mat-sped/praxis-5355")
    OUT_DIR = Path("/r/study/mat-sped/generated/workbooks")

    def test_sibling_folder_link_is_rebased(self):
        out = build.rebase_links("See [gap](../system/05-gap.md#level-a).", self.SRC_DIR, self.OUT_DIR)
        self.assertEqual(out, "See [gap](../../system/05-gap.md#level-a).")

    def test_link_into_output_dir_becomes_bare_filename(self):
        out = build.rebase_links("[blank](../generated/workbooks/x--blank.md)", self.SRC_DIR, self.OUT_DIR)
        self.assertEqual(out, "[blank](x--blank.md)")

    def test_external_anchor_and_fenced_links_untouched(self):
        src = "\n".join(["[w](https://ets.org/a) [a](#top)", "```", "[c](../x.md)", "```", ""])
        self.assertEqual(build.rebase_links(src, self.SRC_DIR, self.OUT_DIR), src)

    def test_broken_links_reports_only_missing_targets(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "ok.md").write_text("x", encoding="utf-8")
            f = Path(d) / "doc.md"
            f.write_text("[ok](ok.md) [bad](nope.md) [web](https://a.b)\n", encoding="utf-8")
            self.assertEqual(build.broken_links(f), ["nope.md"])


class WorkbookPartsTests(unittest.TestCase):
    def _doc(self, letters):
        return "\n".join(f"## Part {c} — x" for c in letters)

    def test_all_parts_in_order_pass(self):
        self.assertEqual(build.check_workbook_parts(self._doc("ABCDEFGH")), [])

    def test_missing_parts_are_named(self):
        errs = build.check_workbook_parts(self._doc("AB"))
        self.assertTrue(errs and "C, D, E, F, G, H" in errs[0])

    def test_out_of_order_fails(self):
        self.assertTrue(build.check_workbook_parts(self._doc("ABDCEFGH")))


try:
    import pptx  # noqa: F401
    HAS_PPTX = True
except ImportError:  # optional dependency; the stdlib tests above still run
    HAS_PPTX = False


@unittest.skipUnless(HAS_PPTX, "python-pptx not installed")
class PptxLayoutTests(unittest.TestCase):
    """The default template is 4:3; slides are 16:9, so layouts must be repositioned."""

    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory()
        self._old_out = build.OUT
        build.OUT = Path(self._tmp.name)

    def tearDown(self):
        build.OUT = self._old_out
        self._tmp.cleanup()

    def _build(self):
        from pptx import Presentation
        pack = build.Pack(path=Path(self._tmp.name), slug="t", title="T", deck="D")
        slides = [
            build.Slide(title="Deck title", items=[(0, "Subtitle")]),
            build.Slide(title="Module 1"),                      # section divider
            build.Slide(title="Content", items=[(0, "Point")]),
        ]
        return Presentation(str(build.build_pptx(pack, slides))), Presentation

    def test_title_slide_spans_widescreen_width(self):
        from pptx.util import Inches
        prs, _ = self._build()
        title = prs.slides[0].shapes.title
        self.assertGreater(title.width, Inches(10))
        self.assertGreater(title.left + title.width / 2, Inches(6))   # roughly centred

    def test_section_slide_has_no_empty_body_placeholder(self):
        from pptx.util import Inches
        prs, _ = self._build()
        section = prs.slides[1]
        self.assertEqual([ph.placeholder_format.idx for ph in section.placeholders], [0])
        self.assertGreater(section.shapes.title.top, Inches(2))       # vertically centred

    def test_content_slide_keeps_body(self):
        prs, _ = self._build()
        body = prs.slides[2].placeholders[1]
        self.assertEqual(body.text_frame.text, "Point")


if __name__ == "__main__":
    unittest.main()
