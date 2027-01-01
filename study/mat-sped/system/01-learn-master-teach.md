# 01 — The Learn → Master → Teach System

> **One sentence:** Every idea you study goes through three gates: **Learn** it (get it in),
> **Master** it (get it out, later, in new situations), and **Teach** it (explain it so someone
> else can use it). You move to the next gate only when you pass the current one.

This is the learning system behind every course pack, the Praxis 5355 workbook, and the
AI-tools guide. It is built from the strongest evidence in cognitive and educational psychology,
and each technique is tagged with how strong its evidence is.

**Evidence tags used everywhere in this folder**

| Tag | Meaning |
|---|---|
| `[E]` | **Established:** replicated experiments or meta-analyses |
| `[Em]` | **Emerging:** promising, limited, or mixed evidence |
| `[X]` | **Expert consensus** or professional standard |
| `[L]` | **Law** or regulation |
| `[MD]` | **Maryland/MCPS-specific:** verify the current version |
| `[I]` | **Reasonable inference** or practitioner wisdom, not directly studied |

---

## 1. The system on one page

```mermaid
flowchart LR
  A["LEARN: encode"] --> G1{"Gate 1: same-day closed-book recall 70 percent?"}
  G1 -- "No" --> A
  G1 -- "Yes" --> B["MASTER: retrieve, space, interleave, apply"]
  B --> G2{"Gate 2: delayed recall 90 percent and new scenarios 80 percent?"}
  G2 -- "No" --> R["Gap analysis: find the gap type and fix it"]
  R --> B
  G2 -- "Yes" --> C["TEACH: explain, generate, answer hard questions"]
  C --> G3{"Gate 3: explain without notes and survive 3 why questions?"}
  G3 -- "No" --> R
  G3 -- "Yes" --> D["Mastered: maintain with spaced review"]
```

```mermaid
mindmap
  root((Learn Master Teach))
    Learn
      Preview the mind map
      Pretest yourself
      Cornell notes with cue questions
      Free recall summary
      Make cards
    Master
      Retrieval practice
      Spaced review in Anki
      Interleaved mixed sets
      Blank workbook
      Application scenarios
      Error log
    Teach
      Two minute teach back
      Feynman rewrite
      Explain to a colleague
      One page explainer
      Answer the hardest question
    Maintain
      Anki reviews
      Monthly mixed quiz
      Praxis blueprint review
```

---

## 2. What the research actually supports

You will hear many study "tips." This table keeps only what the evidence supports, and it is
honest about the limits.

| Technique | What it means in practice | Evidence | Key sources |
|---|---|---|---|
| **Retrieval practice** | Close the book and *pull* the answer out: cards, blank workbook, practice questions | `[E]` One of the most robust findings in learning science. It works across ages, materials, and settings, including real classrooms. | Roediger & Karpicke (2006); Dunlosky et al. (2013); Adesope, Trevisan & Sundararajan (2017); Agarwal, Nunes & Blunt (2021) |
| **Spaced practice** | Review the same idea across days and weeks instead of cramming | `[E]` Robust. Longer gaps help longer retention; very roughly, the best gap grows with how long you need to remember. | Cepeda et al. (2006, 2008); Dunlosky et al. (2013) |
| **Interleaving** | Mix problem types (e.g., FBA vs. eligibility vs. law items) in one session | `[E]`/`[Em]` Strongest when you must *tell similar categories apart*, which describes Praxis items. Effects vary by material. | Rohrer & Taylor (2007); Brunmair & Richter (2019) |
| **Worked examples, then fading** | Study a solved example, then complete partially solved ones, then solve alone | `[E]` for novices. It **reverses** for experts (the expertise reversal effect), so fade the support as you improve. | Sweller & Cooper (1985); Kalyuga et al. (2003) |
| **Elaboration and self-explanation** | Ask "why is this true?" and "how does this connect to X?" | `[Em]` Moderate utility; it helps most when you already have some background. | Dunlosky et al. (2013) |
| **Generative learning** (summarizing, mapping, drawing, self-testing, teaching) | Make something new from what you read | `[E]`/`[Em]` Effective when the activity forces you to select, organize, and integrate. Passive copying does not count. | Fiorella & Mayer (2016) |
| **Concept and mind maps** | Build or study a map of how ideas relate | `[E]` Modest-to-moderate benefits over reading or lists, especially when *you* construct the map. | Nesbit & Adesope (2006); Schroeder et al. (2018) |
| **Learning by teaching** | Prepare to teach, then actually explain it | `[Em]`/`[E]` Actually explaining beats only *expecting* to teach. | Fiorella & Mayer (2013) |
| **Interactive > constructive > active > passive** | Rank how you engage: discussing > generating > highlighting > reading | `[Em]` Useful planning framework (ICAP) | Chi & Wylie (2014) |
| **Pretesting** | Try questions *before* you study the material | `[Em]`/`[E]` Wrong guesses before learning can still improve later learning. | Richland, Kornell & Kao (2009) |
| **Metacognitive calibration** | Rate your confidence, then check it against your accuracy | `[E]` Learners routinely overrate their learning after rereading ("illusions of competence"). | Bjork, Dunlosky & Kornell (2013) |
| **Desirable difficulties** | Practice that feels harder (retrieval, spacing, mixing) often produces more durable learning | `[E]` | Bjork (1994) |
| **Mastery learning** | Do not advance until a criterion is met; correct, then retest | `[E]` Positive effects in meta-analyses; Bloom's "2 sigma" figure is an upper-bound claim, not a typical effect. | Bloom (1984); Kulik, Kulik & Bangert-Drowns (1990) |
| **Deliberate practice** | Focused practice on weaknesses with feedback | `[E]` that it helps; `[Em]`/contested on *how much* of expertise it explains | Ericsson, Krampe & Tesch-Römer (1993); Macnamara, Hambrick & Oswald (2014) |
| Rereading, highlighting | Feels productive | `[E]` **Low utility** on its own | Dunlosky et al. (2013) |
| "Learning styles" matching | Teaching to "visual/auditory/kinesthetic" learners | `[E]` **No support** for the matching hypothesis. This is also a common exam distractor. | Pashler et al. (2008) |
| Laptop vs. handwriting | "Handwriting always wins" | `[Em]` **Contested.** The original finding has not replicated cleanly; verbatim transcription is the real problem. | Mueller & Oppenheimer (2014); Morehead, Dunlosky & Rawson (2019) |

**Bottom line** `[E]`: Your study hours should go mostly to **retrieval + spacing + mixing +
application**, not to rereading. Every tool in this folder is built to push you there:
Anki, blank workbooks, scenario items, and teach-backs.

### ADHD-specific evidence (be honest about it)

| Support | Evidence for adults with ADHD |
|---|---|
| Cognitive-behavioral therapy that targets organization, planning, and procrastination | `[E]` Randomized trials show benefit (e.g., Safren et al., 2010) |
| **Implementation intentions** ("If it is 6:30 pm Tuesday, then I open the outline") | `[E]` in the general population (Gollwitzer & Sheeran, 2006); `[Em]` for ADHD specifically |
| External structure: visible task board, timers, checklists, reminders | `[X]` clinical consensus; `[I]` for these exact formats |
| Body doubling (working alongside someone) | `[I]` widely reported, little direct research |
| Pomodoro-style timeboxing | `[I]` plausible; little direct research |
| Medication | A clinical decision for you and your prescriber, outside this guide |

The system below uses these supports in the ADHD-friendly places: short gates, visible
criteria, and timeboxes. See [04 — ADHD Assignment & Writing Workflow](04-adhd-assignment-and-writing-workflow.md).

---

## 3. Gate 1 — LEARN (encode)

**Goal:** get an accurate first version of the idea into memory.
**Time box:** 45–90 minutes per module, split into blocks of 25 minutes or less.

| Step | Do this | Time |
|---|---|---|
| 1. Preview | Look only at the module's **mind map** and **learning targets**. Say what you already know. | 2 min |
| 2. Pretest | Try the module's Anki cards *before* studying them (filter by the module tag, e.g. `m03`). Wrong answers are fine. | 5 min |
| 3. Read with cues | Read the notes **one cue question at a time** (each `### ❓` heading). Cover the notes and answer the cue in your own words. | 25–40 min |
| 4. Flowchart walk | Trace the module flowchart with your finger, out loud: "First…, then…, if…, then…". | 5 min |
| 5. Free recall | Close everything. On blank paper, write or draw everything you remember for 5 minutes. Then check and fix it in a different color. | 10 min |
| 6. Cards | Unsuspend or add 10–15 cards for this module. Delete cards you already know cold. | 5 min |

**Gate 1 criterion:** you answer **≥70%** of the module's Part D retrieval questions (blank
workbook) correctly, **closed-book, the same day**.
Below 70%: redo steps 3–5 on the cue questions you missed only. Do not reread everything.

---

## 4. Gate 2 — MASTER (retrieve, space, interleave, apply)

**Goal:** be able to pull the idea out **later**, **mixed with other ideas**, in **new situations**.

| Practice | Schedule | Tool |
|---|---|---|
| Anki reviews | Daily, 10–20 minutes, no skipped days (catch up in small doses) | `generated/anki/*.apkg` |
| Spaced re-tests | Blank workbook Part D for the module at **+1, +3, +7, +21 days** | `generated/workbooks/*--blank.md` |
| Interleaved sets | Weekly: 20 mixed scenario items from **this course + one older course + Praxis** | Workbook Part E, Praxis practice test |
| Application | One Part E scenario set and one Part F diagram per module | Blank workbook |
| Error log | Every miss goes in Part H with a **gap type** and a **fix** | Workbook Part H, [05 — Gap Analysis](05-gap-analysis-without-technology.md) |

**Gate 2 criteria (all three):**
1. **≥90%** on Part D retrieval questions taken **at least 7 days** after Gate 1.
2. **≥80%** on Part E application scenarios you have not seen before.
3. Your confidence ratings match your accuracy (no "high confidence, wrong" items left unfixed).

---

## 5. Gate 3 — TEACH (explain and generate)

**Goal:** you can explain the idea clearly enough that someone else can use it. This is also
the core professional skill of a special educator: explaining to families, paraeducators,
general educators, and students.

| Step | Do this |
|---|---|
| 1. Two-minute teach-back | Use the module's **Teach** prompt. Record a voice memo without notes. |
| 2. Feynman check | Listen back. Circle every vague word ("stuff," "basically"), every jargon term you did not define, and every gap. Rewrite those parts in plain language. |
| 3. Three "why" questions | Answer the module's "hardest question" plus two more "why?" follow-ups. |
| 4. Audience switch | Explain the same idea twice: once to a **parent** (plain, warm, no acronyms) and once to an **IEP team** (precise, legal, data-based). The workbook's Vocabulary Reference Guide gives both registers. |
| 5. Make an artifact | A one-page explainer, a 3-slide mini-lesson (adapt `slides.md`), or a flowchart drawn from memory. |

**Gate 3 criterion:** without notes, your explanation (a) is accurate, (b) defines every
technical term the first time, (c) includes one example and one non-example, and (d) survives
three "why?" questions. A colleague, or an AI acting as a skeptical student, can check this
against the transfer-task rubric in workbook Part G.

---

## 6. Applying the system to every idea in this thread

You asked to learn, master, and teach **every idea**, including the meta-skills. Here is the
gate evidence for each.

| Idea | Learn: you can… | Master: you can… | Teach: you can… |
|---|---|---|---|
| Course content (12 courses) | answer each module's cue questions | pass delayed and new-scenario criteria per module | give each module's teach-back |
| Praxis 5355 | explain all 4 categories and every outline code | score ≥80% per category on a timed, mixed, full-length form | coach a cohort peer through your error log |
| Learning science (this file) | name the evidence tier of each technique | choose the right technique for a new study problem | explain why rereading feels good but works poorly |
| Note-taking system ([03](03-note-taking-system.md)) | set up a Cornell page with cue questions | turn notes into cards within 24 hours, every time | show a peer your before/after notes |
| ADHD workflows ([04](04-adhd-assignment-and-writing-workflow.md)) | list the six stages | run one assignment end-to-end without a missed stop point | adapt the workflow for a student's IEP organization goal |
| Gap analysis ([05](05-gap-analysis-without-technology.md)) | define the gap types | run a paper gap analysis on your own error log | lead a 20-minute gap analysis with a colleague |
| Building AI tools ([06](06-build-into-ai-tools.md)) | explain the draft → review → decide pattern | specify and evaluate one tool against a golden set | write a one-page design doc others can build from |

---

## 7. Daily and weekly loop (designed for a working MCPS employee)

| When | Do | Minutes |
|---|---|---|
| Every day | Anki reviews (do them before checking your phone) | 10–20 |
| Class days | Cornell notes in class, then a 5-minute free-recall summary that night | 5 |
| 2 weekday blocks | Gate 1 for the next module, or Gate 2 practice | 45 each |
| 1 weekend block | Assignment work using [04](04-adhd-assignment-and-writing-workflow.md), plus one interleaved set | 120 |
| Sunday | Weekly review: gap log, next week's plan, one teach-back | 20 |

Full calendars are in [02 — Study Schedule](02-study-schedule.md).

---

## 8. Sources

Only works cited above; all are real, widely cited publications.

- Adesope, O. O., Trevisan, D. A., & Sundararajan, N. (2017). Rethinking the use of tests: A meta-analysis of practice testing. *Review of Educational Research.* `[E]`
- Agarwal, P. K., Nunes, L. D., & Blunt, J. R. (2021). Retrieval practice consistently benefits student learning: A systematic review of applied research in schools and classrooms. *Educational Psychology Review.* `[E]`
- Bjork, R. A. (1994). Memory and metamemory considerations in the training of human beings. In *Metacognition: Knowing about knowing.* `[E]`
- Bjork, R. A., Dunlosky, J., & Kornell, N. (2013). Self-regulated learning: Beliefs, techniques, and illusions. *Annual Review of Psychology.* `[E]`
- Bloom, B. S. (1984). The 2 sigma problem. *Educational Researcher.* `[Em]`
- Brunmair, M., & Richter, T. (2019). Similarity matters: A meta-analysis of interleaved learning and its moderators. *Psychological Bulletin.* `[E]`
- Cepeda, N. J., et al. (2006). Distributed practice in verbal recall tasks: A review and quantitative synthesis. *Psychological Bulletin.* `[E]`
- Cepeda, N. J., et al. (2008). Spacing effects in learning: A temporal ridgeline of optimal retention. *Psychological Science.* `[E]`
- Chi, M. T. H., & Wylie, R. (2014). The ICAP framework. *Educational Psychologist.* `[Em]`
- Dunlosky, J., Rawson, K. A., Marsh, E. J., Nathan, M. J., & Willingham, D. T. (2013). Improving students' learning with effective learning techniques. *Psychological Science in the Public Interest.* `[E]`
- Ericsson, K. A., Krampe, R. T., & Tesch-Römer, C. (1993). The role of deliberate practice in the acquisition of expert performance. *Psychological Review.* `[E]`
- Fiorella, L., & Mayer, R. E. (2013). The relative benefits of learning by teaching and teaching expectancy. *Contemporary Educational Psychology.* `[Em]`
- Fiorella, L., & Mayer, R. E. (2016). Eight ways to promote generative learning. *Educational Psychology Review.* `[E]`
- Gollwitzer, P. M., & Sheeran, P. (2006). Implementation intentions and goal achievement: A meta-analysis. *Advances in Experimental Social Psychology.* `[E]`
- Kalyuga, S., Ayres, P., Chandler, P., & Sweller, J. (2003). The expertise reversal effect. *Educational Psychologist.* `[E]`
- Kulik, C.-L. C., Kulik, J. A., & Bangert-Drowns, R. L. (1990). Effectiveness of mastery learning programs: A meta-analysis. *Review of Educational Research.* `[E]`
- Macnamara, B. N., Hambrick, D. Z., & Oswald, F. L. (2014). Deliberate practice and performance in music, games, sports, education, and professions: A meta-analysis. *Psychological Science.* `[Em]`
- Morehead, K., Dunlosky, J., & Rawson, K. A. (2019). How much mightier is the pen than the keyboard for note-taking? *Educational Psychology Review.* `[Em]`
- Mueller, P. A., & Oppenheimer, D. M. (2014). The pen is mightier than the keyboard. *Psychological Science.* `[Em]`
- Nesbit, J. C., & Adesope, O. O. (2006). Learning with concept and knowledge maps: A meta-analysis. *Review of Educational Research.* `[E]`
- Pashler, H., McDaniel, M., Rohrer, D., & Bjork, R. (2008). Learning styles: Concepts and evidence. *Psychological Science in the Public Interest.* `[E]`
- Richland, L. E., Kornell, N., & Kao, L. S. (2009). The pretesting effect. *Journal of Experimental Psychology: Applied.* `[Em]`
- Roediger, H. L., & Karpicke, J. D. (2006). Test-enhanced learning. *Psychological Science.* `[E]`
- Rohrer, D., & Taylor, K. (2007). The shuffling of mathematics problems improves learning. *Instructional Science.* `[E]`
- Safren, S. A., et al. (2010). Cognitive behavioral therapy vs relaxation with educational support for medication-treated adults with ADHD and persistent symptoms. *JAMA.* `[E]`
- Schroeder, N. L., Nesbit, J. C., Anguiano, C. J., & Adesope, O. O. (2018). Studying and constructing concept maps: A meta-analysis. *Educational Psychology Review.* `[E]`
- Sweller, J., & Cooper, G. A. (1985). The use of worked examples as a substitute for problem solving in learning algebra. *Cognition and Instruction.* `[E]`
