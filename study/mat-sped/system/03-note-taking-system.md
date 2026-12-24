# 03 — The Note-Taking System: Cue → Map → Card

> **One sentence:** Notes are not a record of what you heard. They are **questions you will
> answer later**, a **map** of how ideas connect, and the **raw material for cards**.

Why this design: copying words into notes is low-value `[E]` (Dunlosky et al., 2013). What
predicts learning is **generative processing** (selecting, organizing, connecting) and **later
retrieval** `[E]` (Fiorella & Mayer, 2016; Roediger & Karpicke, 2006). The Cornell format has
little direct research of its own `[Em]`, so here it is used as a container that *forces*
generation and retrieval: the cue column becomes your self-test.

---

## 1. The system at a glance

```mermaid
flowchart TD
  A["BEFORE class: copy the module's cue questions onto your page"] --> B["DURING: notes in your own words under each cue; mark symbols"]
  B --> C["WITHIN 24 HOURS: 5-minute free-recall summary from memory"]
  C --> D["Check summary against notes; fix in a second color"]
  D --> E["Turn each cue into 1 to 3 Anki cards, or check the pack's cards"]
  E --> F["Draw or update the module mind map from memory"]
  F --> G["WEEKLY: one-page module map and gap log"]
```

```mermaid
mindmap
  root((Cue Map Card))
    Cue
      Questions before content
      Cover and answer
      Becomes self test
    Notes
      Own words
      Examples and non examples
      Symbols
    Map
      Mind map for concepts
      Flowchart for processes
      Draw from memory
    Card
      One idea per card
      Within 24 hours
      Delete what you know cold
    Summary
      Three sentences
      Plain language
      Written from memory
```

---

## 2. The page layout (paper or digital)

```
┌───────────────────────────────────────────────────────────────┐
│ Course · Module # · Date · Source (lecture / reading / video) │
├───────────────┬───────────────────────────────────────────────┤
│ CUES          │ NOTES                                          │
│ (questions)   │ • your own words, short phrases                │
│               │ • example ✔ / non-example ✘                    │
│ ❓ What is    │ • symbols in the margin                        │
│   SDI?        │                                                │
│ ❓ How is it  │                                                │
│   different   │                                                │
│   from an     │                                                │
│   accomm.?    │                                                │
├───────────────┴───────────────────────────────────────────────┤
│ SUMMARY (written from memory, 3 sentences, plain language)    │
└───────────────────────────────────────────────────────────────┘
```

**Cue column first.** Every module notes file in this folder already lists its cue questions
as `### ❓` headings. Copy them in **before** class or reading. You will then listen *for
answers*, which is active processing `[I]`.

### Symbol legend (use the same symbols in every course)

| Symbol | Means | Later you will… |
|---|---|---|
| ❓ | I'm confused | Ask in class or check the module notes within 24 hours |
| ⭐ | Likely on an exam or the Praxis | Make sure a card exists |
| ⚖️ | Law, regulation, or court case | Add it to the law cards (`law` tag) |
| 📊 | Data or assessment idea | Connect it to SPED 525 / Praxis III |
| 🏫 | MCPS / my classroom application | Try it this week |
| 🔁 | Connects to another course | Write the link in the margin, e.g. "🔁 607 M04 FBA" |
| ⚠️ | Common misconception or myth | Add a "trap" card |

---

## 3. The 24-hour rule (the most important habit)

Forgetting is steepest in the first day `[E]`. Within 24 hours of class or reading:

1. **Free recall (5 minutes):** close the notes and write a 3-sentence summary on a blank
   space (the bottom box).
2. **Fix (3 minutes):** open the notes and correct or add in a different color.
   *The colored ink marks exactly where your gaps are.*
3. **Cards (5 minutes):** for each cue, check whether the pack's `cards.tsv` already covers it.
   If not, add 1–3 cards (rules below).
4. **Map (2 minutes):** redraw the module mind map **from memory**, then compare.

Total: **15 minutes**. If you can do only one thing, do step 1.

---

## 4. Card-making rules (minimum information principle) `[X]`

| Rule | Bad card | Good card |
|---|---|---|
| One idea per card | "Describe IDEA" | "Which IDEA principle requires that SWD be educated with nondisabled peers to the maximum extent appropriate?" → **LRE** |
| Ask for the discrimination you need | "What is an accommodation?" | "Changes **how** a student learns or shows learning, without changing **what** is measured → accommodation or modification?" |
| Use scenarios for application | "Define function of behavior" | "Each time Ana's worksheet appears she tears it up and is sent to the hall. The most likely function?" → **escape/avoidance** |
| Keep backs short | A paragraph | ≤50 words; one example |
| Add the *why* | "Endrew F. year?" | "Why did Endrew F. (2017) matter for IEP goals?" → The IEP must be reasonably calculated for **appropriate progress in light of the child's circumstances**, which is more than *de minimis* benefit. |

---

## 5. Diagrams: when to draw which

| If the idea is… | Draw… | Example |
|---|---|---|
| A **concept with parts** | **Mind map** (center → branches → leaves) | The 13 IDEA categories grouped by high and low incidence |
| A **process with steps or decisions** | **Flowchart** (boxes → arrows → diamonds for decisions) | Referral → evaluation → eligibility → IEP |
| A **comparison** | **T-chart or table** | Section 504 vs IDEA |
| A **cause–effect chain** | **Arrow chain** | Antecedent → behavior → consequence |
| A **hierarchy of terms** | **Vocabulary tree** (workbook Part B) | Assessment → formal/informal → norm/criterion-referenced… |

Hand-drawn is fine; the value is in **constructing** the map `[E]` (Nesbit & Adesope, 2006).

---

## 6. Course start: the syllabus reconciliation (20 minutes, once per course)

Each course README has a **reconciliation table**, because the real syllabus is not public:

1. List the syllabus's weekly topics or textbook chapters in the left column.
2. Match each one to a module here. The middle column holds a best guess; correct it.
3. Anything in your syllabus with **no matching module** → write it in the gap column. Make
   notes for it with the same Cornell template, and add cards.
4. Anything **here but not in your syllabus** → keep it if it is tagged `praxis:`; otherwise
   it is optional.

---

## 7. Digital or paper?

Either works. The risk with typing is **verbatim transcription** `[Em]` (Mueller & Oppenheimer,
2014; the size of the effect is contested). If you type, **never copy slides**. Write only
answers to cue questions, in your own words. Keep one notebook (paper or a single digital
notebook) per course, plus one "Praxis gap log" notebook for the whole program.

---

## 8. Learn → Master → Teach this system

- **Learn:** set up one Cornell page for SPED 641 Module 1, with its cue questions copied in.
- **Master:** for one full 7-week course, do the 24-hour rule after **every** class, tracked
  with a checkmark row in your planner. Criterion: ≥90% of class days checked.
- **Teach:** show a cohort peer one before-and-after page (notes, then the colored-ink fixes)
  and explain why the summary is written **from memory**.

## Sources
- Dunlosky, J., et al. (2013). *Psychological Science in the Public Interest.* `[E]`
- Fiorella, L., & Mayer, R. E. (2016). *Educational Psychology Review.* `[E]`
- Mueller, P. A., & Oppenheimer, D. M. (2014). *Psychological Science.* `[Em]`
- Nesbit, J. C., & Adesope, O. O. (2006). *Review of Educational Research.* `[E]`
- Roediger, H. L., & Karpicke, J. D. (2006). *Psychological Science.* `[E]`
