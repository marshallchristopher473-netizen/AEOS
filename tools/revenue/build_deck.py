#!/usr/bin/env python3
"""Build a deck from a JSON content file.

One content file is the source of truth for a deck. This script turns it into
two outputs:

  * an editable .pptx with speaker notes already filled in
  * a .md review copy, for reading the whole deck without opening PowerPoint

It also enforces the blocking items from docs/revenue/quality/deck-quality-checklist.md
that a machine can actually check: every content slide has body content, every
content slide has speaker notes, no slide is overloaded with text by word count
or by rendered height, and nothing - body, caption or speaker notes - is left as
a placeholder. A deck that fails
those does not build. That is deliberate - an unfinished sample
argues against you more effectively than no sample at all.

A content slide carries either "bullets" or a "visual" - a flowchart or mind map
drawn as native, editable shapes. deck_visuals.py documents the visual formats.

Usage:
    python3 tools/revenue/build_deck.py <deck.json> --outdir build/decks
    python3 tools/revenue/build_deck.py <deck.json> --outdir build/decks --date 2026-12-29
    python3 tools/revenue/build_deck.py <deck.json> --outdir build/ --allow-incomplete
    python3 tools/revenue/build_deck.py <deck.json> --outdir build/ --markdown-only

The .pptx output needs python-pptx (pip install python-pptx). Without it, the
Markdown copy is still written and the script says what is missing.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

import deck_visuals

MAX_BODY_WORDS = 40
MIN_BODY_FONT_PT = 18

# Body layout, shared by the renderer and the checker so the two cannot drift.
# The body box starts here and the footnote sits at BODY_BOTTOM_IN, so that is
# the room bullets actually have before they collide with it.
BODY_TOP_IN = 2.2
BODY_BOTTOM_IN = 6.4
BODY_LEFT_IN = 0.9
BODY_WIDTH_IN = 11.5
BODY_HEIGHT_IN = 4.3
BULLET_FONT_PT = 22
BULLET_SPACE_AFTER_PT = 16
LINE_HEIGHT_RATIO = 1.2
# Measured against rendered slides: a 60-character bullet holds one line at
# this width and font, a 79-character one wraps to two.
BULLET_CHARS_PER_LINE = 65

DEFAULT_THEME = {
    "heading_font": "Georgia",
    "body_font": "Verdana",
    "accent_rgb": [21, 66, 97],
    "text_rgb": [34, 34, 34],
    "muted_rgb": [102, 102, 102],
    # Used by visuals. Accent marks what to do, highlight marks what to notice
    # or stop, and each has a pale tint for the box behind the text.
    "highlight_rgb": [166, 66, 24],
    "accent_tint_rgb": [232, 240, 246],
    "highlight_tint_rgb": [252, 239, 231],
    # "3 of 6" and a row of dots in the corner of every content slide.
    "progress": False,
}

# A title slide's visual sits between the subtitle and the presenter's name.
TITLE_VISUAL_TOP_IN = 3.7
TITLE_VISUAL_BOTTOM_IN = 5.7

# The heading shares its line with the progress marker when there is one.
HEADING_FONT_PT = 32
HEADING_WIDTH_IN = 11.5
HEADING_WIDTH_WITH_PROGRESS_IN = 9.3


class DeckError(ValueError):
    """Raised when a deck file is malformed or would build an unfinished deck."""


def load_deck(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as handle:
            deck = json.load(handle)
    except FileNotFoundError as exc:
        raise DeckError(f"no deck file at {path}") from exc
    except json.JSONDecodeError as exc:
        raise DeckError(f"{path} is not valid JSON: {exc}") from exc

    if not isinstance(deck, dict):
        raise DeckError("the deck file must contain a JSON object")
    if not isinstance(deck.get("meta"), dict):
        raise DeckError("the deck file needs a 'meta' object")
    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        raise DeckError("the deck file needs a non-empty 'slides' list")

    theme = dict(DEFAULT_THEME)
    theme.update(deck.get("theme") or {})
    deck["theme"] = theme
    return deck


def _word_count(bullets: list[str]) -> int:
    return sum(len(str(bullet).split()) for bullet in bullets)


# Whole words only. Speaker notes are prose, and a bare substring test flags
# innocent words that happen to contain one of these ("mastodon" holds "todo").
PLACEHOLDER_PATTERN = re.compile(r"\b(todo|tbd|fixme|lorem ipsum)\b", re.IGNORECASE)

# A template field anywhere in the text, not only one that is the whole field.
# "Welcome to [SCHOOL NAME]." is the shape this actually takes on a slide, and
# the offer's proposal template is written in brackets, so this is the most
# likely unfinished thing to reach a client.
BRACKET_PATTERN = re.compile(r"\[[^\[\]]+\]")

# Every slide field write_pptx renders, mapped to how it is named in a problem
# message. Add a field to the renderer and add it here, or the placeholder scan
# will not see it; test_every_rendered_field_is_scanned_for_placeholders fails
# when the two fall out of step.
RENDERED_TEXT_FIELDS = {
    "title": "title",
    "subtitle": "subtitle",
    "bullets": "body",
    "visual": "visual",
    "footnote": "caption",
    "notes": "speaker notes",
}

# Fields write_pptx renders from meta rather than from a slide. The presenter
# name goes onto the title slide, so it ships as visibly as any bullet.
RENDERED_META_FIELDS = {
    "presenter": "presenter name",
}

# Slide keys write_pptx reads that are not text on a slide. Named so the
# regression test can tell "not text" from "text nobody scanned".
NON_TEXT_SLIDE_FIELDS = {"layout"}


def _estimated_body_points(bullets: list[str]) -> float:
    """Roughly how tall the rendered bullets will be, in points.

    An estimate, not a text-metrics engine: it counts wrapped lines at a
    measured characters-per-line and adds the paragraph spacing the renderer
    applies. It exists because word count is the wrong proxy for vertical
    space - twenty one-word bullets are 20 words and overflow the slide.
    """
    total = 0.0
    for bullet in bullets:
        characters = len(str(bullet))
        lines = max(1, -(-characters // BULLET_CHARS_PER_LINE))  # ceil
        total += lines * BULLET_FONT_PT * LINE_HEIGHT_RATIO
        total += BULLET_SPACE_AFTER_PT
    return total


def _body_room_points() -> float:
    """Points of body height available before the footnote's top edge."""
    return (BODY_BOTTOM_IN - BODY_TOP_IN) * 72.0


def _visual_layout(slide: dict) -> deck_visuals.Layout:
    """Where a slide's visual goes. The checker and the renderer both use this."""
    if slide.get("layout", "content") == "title":
        return deck_visuals.layout_visual(
            slide["visual"], TITLE_VISUAL_TOP_IN, TITLE_VISUAL_BOTTOM_IN
        )
    return deck_visuals.layout_visual(slide["visual"])


def _visual_problems(slide: dict, label: str, heading_width_in: float) -> list[str]:
    """Blocking problems with a slide's visual: shape, word count, and fit."""
    visual = slide["visual"]
    problems: list[str] = []
    for text in deck_visuals.visual_texts(visual):
        problems.extend(_placeholder_problems(text, label, "visual"))

    broken = deck_visuals.structure_problems(visual)
    if broken:
        return problems + [f"{label}: {item}" for item in broken]

    if slide.get("bullets"):
        problems.append(
            f"{label}: has both bullets and a visual, which would be drawn on top of "
            "each other. Keep one."
        )

    words = _word_count(deck_visuals.visual_texts(visual))
    if words > MAX_BODY_WORDS:
        problems.append(
            f"{label}: {words} words in the visual exceeds the {MAX_BODY_WORDS}-word "
            "limit. Split it or cut it."
        )

    problems.extend(
        f"{label}: {item}" for item in deck_visuals.fit_problems(_visual_layout(slide))
    )

    # A visual starts higher than bullets do, so a two-line heading lands on it.
    if slide.get("layout", "content") != "title":
        title = str(slide.get("title") or "")
        if deck_visuals.wrapped_lines(title, HEADING_FONT_PT, True, heading_width_in) != 1:
            problems.append(
                f"{label}: the title wraps to a second line and would run into the "
                "visual. Shorten it."
            )
    return problems


def _placeholder_problems(text: str, label: str, where: str) -> list[str]:
    """Blocking problems for one piece of slide text, or an empty list."""
    found: list[str] = []
    marker = PLACEHOLDER_PATTERN.search(text)
    if marker:
        found.append(
            f"{label}: {where} contains a placeholder "
            f"({marker.group(0)!r} in {text[:40]!r})"
        )
    bracket = BRACKET_PATTERN.search(text)
    if bracket:
        found.append(
            f"{label}: {where} contains an unreplaced bracket "
            f"({bracket.group(0)!r} in {text[:40]!r})"
        )
    return found


def check_deck(deck: dict) -> tuple[list[str], list[str]]:
    """Return (blocking_problems, warnings) for a loaded deck."""
    problems: list[str] = []
    warnings: list[str] = []

    heading_width_in = (
        HEADING_WIDTH_WITH_PROGRESS_IN
        if deck["theme"].get("progress")
        else HEADING_WIDTH_IN
    )

    content_slides = 0
    for index, slide in enumerate(deck["slides"], start=1):
        if not isinstance(slide, dict):
            problems.append(f"slide {index}: expected an object")
            continue

        layout = slide.get("layout", "content")
        label = f"slide {index} ({slide.get('title') or 'untitled'})"

        if not str(slide.get("title") or "").strip():
            problems.append(f"{label}: has no title")

        notes = str(slide.get("notes") or "").strip()
        if not notes:
            problems.append(f"{label}: has no speaker notes")

        # Every field the renderer puts on a slide or in its notes is scanned
        # for placeholders. Checking them one at a time is how a field gets
        # missed: a heading reading "[CLIENT NAME]" ships just as visibly as a
        # bullet that does. RENDERED_TEXT_FIELDS is the single list, and a test
        # asserts it still covers what write_pptx actually writes.
        for field_name, where in RENDERED_TEXT_FIELDS.items():
            if field_name in ("bullets", "visual"):
                continue  # not a plain string; scanned below with the body
            text = str(slide.get(field_name) or "").strip()
            if text:
                problems.extend(_placeholder_problems(text, label, where))
        if notes and len(notes.split()) < 10:
            warnings.append(
                f"{label}: speaker notes are only {len(notes.split())} words; "
                "would they let someone else deliver this slide?"
            )

        if slide.get("visual"):
            problems.extend(_visual_problems(slide, label, heading_width_in))

        if layout == "title":
            continue

        content_slides += 1

        # The footnote is covered by the RENDERED_TEXT_FIELDS scan above.
        footnote = str(slide.get("footnote") or "").strip()
        if footnote and len(footnote.split()) > 25:
            warnings.append(
                f"{label}: footnote is {len(footnote.split())} words; a caption that long "
                "belongs in the speaker notes"
            )

        if slide.get("visual"):
            continue  # the visual is the body, and was checked above

        bullets = slide.get("bullets") or []
        if not isinstance(bullets, list) or not any(
            str(b).strip() for b in bullets
        ):
            problems.append(
                f"{label}: has a heading but no body content. "
                "A heading is a promise the slide has not kept."
            )
            continue

        words = _word_count(bullets)
        if words > MAX_BODY_WORDS:
            problems.append(
                f"{label}: {words} words of body text exceeds the {MAX_BODY_WORDS}-word "
                "limit. Split it or cut it."
            )

        # Word count says nothing about height. Many short bullets stay well
        # under the word limit and still run past the footnote and off the
        # slide, which the word gate alone will not catch.
        needed = _estimated_body_points(bullets)
        available = _body_room_points()
        if needed > available:
            problems.append(
                f"{label}: {len(bullets)} bullets need about {needed:.0f}pt of body "
                f"height but only {available:.0f}pt fits above the footnote, so the "
                "slide would overflow. Cut bullets or split the slide."
            )

        for bullet in bullets:
            problems.extend(_placeholder_problems(str(bullet), label, "body"))

    if content_slides == 0:
        problems.append("the deck has no content slides")

    meta = deck["meta"]

    # Meta fields the renderer puts on a slide are scanned like slide fields.
    for field_name, where in RENDERED_META_FIELDS.items():
        text = str(meta.get(field_name) or "").strip()
        if text:
            problems.extend(_placeholder_problems(text, "meta", where))

    if not str(meta.get("audience") or "").strip():
        warnings.append("meta.audience is empty; the deck cannot be checked against a room")
    if not str(meta.get("desired_action") or "").strip():
        warnings.append("meta.desired_action is empty; the deck has no ask")
    if not str(meta.get("attribution") or "").strip():
        warnings.append("meta.attribution is empty; state who wrote this and from what")

    return problems, warnings


def render_markdown(deck: dict) -> str:
    meta = deck["meta"]
    lines: list[str] = []
    lines.append(f"# {meta.get('title', 'Untitled deck')}")
    if meta.get("subtitle"):
        lines.append("")
        lines.append(f"*{meta['subtitle']}*")

    lines.append("")
    lines.append("> Review copy generated by `tools/revenue/build_deck.py`.")
    lines.append("> Edit the JSON source, not this file.")
    lines.append("")

    detail_fields = [
        ("Presenter", "presenter"),
        ("Audience", "audience"),
        ("Desired action", "desired_action"),
        ("Purpose", "purpose"),
        ("Attribution", "attribution"),
    ]
    details = [(label, meta[key]) for label, key in detail_fields if meta.get(key)]
    if details:
        lines.append("| Field | Value |")
        lines.append("| --- | --- |")
        lines.extend(f"| {label} | {value} |" for label, value in details)
        lines.append("")

    if meta.get("evidence_note"):
        lines.append(f"**On evidence:** {meta['evidence_note']}")
        lines.append("")

    if meta.get("verification_required"):
        lines.append("## Before this deck ships")
        lines.append("")
        lines.extend(f"- [ ] {item}" for item in meta["verification_required"])
        lines.append("")

    lines.append("---")
    content_number = 0
    for slide in deck["slides"]:
        layout = slide.get("layout", "content")
        lines.append("")
        if layout == "title":
            lines.append(f"## Title slide — {slide.get('title', '')}")
            if slide.get("subtitle"):
                lines.append("")
                lines.append(slide["subtitle"])
            if slide.get("visual"):
                lines.append("")
                lines.extend(deck_visuals.render_mermaid(slide["visual"]))
        else:
            content_number += 1
            lines.append(f"## Slide {content_number} — {slide.get('title', '')}")
            lines.append("")
            if slide.get("visual"):
                lines.extend(deck_visuals.render_mermaid(slide["visual"]))
            for bullet in slide.get("bullets") or []:
                lines.append(f"- {bullet}")
            footnote = str(slide.get("footnote") or "").strip()
            if footnote:
                lines.append("")
                lines.append(f"*{footnote}*")

        notes = str(slide.get("notes") or "").strip()
        if notes:
            lines.append("")
            lines.append("**Speaker notes**")
            lines.append("")
            for paragraph in notes.split("\n\n"):
                stripped = paragraph.strip()
                if stripped:
                    lines.append(stripped)
                    lines.append("")
        lines.append("---")

    lines.append("")
    return "\n".join(lines)


def _draw_progress(slide, number: int, total: int, theme: dict) -> None:
    """'3 of 6' over a row of dots, top right: where we are, how much is left."""
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    right = BODY_LEFT_IN + BODY_WIDTH_IN
    pitch = min(0.27, 2.0 / total)
    size = pitch * 0.6

    box = slide.shapes.add_textbox(
        Inches(right - 2.0), Inches(0.66), Inches(2.0), Inches(0.35)
    )
    box.name = "Progress"
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    run = frame.paragraphs[0].add_run()
    run.text = f"{number} of {total}"
    run.font.size = Pt(16)
    run.font.name = theme["body_font"]
    run.font.color.rgb = RGBColor(*theme["muted_rgb"])

    first = right - (total - 1) * pitch - size
    for index in range(total):
        dot = slide.shapes.add_shape(
            MSO_SHAPE.OVAL,
            Inches(first + index * pitch), Inches(1.08), Inches(size), Inches(size),
        )
        dot.name = f"Progress dot {index + 1}"
        deck_visuals.flatten(dot)
        dot.line.color.rgb = RGBColor(*theme["accent_rgb"])
        dot.line.width = Pt(1.25)
        dot.fill.solid()
        dot.fill.fore_color.rgb = (
            RGBColor(*theme["accent_rgb"]) if index < number else RGBColor(255, 255, 255)
        )


def write_pptx(deck: dict, path: str) -> None:
    """Write the .pptx. Raises ImportError when python-pptx is not installed."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    theme = deck["theme"]
    accent = RGBColor(*theme["accent_rgb"])
    body_color = RGBColor(*theme["text_rgb"])
    muted = RGBColor(*theme["muted_rgb"])

    presentation = Presentation()
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)
    blank_layout = presentation.slide_layouts[6]

    content_total = sum(
        1 for spec in deck["slides"] if spec.get("layout", "content") != "title"
    )
    content_number = 0

    for slide_spec in deck["slides"]:
        layout = slide_spec.get("layout", "content")
        slide = presentation.slides.add_slide(blank_layout)

        is_title = layout == "title"
        visual = slide_spec.get("visual")
        # A visual on the title slide needs the lower half, so the text moves up.
        lift = 1.6 if is_title and visual else 0.0
        title_top = Inches(2.6 - lift) if is_title else Inches(0.7)
        title_size = Pt(40) if is_title else Pt(HEADING_FONT_PT)
        show_progress = bool(theme.get("progress")) and not is_title
        title_width = (
            HEADING_WIDTH_WITH_PROGRESS_IN if show_progress else HEADING_WIDTH_IN
        )

        title_box = slide.shapes.add_textbox(
            Inches(0.9), title_top, Inches(title_width), Inches(1.4)
        )
        title_frame = title_box.text_frame
        title_frame.word_wrap = True
        title_frame.margin_left = 0  # so text lines up with the boxes below it
        title_run = title_frame.paragraphs[0].add_run()
        title_run.text = str(slide_spec.get("title", ""))
        title_run.font.size = title_size
        title_run.font.bold = True
        title_run.font.name = theme["heading_font"]
        title_run.font.color.rgb = accent

        if is_title:
            subtitle = str(slide_spec.get("subtitle") or "").strip()
            if subtitle:
                sub_box = slide.shapes.add_textbox(
                    Inches(0.9), Inches(4.1 - lift), Inches(11.5), Inches(0.9)
                )
                sub_frame = sub_box.text_frame
                sub_frame.word_wrap = True
                sub_frame.margin_left = 0
                sub_run = sub_frame.paragraphs[0].add_run()
                sub_run.text = subtitle
                sub_run.font.size = Pt(22)
                sub_run.font.name = theme["body_font"]
                sub_run.font.color.rgb = muted
            presenter = str(deck["meta"].get("presenter") or "").strip()
            if presenter:
                by_box = slide.shapes.add_textbox(
                    Inches(0.9), Inches(6.2 if visual else 5.2), Inches(11.5), Inches(0.6)
                )
                # Without wrapping, the box shrinks to its text and some viewers
                # center it, which pulls the name out of line with the title.
                by_frame = by_box.text_frame
                by_frame.word_wrap = True
                by_frame.margin_left = 0
                by_run = by_frame.paragraphs[0].add_run()
                by_run.text = presenter
                by_run.font.size = Pt(18)
                by_run.font.name = theme["body_font"]
                by_run.font.color.rgb = muted
        elif not visual:
            body_box = slide.shapes.add_textbox(
                Inches(BODY_LEFT_IN),
                Inches(BODY_TOP_IN),
                Inches(BODY_WIDTH_IN),
                Inches(BODY_HEIGHT_IN),
            )
            body_frame = body_box.text_frame
            body_frame.word_wrap = True
            body_frame.margin_left = 0
            for position, bullet in enumerate(slide_spec.get("bullets") or []):
                paragraph = (
                    body_frame.paragraphs[0]
                    if position == 0
                    else body_frame.add_paragraph()
                )
                paragraph.space_after = Pt(BULLET_SPACE_AFTER_PT)
                run = paragraph.add_run()
                run.text = f"•   {bullet}"
                run.font.size = Pt(BULLET_FONT_PT)
                run.font.name = theme["body_font"]
                run.font.color.rgb = body_color

        if visual:
            deck_visuals.draw_visual(slide, _visual_layout(slide_spec), theme)

        if not is_title:
            footnote = str(slide_spec.get("footnote") or "").strip()
            if footnote:
                note_box = slide.shapes.add_textbox(
                    Inches(BODY_LEFT_IN),
                    Inches(deck_visuals.FOOTNOTE_TOP_IN if visual else BODY_BOTTOM_IN),
                    Inches(BODY_WIDTH_IN),
                    Inches(0.6),
                )
                note_frame = note_box.text_frame
                note_frame.word_wrap = True
                note_frame.margin_left = 0
                note_run = note_frame.paragraphs[0].add_run()
                note_run.text = footnote
                note_run.font.size = Pt(16)
                note_run.font.italic = True
                note_run.font.name = theme["body_font"]
                note_run.font.color.rgb = muted

            content_number += 1
            if show_progress:
                _draw_progress(slide, content_number, content_total, theme)

        notes = str(slide_spec.get("notes") or "").strip()
        if notes:
            slide.notes_slide.notes_text_frame.text = notes

    presentation.save(path)


def _iso_date(value: str) -> str:
    try:
        return dt.date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a YYYY-MM-DD date") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a deck from a JSON content file.")
    parser.add_argument("deckfile", help="path to the deck JSON file")
    parser.add_argument(
        "--outdir", default="build/decks", help="output directory (default: build/decks)"
    )
    parser.add_argument(
        "--markdown-only", action="store_true", help="skip the .pptx output"
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="build despite blocking problems (drafts only; never for a deck you send)",
    )
    parser.add_argument(
        "--date",
        type=_iso_date,
        help="add this date (YYYY-MM-DD) to the output file names, as section G of the "
        "quality checklist asks",
    )
    args = parser.parse_args(argv)

    try:
        deck = load_deck(args.deckfile)
    except DeckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    problems, warnings = check_deck(deck)

    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)

    if problems:
        for problem in problems:
            print(f"blocking: {problem}", file=sys.stderr)
        if not args.allow_incomplete:
            print(
                f"\n{len(problems)} blocking problem(s). Nothing was written.\n"
                "Fix them, or pass --allow-incomplete to build a draft that must not be sent.",
                file=sys.stderr,
            )
            return 1
        print("\nbuilding anyway: --allow-incomplete. Do not send this file.", file=sys.stderr)
        for slide in deck["slides"]:
            if isinstance(slide, dict) and slide.get("visual"):
                if deck_visuals.structure_problems(slide["visual"]):
                    del slide["visual"]  # reported above; there is nothing to draw

    os.makedirs(args.outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.deckfile))[0]
    if args.date:
        stem = f"{stem}-{args.date}"

    markdown_path = os.path.join(args.outdir, f"{stem}.md")
    with open(markdown_path, "w", encoding="utf-8") as handle:
        handle.write(render_markdown(deck))
    print(f"wrote {markdown_path}")

    if not args.markdown_only:
        pptx_path = os.path.join(args.outdir, f"{stem}.pptx")
        try:
            write_pptx(deck, pptx_path)
        except ImportError:
            print(
                "note: python-pptx is not installed, so no .pptx was written.\n"
                "      install it with: pip install python-pptx",
                file=sys.stderr,
            )
            return 1
        print(f"wrote {pptx_path}")

    content_slides = sum(
        1 for s in deck["slides"] if s.get("layout", "content") != "title"
    )
    print(
        f"\n{content_slides} content slides, all with body content and speaker notes.\n"
        "Machine checks are not the whole gate. Run "
        "docs/revenue/quality/deck-quality-checklist.md by hand before sending - "
        "sources, attribution, and privacy are not checkable from here."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
