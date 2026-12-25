# MAT in Special Education: Study System (START HERE)

**Program:** Towson University MAT in Special Education, MCPS hybrid cohort at USG (Rockville, MD).
Fall 2026 to Spring 2028, 39 credits, seven-week sessions.
**Built:** 2026-12-21. **Status:** a study prototype, not yet validated with your actual syllabi (see [Honest limits](#honest-limits)).

> This folder is personal study material. It sits in the AEOS repo but is **not** AEOS product code.
> Every student, family, and school in it is **fictional**. Never add real student information here.

---

## 1. Your first 3 actions (about 45 minutes)

1. **Read** [system/01-learn-master-teach.md](system/01-learn-master-teach.md), sections 1–3 (15 min). It explains the method that every other file uses.
2. **Import Anki:** open `generated/anki/MAT-SPED-all-decks.apkg` in Anki (10 min). Then apply the settings in [system/02, Anki settings](system/02-study-schedule.md).
3. **Start the winter bridge sprint** in [system/02-study-schedule.md](system/02-study-schedule.md). Its first action is the Praxis 5355 diagnostic in `praxis-5355/practice-test-form-a-part-1.md` (20 min).

**Done when:** Anki shows the MAT-SPED decks, and you have written one line in your gap log (system/05, Level A).

---

## 2. Map of everything

```mermaid
mindmap
  root((MAT-SPED study system))
    System
      01 Learn Master Teach
      02 Study schedule
      03 Note-taking Cue Map Card
      04 ADHD assignment and writing workflow
      05 Gap analysis without technology
      06 Build it into AI tools
      07 Why no ready-to-submit assignments
    Courses
      Fall 2026: 637, 730, 607
      Mini 2027: 641
      Spring 2027: 646, 525, 601
      Fall 2027: 647, 797
      Mini 2028: 605
      Spring 2028: 649, 798 and 799
    Praxis 5355
      Notes by content category
      Workbook completed and blank
      Practice test 120 items
    Generated
      Anki decks
      Slide decks pptx
      Workbooks completed and blank
```

### What each course pack contains

Every pack in `courses/<course>/` and `praxis-5355/` has the same shape.

| File | What it is | How to use it |
|---|---|---|
| `README.md` | Course overview: catalog description, syllabus reconciliation table, module map, **assignment planners**, one fictional study model | Read it in week 0. Fill the reconciliation table when you get the real syllabus |
| `notes/NN-*.md` | Completed notes for each module ("chapter"): mind map, Cornell cues, flowchart, worked example, exam traps, PhD extension, Learn→Master→Teach | Pretest yourself on the cues first, then read |
| `slides.md` → `generated/slides/<course>.pptx` | The chapter presentation for each module | Use it for teach-back (Gate 3) |
| `cards.tsv` → `generated/anki/<course>.apkg` | Anki cards for each module, evidence-tagged | Daily reviews |
| `workbook.md` → `generated/workbooks/…--completed.md` and `…--blank.md` | Vocab Ladder, Vocab Tree, Vocab Reference Guide, retrieval, MCQs with rationales, diagrams, transfer task, gap log | Do the **blank** copy, then check against the **completed** copy |

### Courses by term

| Term | Course | Pack |
|---|---|---|
| Fall 2026 | SPED 637 Inclusion for the Classroom Teacher | [courses/sped-637-inclusion](courses/sped-637-inclusion/README.md) |
| Fall 2026 | EDUC 730 Principles of Learning, Development & Diversity | [courses/educ-730-learning-development-diversity](courses/educ-730-learning-development-diversity/README.md) |
| Fall 2026 | SPED 607 Classroom Management for SWD | [courses/sped-607-classroom-management](courses/sped-607-classroom-management/README.md) |
| Mini 2027 | SPED 641 Methods of Instruction for SWD | [courses/sped-641-methods-of-instruction](courses/sped-641-methods-of-instruction/README.md) |
| Spring 2027 | SPED 646 Variability, Assistive Technology & EBPs | [courses/sped-646-assistive-technology-udl](courses/sped-646-assistive-technology-udl/README.md) |
| Spring 2027 | SPED 525 Formal Tests & Measurements | [courses/sped-525-formal-tests](courses/sped-525-formal-tests/README.md) |
| Spring 2027 | SPED 601 Secondary Transition *(your track: Secondary)* | [courses/sped-601-secondary-transition](courses/sped-601-secondary-transition/README.md) |
| Fall 2027 | SPED 647 Literacy I | [courses/sped-647-literacy-1](courses/sped-647-literacy-1/README.md) |
| Fall 2027 / Spring 2028 | SPED 797 Internship I; SPED 798 Internship II + SPED 799 Seminar | [courses/sped-797-799-clinical-experience](courses/sped-797-799-clinical-experience/README.md) |
| Mini 2028 | SPED 605 Working with Families | [courses/sped-605-families](courses/sped-605-families/README.md) |
| Spring 2028 | SPED 648/649 Literacy II | [courses/sped-649-literacy-2](courses/sped-649-literacy-2/README.md) |
| Licensure | Praxis 5355 Special Education: Foundational Knowledge | [praxis-5355](praxis-5355/README.md) |
| Extra (not a Towson course) | Before You Sign: African-Centered Special Education, Level 1 | [before-you-sign](before-you-sign/README.md) |
| Extra (not a Towson course) | Evidence, Claims and Community Truth: African-Centered Special Education, Level 1 | [evidence-claims-community-truth](evidence-claims-community-truth/README.md) |

The program's Spring 2027 track course is SPED 632 (Infant/Primary & Elementary) **or** SPED 601 (Secondary). You are on the **Secondary** track, so this folder includes SPED 601 only. Content on assessing culturally and linguistically diverse students is still covered in the Praxis 5355 pack (Category III) and SPED 525.

---

## 3. How the pieces fit together (the daily loop)

```mermaid
flowchart LR
  A["Pretest: cover the notes, answer the cues"] --> B["Read the module notes"]
  B --> C["Draw the mind map from memory"]
  C --> D["Anki: new cards plus reviews"]
  D --> E["Blank workbook section"]
  E --> F["Check with the completed workbook"]
  F --> G["Gap log: what did I miss and why"]
  G --> H["Teach-back with the slide deck"]
  H --> A
```

Detailed timing is in [system/02-study-schedule.md](system/02-study-schedule.md). The rules behind each step are in [system/01-learn-master-teach.md](system/01-learn-master-teach.md).

---

## 4. Evidence tags (how sure is each claim?)

| Tag | Meaning |
|---|---|
| `[E]` | Established: replicated research or a systematic review/meta-analysis |
| `[Em]` | Emerging: promising, but limited or mixed studies |
| `[X]` | Expert consensus or professional standard (for example CEC or HLPs) |
| `[L]` | Law or regulation (IDEA, Section 504, ADA, FERPA, case law) |
| `[MD]` | Maryland/MCPS-specific: **verify against current MSDE/MCPS documents**, because these change |
| `[I]` | Inference or recommendation from this study system, not a research finding |

---

## 5. Rebuilding the generated files

Edit the Markdown or TSV, never the generated files. Then rebuild:

```bash
cd study/mat-sped
python3 -m venv .venv && . .venv/bin/activate
pip install -r tools/requirements.txt          # genanki, python-pptx
python tools/build.py --check                  # validate only (stdlib, no installs needed)
python tools/build.py                          # write generated/ (anki, slides, workbooks)
python tools/build.py --pack sped-637-inclusion  # one pack only
python -m unittest discover -s tools           # tests for the build tool
```

| Output | Location |
|---|---|
| One Anki deck per pack, plus one combined deck | `generated/anki/` |
| One PowerPoint per pack (16:9) | `generated/slides/` |
| Completed and blank workbook (and practice test) copies | `generated/workbooks/` |

Card IDs are stable. If you re-import an updated deck, Anki keeps your review history for unchanged cards.
The rules for writing new content are in [tools/AUTHORING_GUIDE.md](tools/AUTHORING_GUIDE.md).

---

## 6. Honest limits

| Limit | What to do |
|---|---|
| **The real Towson syllabi are not public.** Packs are built from the official catalog descriptions, CEC/HLP standards, and the Praxis 5355 outline | When you get each syllabus, fill the reconciliation table in that course README. Add any missing topics as new notes and cards |
| **No ready-to-submit assignments.** This is deliberate; see [system/07](system/07-academic-integrity-and-ai.md) | Use the assignment planners plus the ADHD workflow in [system/04](system/04-adhd-assignment-and-writing-workflow.md) |
| **Practice questions are original.** They are not real ETS items, and their difficulty is not calibrated | Use the official ETS practice test once, as a calibration check, about 3 weeks before your test date |
| **`[MD]` items can change** (licensure tests, edTPA vs edTPA Essentials, cut scores) | Confirm with the Towson certification office and MSDE before you register |
| **The study system is not validated for you yet** | Track your own diagnostic and practice scores (system/05). Judge the system by your results |
| **The AI card drafter in system/06 is a spec, not built** | Build it only after you have done one course manually (system/06, milestone 1) |

All sources and the dates they were checked are in [SOURCES.md](SOURCES.md).

---

## Highest-leverage next action

**Action:** Take the Praxis 5355 diagnostic (Form A, Part 1, 60 items, timed, closed-book).
**Where:** `generated/workbooks/praxis-5355--practice-test-form-a-part-1--blank.md`, printed or on screen.
**Produce:** your score by content category (I–IV), plus a gap-log line for each category below 70%.
**Done when:** you know your weakest category, which tells you which Praxis notes to start in the winter bridge sprint.
