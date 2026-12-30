# Checklist Sign-off — Parent Night Reading Sample

**The deck was redesigned on 2026-12-29 and the passes start over.** The first pass on
the new version is [recorded here](#first-pass-on-the-redesign--2026-12-29). The two
October passes further down describe the old slides.

The October passes were run against
[`../portfolio/parent-night-reading-sample.json`](../portfolio/parent-night-reading-sample.json),
on separate days, per
[`deck-quality-checklist.md`](deck-quality-checklist.md).

## Verdict

**DOES NOT SHIP YET.** The first pass on the redesign found open items in sections B, C
and D, all blocking. The four sources on the final slide have still not been opened.

| Field | Entry |
| --- | --- |
| Deck | Supporting Your Middle Schooler's Reading at Home |
| Client / purpose | Portfolio sample for the AEOS Education Deck Sprint |
| Old design | First pass 2026-10-28, second pass 2026-10-30 |
| Redesigned | 2026-12-29 |
| First pass completed | 2026-12-29 — findings open |
| Second pass completed (next day) | Not done. Run it after the findings are settled |
| Blocking items all passed | **No** — B and C fail, D needs the author |
| Known limitations disclosed | Sources confirmed by search only, not opened |

## First pass on the redesign — 2026-12-29

Run by Claude Code at the author's request, on the built `.pptx` from commit `36e1d98`.
Claude Code also built the redesign, so this is **not** an independent review. Nothing in
the deck was changed during the pass.

| Section | Result | Why |
| --- | --- | --- |
| A — Completeness | **Pass** | 6 content slides, as planned in the README; notes on all 7 slides (97–273 words); no placeholders |
| B — Density and hierarchy | **FAIL — blocking** | Findings 1–4. Word count passes: worst slide 39 of 40 |
| C — Sources and claims | **FAIL — blocking** | Findings 5–7 |
| D — Attribution | **Needs the author** | Finding 8 |
| E — Audience fit | Open item | Finding 9 |
| F — Visual consistency | **Pass** | One font pairing, one color set, headings in one position; diagram text 18pt or larger; lowest contrast 5.7 to 1 |
| G — Mechanics | Open items | Findings 10–11. Spellcheck clean; proper nouns checked |
| H — Privacy | **Pass** | Marcus is labeled a composite on the slide; no records or identifiable work |

### Findings

All open. "New" means the redesign introduced it.

| # | Where | Finding | Suggested fix |
| --- | --- | --- | --- |
| 1 | Slide 2, bottom line (new) | "Same minutes. Ask the question first." reads as advice to every parent. It contradicts slide 1, where the question comes last. Only the notes say it is for a child like Marcus | "For Marcus, the question came first." In slide 4's notes, drop "after" from "One question, after, is a conversation" |
| 2 | Slide 4, row 1 (new) | "Wait for the sentence to end" loses half the advice. The notes say to let a mistake go if the meaning holds. As written, a parent could still correct every word, only later | "Let it go if it still makes sense" |
| 3 | Slide 4, row 3 (new) | "Keep reading out of punishment" can be read as "continue reading, as a punishment" | "Choose a different consequence" |
| 4 | Slide 4, bottom line (new) | "Well-meaning parents do all three" is the most prominent line, but it is not the point, and "all three" could mean either column | "Keep it a conversation." |
| 5 | Slide 6 | None of the four sources has been opened | Author opens all four; list below |
| 6 | Slide 5, bottom line (new) | "A question does not start a process" is too broad. Under IDEA a parent can request an evaluation, and that request can start one. The rule was cited from memory in this pass, not looked up | "These questions do not start a process." Consider a note that asking for an evaluation is a different request |
| 7 | Slide 1 notes (new) | The notes used to tell the presenter to frame the routine as practice, not research. The new label "IF ASKED FOR EVIDENCE" makes that optional | Relabel it "SAY ONCE" |
| 8 | All slides (new) | The deck says "Written by Christopher Marshall", but the redesign added wording the author has not approved. See the list below | Author approves or rewrites it |
| 9 | Slide 6 | "IES" and "WETA" are never spelled out, on the slide or in the notes | Spell both out in the notes |
| 10 | File properties | The file says it was last modified by "Steve Canny" in 2013, with the comment "generated using python-pptx". These are the library's template defaults, and a prospect can see them | Have `build_deck.py` set the title, author and dates |
| 11 | File | Not opened in PowerPoint or Google Slides | Author opens it in both |

Optional, not counted against the deck:

- Slide 3 notes say a child who cannot retell a page "did not read it". Some children
  understand a page and struggle to put it into words. "May not have held on to it" is safer.
- Slide 6 notes mention "a blocking item on the quality checklist". That is an internal
  note, and prospects receive the notes with the file.

### Wording for the author to approve

- **Slide 2:** "Same minutes. Ask the question first."
- **Slide 3:** the labels Predict, Locate and Retell
- **Slide 4:** the whole "Instead" column, and the bottom line
- **Slide 5:** "Start a conversation", and the bottom line
- **Slide 6:** "What do you need?"
- **Notes:** slide 1 "BOX 3"; slide 2 "IF ASKED WHICH QUESTION GOES FIRST" and the first
  three sentences of "BOTTOM ROW"

## What the earlier work caught

### Pass 1 — 2026-10-28

| Finding | Section | Resolution |
| --- | --- | --- |
| The classroom example was labeled composite only in the speaker notes, not on the slide | H (privacy) | Added a `footnote` field to the deck schema; the label now renders on the slide |

### Pass 2 — 2026-10-30

| Finding | Section | Resolution |
| --- | --- | --- |
| **Reading Rockets is focused on PreK–grade 3.** Citing it first in a grades 6–8 parent deck sends the audience to the wrong place | C, E | Replaced with **AdLit** (adlit.org), WETA's grades 4–12 sister site. Speaker notes now say explicitly why Reading Rockets is not on the list |
| The National Center on Improving Literacy was listed as a general family resource, but most of its family material targets ages 0–5 | C | Kept, but narrowed to the one thing it genuinely offers this audience: the state dyslexia-law lookup, which supports the previous slide |
| The IES citation pointed at the WWC homepage rather than the relevant guide | C | Now cites *Providing Reading Interventions for Students in Grades 4–9* directly (`ies.ed.gov/ncee/wwc/practiceguide/29`) |
| "Colorin Colorado" was missing its accent | G (proper nouns) | Corrected to **Colorín Colorado** |
| Slide 6's fourth bullet wrapped to a second line with an unindented orphan, and mixed signals with the action | B (hierarchy) | The three questions moved to a closing line; the slide now makes one point |

### Redesign — 2026-12-29

Every slide was rebuilt as a flowchart or mind map with more space, a progress marker,
and one line to remember. This was a build with machine and render checks, **not** a
checklist pass.

| Finding | Section | Resolution |
| --- | --- | --- |
| Slide 1 notes called the routine one "that works for many families", with no source | C | Now "a practical routine, not a studied intervention" |
| Slide 5's three questions, which its notes call the practical gift of the slide, sat in a 16pt caption | F | Now 20pt boxes in the flowchart |
| Slide 1 puts the one question at the end; slide 2 asked it at the start without saying why | B, E | Slide 2 now says "Same minutes. Ask the question first." The notes on both slides say when to use each, and that it is still one question a night. **Only partly fixed:** see finding 1 |
| The presenter's name was out of line on the title slide | F | Text box now wraps, like the title and subtitle |
| The file name carried no date | G | Added `--date` to the build command |

Checked: 18pt minimum in every diagram, at most 40 words per slide, no text spilling out
of its box, connectors attached to their boxes, all 7 slides rendered in LibreOffice.

Not checked: PowerPoint and Google Slides. Slide wording was condensed to fit the
diagrams, so section D (attribution) needs the author to read it and agree it is theirs.

## Section results from the old design

From the 2026-10-30 pass, before the redesign.

| Section | Result | Note |
| --- | --- | --- |
| A — Completeness | **Pass** | 6 content slides, all with body text; speaker notes on all 7 slides (83–251 words each); no placeholders. Enforced by `build_deck.py` |
| B — Density and hierarchy | **Pass** | Worst slide now 28 words against a 40-word limit; sources appear once; nothing pasted verbatim from a source |
| C — Sources and claims | **FAIL — blocking** | See below |
| D — Attribution | **Pass** | Original work, stated in `meta.attribution`; not adapted from coursework or client material |
| E — Audience fit | **Pass** | Grades 6–8 parents named in `meta.audience`; jargon avoided; one specific action stated |
| F — Visual consistency | **Pass** | One font pairing, one color set, fixed heading position; body 22pt, captions 16pt; verified by rendering all 7 slides |
| G — Mechanics | **Pass** | Proper nouns checked by eye; opens in LibreOffice and PowerPoint; editable `.pptx`, not a PDF |
| H — Privacy | **Pass** | No student names, records, or identifiable work. The one example is composite and labeled as such on the slide |

## Why section C fails

The checklist requires: *"Every source listed has been opened by you. Not recalled,
not assumed from the title, not produced by an AI tool and trusted. Opened."*

That has not happened. The cloud session's network policy blocked direct access to
`readingrockets.org` and `improvingliteracy.org`, so no page was fetched.

What *was* done on 2026-10-30: each of the four organizations was checked through web
search. All four exist, with the publishers and scope claimed on the slide —

| Source | Confirmed | Evidence standard |
| --- | --- | --- |
| AdLit (adlit.org) | WETA project, grades 4–12, parent tips, Spanish resources | Search results only |
| Colorín Colorado (colorincolorado.org) | WETA, bilingual, for families of English learners | Search results only |
| Improving Literacy (improvingliteracy.org) | US Dept. of Education funded, Boston University–led; state dyslexia-law tool | Search results only |
| IES practice guide 29 | *Providing Reading Interventions for Students in Grades 4–9*, WWC 2022007, March 2022, panel chaired by Sharon Vaughn | Search results only |

Search results are secondary evidence. They establish that these organizations exist and
broadly cover what the slide says; they do not establish that each page loads today and
reads as described. The checklist asks for the stronger standard, and the stronger
standard has not been met.

## To clear it

Open these four and confirm each loads and still covers what the slide claims:

- [ ] https://www.adlit.org/
- [ ] https://www.colorincolorado.org/
- [ ] https://improvingliteracy.org/
- [ ] https://ies.ed.gov/ncee/wwc/practiceguide/29

Then settle the other findings, run the second pass on a later day, and only then change
the verdict above to SHIP. Log the time in
[`../evidence/time-and-income-log.csv`](../evidence/time-and-income-log.csv).

Alternatively, allowing those domains in the environment's network settings would let the
pages be fetched and checked directly in a later session.
