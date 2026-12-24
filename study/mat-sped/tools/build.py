#!/usr/bin/env python3
"""Build study outputs for the MAT-SPED study system.

What it does (for every "pack" = one course folder or the Praxis folder):
  1. cards.tsv          -> Anki deck (.apkg)        generated/anki/
  2. slides.md          -> PowerPoint deck (.pptx)  generated/slides/
  3. workbook*.md,
     practice-test*.md  -> a COMPLETED copy and a BLANK copy  generated/workbooks/

Source-file conventions (see study/mat-sped/README.md, "How the files work"):
  * Inline answer:      {{the answer}}            blank copy shows ________
  * Block answer:       <!-- ANSWER --> ... <!-- /ANSWER -->
  * Completed-only:     <!-- COMPLETED-ONLY --> ... <!-- /COMPLETED-ONLY -->
  * Markers inside fenced code blocks (```), e.g. Mermaid diagrams, are left alone.

Usage:
  python build.py            # validate everything, then build
  python build.py --check    # validate only, write nothing (non-zero exit on errors)
  python build.py --pack sped-641-methods-of-instruction   # one pack only

Requires: genanki, python-pptx (see requirements.txt). --check needs neither.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # study/mat-sped
OUT = ROOT / "generated"
PACK_DIRS = [ROOT / "courses", ROOT]                    # praxis-5355 lives at ROOT

INLINE_RE = re.compile(r"\{\{(.+?)\}\}")
FENCE_RE = re.compile(r"^\s*```")
ANSWER_OPEN, ANSWER_CLOSE = "<!-- ANSWER -->", "<!-- /ANSWER -->"
ONLY_OPEN, ONLY_CLOSE = "<!-- COMPLETED-ONLY -->", "<!-- /COMPLETED-ONLY -->"


# --------------------------------------------------------------------------- packs
@dataclass
class Pack:
    path: Path
    slug: str
    title: str
    deck: str
    order: int = 99
    errors: list[str] = field(default_factory=list)

    def err(self, msg: str) -> None:
        self.errors.append(f"[{self.slug}] {msg}")


def discover_packs(only: str | None = None) -> list[Pack]:
    packs: list[Pack] = []
    for base in PACK_DIRS:
        if not base.is_dir():
            continue
        for d in sorted(p for p in base.iterdir() if p.is_dir()):
            meta_file = d / "pack.json"
            if not meta_file.is_file():
                continue
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{meta_file}: invalid JSON ({exc})")
            missing = {"slug", "title", "deck"} - meta.keys()
            if missing:
                raise SystemExit(f"{meta_file}: missing keys {sorted(missing)}")
            if only and meta["slug"] != only:
                continue
            packs.append(Pack(d, meta["slug"], meta["title"], meta["deck"], int(meta.get("order", 99))))
    packs.sort(key=lambda p: (p.order, p.slug))
    return packs


# --------------------------------------------------------------------------- cards
@dataclass
class Card:
    front: str
    back: str
    tags: list[str]


def parse_cards(pack: Pack) -> list[Card]:
    f = pack.path / "cards.tsv"
    if not f.is_file():
        pack.err("cards.tsv is missing")
        return []
    cards: list[Card] = []
    seen: dict[str, int] = {}
    for n, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip() or raw.startswith("#"):
            continue
        cols = raw.split("\t")
        if len(cols) != 3:
            pack.err(f"cards.tsv line {n}: expected 3 tab-separated columns, found {len(cols)}")
            continue
        front, back, tags = (c.strip() for c in cols)
        if n == 1 and front.lower() == "front" and back.lower() == "back":
            continue  # header row
        if not front or not back:
            pack.err(f"cards.tsv line {n}: empty front or back")
            continue
        key = front.lower()
        if key in seen:
            pack.err(f"cards.tsv line {n}: duplicate front (first seen line {seen[key]}): {front[:60]}")
            continue
        seen[key] = n
        tag_list = [t for t in tags.split() if t]
        bad = [t for t in tag_list if not re.fullmatch(r"[A-Za-z0-9_:\-.]+", t)]
        if bad:
            pack.err(f"cards.tsv line {n}: tags may use letters, digits, _ : - . only: {bad}")
        cards.append(Card(front, back, tag_list))
    if not cards:
        pack.err("cards.tsv has no cards")
    return cards


def stable_id(text: str, lo: int = 1 << 30, hi: int = 1 << 31) -> int:
    """Deterministic Anki id, so re-importing updates cards instead of duplicating them."""
    h = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:12], 16)
    return lo + h % (hi - lo)


def build_anki(packs: list[Pack], cards_by_pack: dict[str, list[Card]]) -> list[Path]:
    import genanki  # imported lazily so --check works without it

    model = genanki.Model(
        stable_id("mat-sped-basic-model-v1"),
        "MAT-SPED Basic (evidence-tagged)",
        fields=[{"name": "Front"}, {"name": "Back"}, {"name": "Source"}],
        templates=[{
            "name": "Card 1",
            "qfmt": "<div class='front'>{{Front}}</div>",
            "afmt": "{{FrontSide}}<hr id='answer'><div class='back'>{{Back}}</div>"
                    "<div class='src'>{{Source}}</div>",
        }],
        css=(".card{font-family:Arial,Helvetica,sans-serif;font-size:20px;line-height:1.45;"
             "text-align:left;color:#1d1d1f;background:#fff;padding:12px}"
             ".front{font-weight:600}.src{margin-top:14px;font-size:13px;color:#666}"),
    )
    out_dir = OUT / "anki"
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    all_decks = []
    for pack in packs:
        deck = genanki.Deck(stable_id("deck:" + pack.deck), pack.deck)
        for c in cards_by_pack.get(pack.slug, []):
            note = genanki.Note(
                model=model,
                fields=[c.front, c.back, pack.title],
                tags=c.tags + [pack.slug],
                guid=genanki.guid_for(pack.slug, c.front),
            )
            deck.add_note(note)
        all_decks.append(deck)
        target = out_dir / f"{pack.slug}.apkg"
        genanki.Package(deck).write_to_file(str(target))
        written.append(target)
    if len(all_decks) > 1:
        target = out_dir / "MAT-SPED-all-decks.apkg"
        genanki.Package(all_decks).write_to_file(str(target))
        written.append(target)
    return written


# --------------------------------------------------------------------------- workbooks
def _replace_inline(line: str, blank: bool) -> str:
    def sub(m: re.Match) -> str:
        if blank:
            return "_" * max(8, min(40, len(m.group(1))))
        return f"**{m.group(1)}**"
    return INLINE_RE.sub(sub, line)


def render_workbook(text: str, blank: bool) -> tuple[str, list[str]]:
    """Return (rendered markdown, errors). Pure function: easy to unit-test."""
    out: list[str] = []
    errors: list[str] = []
    in_fence = False
    mode: str | None = None          # None | "answer" | "only"
    block: list[str] = []
    open_line = 0
    for n, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if FENCE_RE.match(line):
            in_fence = not in_fence
        if not in_fence and stripped in (ANSWER_OPEN, ONLY_OPEN) and not FENCE_RE.match(line):
            if mode is not None:
                errors.append(f"line {n}: marker opened inside another open marker (line {open_line})")
            mode = "answer" if stripped == ANSWER_OPEN else "only"
            block, open_line = [], n
            continue
        if not in_fence and stripped in (ANSWER_CLOSE, ONLY_CLOSE):
            expected = ANSWER_CLOSE if mode == "answer" else ONLY_CLOSE
            if mode is None or stripped != expected:
                errors.append(f"line {n}: closing marker {stripped} does not match an open marker")
                continue
            out.extend(_close_block(mode, block, blank))
            mode = None
            continue
        target = block if mode else out
        target.append(line if in_fence else _replace_inline(line, blank))
    if mode is not None:
        errors.append(f"line {open_line}: marker never closed")
        out.extend(block)
    if in_fence:
        errors.append("a ``` code fence is never closed")
    return "\n".join(out) + "\n", errors


def _close_block(mode: str, block: list[str], blank: bool) -> list[str]:
    if mode == "only":
        if blank:
            return ["", "> ✏️ *Build this yourself first, then compare with the completed workbook.*", ""]
        return block
    if blank:
        words = sum(len(b.split()) for b in block)
        lines = max(3, min(12, words // 12 + 2))
        return ["", "**✍️ Your answer:**", ""] + ["\\_" * 60 + "  " for _ in range(lines)] + [""]
    body = [ln for ln in block]
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    quoted = [("> " + ln) if ln.strip() else ">" for ln in body]
    return ["", "> ✅ **Answer**", ">"] + quoted + [""]


LINK_RE = re.compile(r"(\]\()([^)\s]+)(\))")
EXTERNAL_RE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#|/)", re.I)   # http:, mailto:, #anchor, /abs
REQUIRED_PARTS = "ABCDEFGH"


def rebase_links(text: str, src_dir: Path, out_dir: Path) -> str:
    """Rewrite relative Markdown links so they resolve from out_dir instead of src_dir.

    Generated copies live in generated/workbooks/, not beside their source, so a link
    such as ../system/x.md must be recomputed. Links inside ``` fences, absolute URLs,
    and bare #anchors are left alone.
    """
    def fix(m: re.Match) -> str:
        target = m.group(2)
        if EXTERNAL_RE.match(target):
            return m.group(0)
        path, sep, anchor = target.partition("#")
        absolute = os.path.normpath(src_dir / path)
        rel = Path(os.path.relpath(absolute, out_dir)).as_posix()
        return f"{m.group(1)}{rel}{sep}{anchor}{m.group(3)}"

    out, in_fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            out.append(line)
            continue
        out.append(line if in_fence else LINK_RE.sub(fix, line))
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def broken_links(md_file: Path) -> list[str]:
    """Relative link targets in md_file (outside ``` fences) that do not exist on disk."""
    bad, in_fence = [], False
    for line in md_file.read_text(encoding="utf-8").splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in LINK_RE.finditer(line):
            path = m.group(2).partition("#")[0]
            if path and not EXTERNAL_RE.match(path) and not (md_file.parent / path).exists():
                bad.append(m.group(2))
    return bad


def check_workbook_parts(text: str) -> list[str]:
    """A workbook must contain '## Part A' ... '## Part H' headings, in order."""
    found = re.findall(r"^## Part ([A-Z])\b", text, flags=re.M)
    missing = [p for p in REQUIRED_PARTS if p not in found]
    if missing:
        return [f"missing workbook part(s): {', '.join(missing)} (need '## Part A' through '## Part H')"]
    if [p for p in found if p in REQUIRED_PARTS] != list(REQUIRED_PARTS):
        return [f"workbook parts out of order: {' '.join(found)}"]
    return []


def workbook_sources(pack: Pack) -> list[Path]:
    files = sorted(pack.path.glob("workbook*.md")) + sorted(pack.path.glob("practice-test*.md"))
    if not any(f.name.startswith("workbook") for f in files):
        pack.err("workbook.md is missing")
    return files


def build_workbooks(pack: Pack, write: bool) -> list[Path]:
    written: list[Path] = []
    out_dir = OUT / "workbooks"
    for src in workbook_sources(pack):
        text = src.read_text(encoding="utf-8")
        if ANSWER_OPEN not in text and not INLINE_RE.search(text):
            pack.err(f"{src.name}: has no answer markers, so the blank copy would equal the completed copy")
        if src.name.startswith("workbook"):
            for e in check_workbook_parts(text):
                pack.err(f"{src.name}: {e}")
        for blank in (False, True):
            rendered, errors = render_workbook(text, blank)
            for e in errors:
                pack.err(f"{src.name} {e}")
            if write and not errors:
                out_dir.mkdir(parents=True, exist_ok=True)
                kind = "BLANK" if blank else "COMPLETED"
                header = (f"<!-- Generated by study/mat-sped/tools/build.py from "
                          f"{src.relative_to(ROOT)}. Edit the source, not this file. -->\n\n")
                target = out_dir / f"{pack.slug}--{src.stem}--{kind.lower()}.md"
                rendered = rebase_links(rendered, src.parent, out_dir)
                target.write_text(header + rendered, encoding="utf-8")
                written.append(target)
    return written


# --------------------------------------------------------------------------- slides
@dataclass
class Slide:
    title: str
    items: list[tuple[int, str]] = field(default_factory=list)   # (level, text)
    notes: list[str] = field(default_factory=list)


def strip_front_matter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5:]
    return text


def parse_slides(text: str) -> tuple[list[Slide], list[str]]:
    errors: list[str] = []
    slides: list[Slide] = []
    chunks = re.split(r"^---\s*$", strip_front_matter(text), flags=re.M)
    for i, chunk in enumerate(chunks, start=1):
        lines = [ln.rstrip() for ln in chunk.splitlines()]
        lines = [ln for ln in lines if ln.strip() and not ln.strip().startswith("<!--")]
        if not lines:
            continue
        if not lines[0].startswith("# "):
            errors.append(f"slide {i}: first line must be '# Title', got: {lines[0][:50]}")
            continue
        s = Slide(lines[0][2:].strip())
        in_notes = False
        for ln in lines[1:]:
            if ln.strip().lower().startswith("notes:"):
                in_notes = True
                rest = ln.split(":", 1)[1].strip()
                if rest:
                    s.notes.append(rest)
                continue
            if in_notes:
                s.notes.append(ln.strip())
                continue
            m = re.match(r"^(\s*)[-*]\s+(.*)$", ln)
            if m:
                level = min(2, len(m.group(1).replace("\t", "  ")) // 2)
                s.items.append((level, m.group(2).strip()))
            else:
                s.items.append((0, ln.strip()))
        if len([x for x in s.items if x[0] == 0]) > 8:
            errors.append(f"slide {i} ('{s.title[:40]}'): more than 8 top-level bullets; split it")
        slides.append(s)
    return slides, errors


def _plain(text: str) -> str:
    text = INLINE_RE.sub(r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r"\1", text)
    return text


def build_pptx(pack: Pack, slides: list[Slide]) -> Path:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    navy, gold = RGBColor(0x1F, 0x2A, 0x44), RGBColor(0xC9, 0x8B, 0x00)
    for idx, s in enumerate(slides):
        if idx == 0:
            layout = prs.slide_layouts[0]
        elif not s.items:
            layout = prs.slide_layouts[2]          # section header
        else:
            layout = prs.slide_layouts[1]          # title and content
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = _plain(s.title)
        for p in slide.shapes.title.text_frame.paragraphs:
            for r in p.runs:
                r.font.color.rgb = navy
                r.font.bold = True
        if idx == 0:
            if len(slide.placeholders) > 1:
                slide.placeholders[1].text = "\n".join(_plain(t) for _, t in s.items) or pack.title
        elif s.items:
            body = slide.placeholders[1]
            body.left, body.top, body.width, body.height = Inches(0.7), Inches(1.6), Inches(11.9), Inches(5.4)
            tf = body.text_frame
            tf.word_wrap = True
            for j, (level, text) in enumerate(s.items):
                para = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
                para.text = _plain(text)
                para.level = level
                for r in para.runs:
                    r.font.size = Pt(24 if level == 0 else 20 if level == 1 else 18)
        # The default python-pptx template is 4:3, so its placeholders must be
        # repositioned explicitly for the 16:9 slide size set above.
        title_shape = slide.shapes.title
        if idx == 0:
            title_shape.left, title_shape.top = Inches(0.9), Inches(1.9)
            title_shape.width, title_shape.height = Inches(11.5), Inches(1.9)
            if len(slide.placeholders) > 1:
                sub = slide.placeholders[1]
                sub.left, sub.top, sub.width, sub.height = Inches(0.9), Inches(4.0), Inches(11.5), Inches(2.0)
        elif not s.items:
            # Section divider: title centred vertically; drop the unused body placeholder
            # so PowerPoint does not show an empty "Click to add text" box.
            for ph in list(slide.placeholders):
                is_title = ph.placeholder_format.idx == 0
                has_text = ph.has_text_frame and ph.text_frame.text.strip()
                if not is_title and not has_text:
                    ph._element.getparent().remove(ph._element)
            title_shape.left, title_shape.top = Inches(0.9), Inches(2.8)
            title_shape.width, title_shape.height = Inches(11.5), Inches(1.6)
        else:
            title_shape.left, title_shape.top = Inches(0.7), Inches(0.35)
            title_shape.width, title_shape.height = Inches(11.9), Inches(1.1)
        bar = slide.shapes.add_shape(1, Inches(0), Inches(7.3), prs.slide_width, Inches(0.2))
        bar.fill.solid()
        bar.fill.fore_color.rgb = gold
        bar.line.fill.background()
        if s.notes:
            slide.notes_slide.notes_text_frame.text = "\n".join(_plain(n) for n in s.notes)
    out_dir = OUT / "slides"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{pack.slug}.pptx"
    prs.save(str(target))
    return target


# --------------------------------------------------------------------------- notes
def check_notes(pack: Pack) -> None:
    notes_dir = pack.path / "notes"
    files = sorted(notes_dir.glob("*.md")) if notes_dir.is_dir() else []
    if not files:
        pack.err("notes/ has no module files")
    for f in files:
        text = f.read_text(encoding="utf-8")
        if text.count("```") % 2:
            pack.err(f"notes/{f.name}: unbalanced ``` fences")
        if "```mermaid" not in text:
            pack.err(f"notes/{f.name}: needs at least one mermaid mind map or flowchart")
    if not (pack.path / "README.md").is_file():
        pack.err("README.md is missing")


# --------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="validate only; write nothing")
    ap.add_argument("--pack", help="build a single pack by slug")
    args = ap.parse_args(argv)

    packs = discover_packs(args.pack)
    if not packs:
        print("No packs found (a pack is a folder with pack.json).", file=sys.stderr)
        return 1

    cards_by_pack: dict[str, list[Card]] = {}
    slides_by_pack: dict[str, list[Slide]] = {}
    for pack in packs:
        check_notes(pack)
        cards_by_pack[pack.slug] = parse_cards(pack)
        sf = pack.path / "slides.md"
        if sf.is_file():
            slides, errs = parse_slides(sf.read_text(encoding="utf-8"))
            for e in errs:
                pack.err(f"slides.md {e}")
            if not slides:
                pack.err("slides.md has no slides")
            slides_by_pack[pack.slug] = slides
        else:
            pack.err("slides.md is missing")
        build_workbooks(pack, write=False)   # validation pass

    errors = [e for p in packs for e in p.errors]
    for p in packs:
        n_cards = len(cards_by_pack.get(p.slug, []))
        n_slides = len(slides_by_pack.get(p.slug, []))
        n_notes = len(list((p.path / "notes").glob("*.md"))) if (p.path / "notes").is_dir() else 0
        status = "OK " if not p.errors else "ERR"
        print(f"{status} {p.slug:45s} notes={n_notes:2d} cards={n_cards:4d} slides={n_slides:3d}")
    if errors:
        print("\nProblems:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        return 1
    if args.check:
        print("\nAll checks passed (nothing written: --check).")
        return 0

    written: list[Path] = []
    for pack in packs:
        written += build_workbooks(pack, write=True)
        written.append(build_pptx(pack, slides_by_pack[pack.slug]))
    if not args.pack:
        written += build_anki(packs, cards_by_pack)
    else:
        written += build_anki(packs, cards_by_pack)
    print(f"\nWrote {len(written)} files under {OUT.relative_to(ROOT.parent.parent)}/")

    # Post-build: every relative link in a generated workbook must resolve.
    dead = [f"{f.name}: {t}" for f in written if f.suffix == ".md" for t in broken_links(f)]
    if dead:
        print("\nBroken links in generated workbooks:", file=sys.stderr)
        for d in dead:
            print("  - " + d, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
