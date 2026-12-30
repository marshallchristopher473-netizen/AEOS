#!/usr/bin/env python3
"""Mind maps and flowcharts for build_deck.py.

A slide in the deck JSON may carry a "visual" object instead of "bullets". Three
types are supported:

  flowchart  rows of steps joined by arrows
             {"type": "flowchart",
              "columns": [{"label": "Skip", "tone": "watch"}, ...],      optional
              "rows": [{"label": "The pattern", "tone": "watch",         optional
                        "steps": [{"tag": "3 min", "text": "...", "detail": "..."}]}],
              "arrows": false}                                           optional

  converge   several inputs lead to one hub, which leads to several outputs
             {"type": "converge", "hub": "...",
              "inputs":  {"label": "Notice", "tone": "watch", "items": ["...", ...]},
              "outputs": {"label": "Ask",    "tone": "act",   "items": ["...", ...]}}

  mindmap    a hub with three or four branches around it
             {"type": "mindmap", "hub": "...",
              "branches": [{"label": "...", "text": "...", "detail": "..."}, ...]}

Any of them may add "takeaway": one line, the single thing to remember. A "\n" in
any text forces a line break, for when the natural one strands a single word.

Two tones carry one meaning across the whole deck: "watch" is something to
notice or stop, "act" is something to do. The labels say so in words as well,
so nothing depends on telling two colors apart.

Geometry is computed by layout_visual() and used by both the renderer and the
checker, so what is checked is what is drawn. Shapes are native PowerPoint
shapes and the connectors are attached to them: move a box and its arrow
follows, which is what "editable file" has to mean for a client.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MIN_VISUAL_FONT_PT = 18

REGION_LEFT_IN = 0.9
REGION_WIDTH_IN = 11.5
REGION_TOP_IN = 1.7
TAKEAWAY_TOP_IN = 6.0
TAKEAWAY_HEIGHT_IN = 0.6
# Where the drawing stops, with and without a takeaway line under it.
REGION_BOTTOM_IN = 5.65
REGION_BOTTOM_NO_TAKEAWAY_IN = 6.5
FOOTNOTE_TOP_IN = 6.75

NODE_MARGIN_IN = 0.12
LINE_HEIGHT_RATIO = 1.2
# Air between the lines of one box, so a label and its text read as two things.
LINE_GAP_PT = 5

VISUAL_TYPES = ("flowchart", "converge", "mindmap")
TONES = ("act", "watch")

# Keys that steer the drawing. Everything else in a visual is text on a slide.
CONTROL_KEYS = {"type", "tone", "arrows"}

MAX_ROWS = 3
MAX_STEPS = 4
MAX_ITEMS = 3
BRANCH_COUNTS = (3, 4)


@dataclass
class Line:
    text: str
    size: int
    bold: bool = False
    color: str = "text"


@dataclass
class Node:
    name: str
    left: float
    top: float
    width: float
    height: float
    lines: list[Line]
    # "act", "watch", "hub", "takeaway" or "label" (text with no box).
    style: str = "act"


@dataclass
class Link:
    start: int
    end: int
    # Which side of each box the line attaches to.
    start_side: str = "right"
    end_side: str = "left"
    elbow: bool = False
    arrow: bool = True


@dataclass
class Layout:
    nodes: list[Node] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)

    def add(self, node: Node) -> int:
        self.nodes.append(node)
        return len(self.nodes) - 1


# --------------------------------------------------------------------------
# Text collection
# --------------------------------------------------------------------------


def visual_texts(visual) -> list[str]:
    """Every string in a visual that ends up on the slide.

    Walks the whole structure rather than naming fields, so a field added to a
    visual type cannot reach a slide without being scanned and counted.
    """
    if isinstance(visual, str):
        return [visual] if visual.strip() else []
    if isinstance(visual, dict):
        found: list[str] = []
        for key, value in visual.items():
            if key not in CONTROL_KEYS:
                found.extend(visual_texts(value))
        return found
    if isinstance(visual, list):
        return [text for item in visual for text in visual_texts(item)]
    return []


def _text(value) -> str:
    return str(value or "").strip()


# --------------------------------------------------------------------------
# Structure
# --------------------------------------------------------------------------


def structure_problems(visual) -> list[str]:
    """What stops this visual being laid out at all, or an empty list."""
    if not isinstance(visual, dict):
        return ["visual must be an object with a 'type'"]
    kind = visual.get("type")
    if kind not in VISUAL_TYPES:
        return [f"visual type {kind!r} is not one of {', '.join(VISUAL_TYPES)}"]

    problems: list[str] = []

    def check_tone(holder, where: str) -> None:
        if not isinstance(holder, dict):
            problems.append(f"{where} must be an object")
        elif holder.get("tone", "act") not in TONES:
            problems.append(f"{where} has tone {holder['tone']!r}; use act or watch")

    if kind == "flowchart":
        rows = visual.get("rows")
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
            return [f"flowchart needs 1 to {MAX_ROWS} rows"]
        for number, row in enumerate(rows, start=1):
            check_tone(row, f"flowchart row {number}")
            steps = row.get("steps") if isinstance(row, dict) else None
            if not isinstance(steps, list) or not 2 <= len(steps) <= MAX_STEPS:
                problems.append(f"flowchart row {number} needs 2 to {MAX_STEPS} steps")
            elif not all(isinstance(s, dict) and _text(s.get("text")) for s in steps):
                problems.append(f"flowchart row {number} has a step with no text")
        if not problems and len({len(row["steps"]) for row in rows}) != 1:
            problems.append("flowchart rows must all have the same number of steps")
        columns = visual.get("columns")
        if columns is not None and not problems:
            if not isinstance(columns, list) or len(columns) != len(rows[0]["steps"]):
                problems.append("flowchart columns must match the number of steps")
            else:
                for number, column in enumerate(columns, start=1):
                    check_tone(column, f"flowchart column {number}")

    elif kind == "converge":
        if not _text(visual.get("hub")):
            problems.append("converge needs a hub")
        for side in ("inputs", "outputs"):
            group = visual.get(side)
            check_tone(group, f"converge {side}")
            items = group.get("items") if isinstance(group, dict) else None
            if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
                problems.append(f"converge {side} needs 1 to {MAX_ITEMS} items")
            elif not all(_text(item) for item in items):
                problems.append(f"converge {side} has an empty item")

    else:
        if not _text(visual.get("hub")):
            problems.append("mindmap needs a hub")
        branches = visual.get("branches")
        if not isinstance(branches, list) or len(branches) not in BRANCH_COUNTS:
            problems.append(
                "mindmap needs 3 or 4 branches; more than that cannot be read at a glance"
            )
        elif not all(isinstance(b, dict) and _text(b.get("text")) for b in branches):
            problems.append("mindmap has a branch with no text")

    return problems


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------


def _step_lines(step: dict, tone: str, sizes: tuple[int, int, int]) -> list[Line]:
    tag_size, text_size, detail_size = sizes
    tag, detail = _text(step.get("tag")), _text(step.get("detail"))
    lines: list[Line] = []
    if tag:
        lines.append(Line(tag, tag_size, True, tone))
    lines.append(Line(_text(step["text"]), text_size, bool(tag or detail)))
    if detail:
        lines.append(Line(detail, detail_size))
    return lines


def _layout_flowchart(visual: dict, top: float, bottom: float) -> Layout:
    layout = Layout()
    rows = visual["rows"]
    columns = visual.get("columns")
    count = len(rows[0]["steps"])
    arrows = visual.get("arrows", True)

    gap = 0.7 if arrows else 0.45
    width = (REGION_WIDTH_IN - gap * (count - 1)) / count
    lefts = [REGION_LEFT_IN + i * (width + gap) for i in range(count)]

    label_height = 0.45
    if columns:
        for left, column in zip(lefts, columns):
            layout.add(
                Node(
                    f"Column label: {_text(column.get('label'))}",
                    left, top, width, label_height,
                    [Line(_text(column.get("label")), 22, True, column.get("tone", "act"))],
                    "label",
                )
            )
        top += label_height + 0.1

    row_gap = 0.3
    has_labels = any(_text(row.get("label")) for row in rows)
    per_row = (bottom - top - row_gap * (len(rows) - 1)) / len(rows)
    if len(rows) == 1 and per_row > 2.7:
        # One row reads better centered with air around it than stretched tall.
        top += (per_row - 2.7) / 2
        per_row = 2.7
    sizes = {1: (40, 24, 20), 2: (20, 20, 18), 3: (18, 20, 18)}[len(rows)]

    for number, row in enumerate(rows):
        row_top = top + number * (per_row + row_gap)
        box_top, box_height = row_top, per_row
        if has_labels:
            layout.add(
                Node(
                    f"Row label: {_text(row.get('label'))}",
                    REGION_LEFT_IN, row_top, REGION_WIDTH_IN, label_height,
                    [Line(_text(row.get("label")), 22, True, row.get("tone", "act"))],
                    "label",
                )
            )
            box_top += label_height
            box_height -= label_height
        previous = None
        for position, step in enumerate(row["steps"]):
            tone = row.get("tone") or (
                columns[position].get("tone", "act") if columns else "act"
            )
            current = layout.add(
                Node(
                    f"Step {number + 1}.{position + 1}",
                    lefts[position], box_top, width, box_height,
                    _step_lines(step, tone, sizes),
                    tone,
                )
            )
            if arrows and previous is not None:
                layout.links.append(Link(previous, current))
            previous = current
    return layout


def _layout_converge(visual: dict, top: float, bottom: float) -> Layout:
    layout = Layout()
    gap = 0.9
    in_width, hub_width, out_width = 3.4, 2.9, 3.4
    in_left = REGION_LEFT_IN
    hub_left = in_left + in_width + gap
    out_left = hub_left + hub_width + gap
    label_height = 0.45
    body_top = top + label_height + 0.1

    def column(group: dict, left: float, width: float, noun: str) -> list[int]:
        tone = group.get("tone", "act")
        label = _text(group.get("label"))
        if label:
            layout.add(
                Node(
                    f"Column label: {label}", left, top, width, label_height,
                    [Line(label, 22, True, tone)], "label",
                )
            )
        items = group["items"]
        item_gap = 0.25
        height = (bottom - body_top - item_gap * (len(items) - 1)) / len(items)
        return [
            layout.add(
                Node(
                    f"{noun} {i + 1}",
                    left, body_top + i * (height + item_gap), width, height,
                    [Line(_text(item), 20)], tone,
                )
            )
            for i, item in enumerate(items)
        ]

    inputs = column(visual["inputs"], in_left, in_width, "Input")
    hub_height = 1.5
    hub = layout.add(
        Node(
            "Hub", hub_left, (body_top + bottom - hub_height) / 2, hub_width, hub_height,
            [Line(_text(visual["hub"]), 20, True, "inverse")], "hub",
        )
    )
    outputs = column(visual["outputs"], out_left, out_width, "Output")

    def level(index: int) -> bool:
        a, b = layout.nodes[index], layout.nodes[hub]
        return abs((a.top + a.height / 2) - (b.top + b.height / 2)) < 0.05

    layout.links.extend(Link(i, hub, elbow=not level(i)) for i in inputs)
    layout.links.extend(Link(hub, o, elbow=not level(o)) for o in outputs)
    return layout


def _layout_mindmap(visual: dict, top: float, bottom: float) -> Layout:
    layout = Layout()
    right_edge = REGION_LEFT_IN + REGION_WIDTH_IN
    center = REGION_LEFT_IN + REGION_WIDTH_IN / 2
    branches = visual["branches"]
    hub_width = 3.2

    if len(branches) == 3:
        # Left, right, below: the order the eye takes them in.
        side_width, side_height = 3.55, 2.3
        low_width, low_height = 5.4, 1.5
        hub_height = 1.5
        text_size = 22
        hub_top = top + (side_height - hub_height) / 2
        low_top = bottom - low_height
        boxes = [
            (REGION_LEFT_IN, top, side_width, side_height, "left", "right"),
            (right_edge - side_width, top, side_width, side_height, "right", "left"),
            (center - low_width / 2, low_top, low_width, low_height, "bottom", "top"),
        ]
    else:
        # Four corners. Wide boxes, so a long web address stays on one line.
        width = 5.55
        hub_width = 4.4
        hub_height = 0.75
        air = 0.35
        text_size = 20
        height = (bottom - top - hub_height - 2 * air) / 2
        hub_top = top + height + air
        low_top = bottom - height
        far_left = right_edge - width
        boxes = [
            (REGION_LEFT_IN, top, width, height, "left", "bottom"),
            (far_left, top, width, height, "right", "bottom"),
            (REGION_LEFT_IN, low_top, width, height, "left", "top"),
            (far_left, low_top, width, height, "right", "top"),
        ]

    hub = layout.add(
        Node(
            "Hub", center - hub_width / 2, hub_top, hub_width, hub_height,
            [Line(_text(visual["hub"]), 22, True, "inverse")], "hub",
        )
    )
    for number, (branch, box) in enumerate(zip(branches, boxes), start=1):
        left, box_top, width, height, hub_side, box_side = box
        lines = []
        if _text(branch.get("label")):
            lines.append(Line(_text(branch["label"]), 18, True, "act"))
        lines.append(Line(_text(branch["text"]), text_size, bool(_text(branch.get("detail")))))
        if _text(branch.get("detail")):
            lines.append(Line(_text(branch["detail"]), 18))
        node = layout.add(
            Node(f"Branch {number}", left, box_top, width, height, lines, "act")
        )
        layout.links.append(Link(hub, node, hub_side, box_side, arrow=False))
    return layout


def layout_visual(
    visual: dict, top: float = REGION_TOP_IN, bottom: float | None = None
) -> Layout:
    """Place every box and line. Call structure_problems() first."""
    takeaway = _text(visual.get("takeaway"))
    if bottom is None:
        bottom = REGION_BOTTOM_IN if takeaway else REGION_BOTTOM_NO_TAKEAWAY_IN
    build = {
        "flowchart": _layout_flowchart,
        "converge": _layout_converge,
        "mindmap": _layout_mindmap,
    }[visual["type"]]
    layout = build(visual, top, bottom)
    if takeaway:
        width = min(REGION_WIDTH_IN, text_width_in(takeaway, 22, True) + 1.0)
        layout.add(
            Node(
                "Takeaway",
                REGION_LEFT_IN + (REGION_WIDTH_IN - width) / 2,
                TAKEAWAY_TOP_IN, width, TAKEAWAY_HEIGHT_IN,
                [Line(takeaway, 22, True, "inverse")],
                "takeaway",
            )
        )
    return layout


# --------------------------------------------------------------------------
# Fit
# --------------------------------------------------------------------------

_NARROW = set("iljtfrI.,:;'!|()[]/ \"")
_WIDE = set("mwMW@%")


def text_width_in(text: str, size: int, bold: bool = False) -> float:
    """Estimated width of one line, in inches.

    Character classes tuned to Verdana, the widest font these decks use, so an
    answer of "it fits" is safe for a narrower one. Not a metrics engine.
    """
    ems = 0.0
    for char in text:
        if char in _NARROW:
            ems += 0.42
        elif char in _WIDE:
            ems += 0.92
        elif char.isupper():
            ems += 0.72
        else:
            ems += 0.62
    return ems * size / 72.0 * (1.12 if bold else 1.0)


def wrapped_lines(text: str, size: int, bold: bool, width_in: float) -> int:
    """How many lines the text takes, or 0 when one word alone is too wide."""
    if "\n" in text:
        counts = [wrapped_lines(part, size, bold, width_in) for part in text.split("\n")]
        return sum(counts) if all(counts) else 0
    lines, used = 1, 0.0
    space = text_width_in(" ", size, bold)
    for word in text.split():
        word_width = text_width_in(word, size, bold)
        if word_width > width_in:
            return 0
        if used and used + space + word_width > width_in:
            lines += 1
            used = word_width
        else:
            used += (space if used else 0.0) + word_width
    return lines


def fit_problems(layout: Layout) -> list[str]:
    """Text that would spill out of the box it is drawn in."""
    problems: list[str] = []
    for node in layout.nodes:
        room = node.width - 2 * NODE_MARGIN_IN
        needed = LINE_GAP_PT * (len(node.lines) - 1) / 72.0
        for line in node.lines:
            count = wrapped_lines(line.text, line.size, line.bold, room)
            if count == 0:
                problems.append(
                    f"{node.name}: a word in {line.text[:40]!r} is wider than its box"
                )
                break
            needed += count * line.size * LINE_HEIGHT_RATIO / 72.0
        else:
            available = node.height if node.style == "label" else node.height - 0.1
            if needed > available:
                problems.append(
                    f"{node.name}: text needs {needed:.1f}in of height but its box has "
                    f"{available:.1f}in ({node.lines[0].text[:40]!r})"
                )
    return problems


# --------------------------------------------------------------------------
# PowerPoint
# --------------------------------------------------------------------------

# Connection-site numbers on a PowerPoint rectangle.
_SIDES = {"top": 0, "left": 1, "bottom": 2, "right": 3}


def draw_visual(slide, layout: Layout, theme: dict) -> None:
    """Draw a layout as native shapes with attached connectors."""
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt

    def rgb(key: str) -> RGBColor:
        return RGBColor(*theme[key])

    text_colors = {
        "text": rgb("text_rgb"),
        "act": rgb("accent_rgb"),
        "watch": rgb("highlight_rgb"),
        "inverse": RGBColor(255, 255, 255),
    }
    fills = {
        "act": rgb("accent_tint_rgb"),
        "watch": rgb("highlight_tint_rgb"),
        "hub": rgb("accent_rgb"),
        "takeaway": rgb("accent_rgb"),
    }
    borders = {"act": rgb("accent_rgb"), "watch": rgb("highlight_rgb")}

    shapes = []
    for node in layout.nodes:
        box = (Inches(node.left), Inches(node.top), Inches(node.width), Inches(node.height))
        if node.style == "label":
            shape = slide.shapes.add_textbox(*box)
        else:
            shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, *box)
            # A fixed corner radius; the default scales with the box and makes
            # tall boxes look like pills next to short ones.
            radius = node.height / 2 if node.style == "takeaway" else 0.14
            shape.adjustments[0] = min(0.5, radius / min(node.width, node.height))
            flatten(shape)
            shape.fill.solid()
            shape.fill.fore_color.rgb = fills[node.style]
            if node.style in borders:
                shape.line.color.rgb = borders[node.style]
                shape.line.width = Pt(1.5)
            else:
                shape.line.fill.background()
        shape.name = node.name

        frame = shape.text_frame
        frame.word_wrap = True
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        side_margin = 0.0 if node.style == "label" else NODE_MARGIN_IN
        frame.margin_left = frame.margin_right = Inches(side_margin)
        frame.margin_top = frame.margin_bottom = Inches(0.05)
        for position, line in enumerate(node.lines):
            paragraph = frame.paragraphs[0] if position == 0 else frame.add_paragraph()
            paragraph.alignment = PP_ALIGN.LEFT if node.style == "label" else PP_ALIGN.CENTER
            if position < len(node.lines) - 1:
                paragraph.space_after = Pt(LINE_GAP_PT)
            for part_number, part in enumerate(line.text.split("\n")):
                if part_number:
                    paragraph.add_line_break()
                run = paragraph.add_run()
                run.text = part
                run.font.size = Pt(line.size)
                run.font.bold = line.bold
                run.font.name = theme["body_font"]
                run.font.color.rgb = text_colors[line.color]
        shapes.append(shape)

    for number, link in enumerate(layout.links, start=1):
        kind = MSO_CONNECTOR.ELBOW if link.elbow else MSO_CONNECTOR.STRAIGHT
        connector = slide.shapes.add_connector(kind, 0, 0, 0, 0)
        connector.begin_connect(shapes[link.start], _SIDES[link.start_side])
        connector.end_connect(shapes[link.end], _SIDES[link.end_side])
        flatten(connector)
        connector.line.color.rgb = rgb("muted_rgb")
        connector.line.width = Pt(2.25)
        connector.name = f"{'Arrow' if link.arrow else 'Line'} {number}"
        if link.arrow:
            _add_arrowhead(connector)


def flatten(shape) -> None:
    """Drop the theme's default shadow from a shape or connector."""
    from pptx.oxml.ns import qn

    for reference in shape._element.iter(qn("a:effectRef")):
        reference.set("idx", "0")


def _add_arrowhead(connector) -> None:
    """python-pptx has no arrowhead API, so set it on the line element."""
    from pptx.oxml.ns import qn

    line = connector.line._get_or_add_ln()
    tail = line.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "lg", "len": "med"})
    line.append(tail)


# --------------------------------------------------------------------------
# Markdown (Mermaid)
# --------------------------------------------------------------------------


def _mermaid_text(*parts: str) -> str:
    kept = [part.replace('"', "#quot;").replace("\n", "<br/>") for part in parts if part]
    return '"' + "<br/>".join(kept) + '"'


def render_mermaid(visual: dict) -> list[str]:
    """The same visual as a fenced Mermaid diagram, for the review copy."""
    lines = ["```mermaid"]
    kind = visual["type"]
    if kind == "mindmap":
        lines.append("mindmap")
        lines.append(f"  hub(({_mermaid_text(_text(visual['hub']))}))")
        for number, branch in enumerate(visual["branches"], start=1):
            label = _mermaid_text(
                _text(branch.get("label")), _text(branch["text"]), _text(branch.get("detail"))
            )
            lines.append(f"    b{number}[{label}]")
    elif kind == "converge":
        lines.append("flowchart LR")
        lines.append(f"  hub([{_mermaid_text(_text(visual['hub']))}])")
        for side in ("inputs", "outputs"):
            group = visual[side]
            prefix = side[0]
            lines.append(f"  subgraph {side}[{_mermaid_text(_text(group.get('label')) or side)}]")
            for number, item in enumerate(group["items"], start=1):
                lines.append(f"    {prefix}{number}[{_mermaid_text(_text(item))}]")
            lines.append("  end")
        for number in range(1, len(visual["inputs"]["items"]) + 1):
            lines.append(f"  i{number} --> hub")
        for number in range(1, len(visual["outputs"]["items"]) + 1):
            lines.append(f"  hub --> o{number}")
    else:
        # Labeled rows are groups. Mermaid orders unlinked groups as it likes, so
        # stack them top to bottom and tie them together with invisible links.
        labeled = [
            number
            for number, row in enumerate(visual["rows"], start=1)
            if _text(row.get("label"))
        ]
        lines.append("flowchart TB" if labeled else "flowchart LR")
        columns = visual.get("columns")
        link = "-->" if visual.get("arrows", True) else "~~~"
        for row_number, row in enumerate(visual["rows"], start=1):
            label = _text(row.get("label"))
            if label:
                lines.append(f"  subgraph r{row_number}[{_mermaid_text(label)}]")
                lines.append("    direction LR")
            names = []
            for step_number, step in enumerate(row["steps"], start=1):
                heading = _text(columns[step_number - 1].get("label")) if columns else ""
                name = f"s{row_number}{step_number}"
                body = _mermaid_text(
                    f"{heading}:" if heading else "",
                    _text(step.get("tag")), _text(step["text"]), _text(step.get("detail")),
                )
                lines.append(f"    {name}[{body}]")
                names.append(name)
            lines.append(f"    {f' {link} '.join(names)}")
            if label:
                lines.append("  end")
        if len(labeled) > 1:
            lines.append("  " + " ~~~ ".join(f"r{number}" for number in labeled))
    lines.append("```")
    if _text(visual.get("takeaway")):
        lines.extend(["", f"**Remember:** {' '.join(_text(visual['takeaway']).split())}"])
    return lines
