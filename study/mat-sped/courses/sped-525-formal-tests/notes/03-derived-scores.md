# Module 3 — Derived Scores: z, T, Standard Scores, Scaled Scores, Percentile Ranks, Stanines, and NCEs

> **Course:** SPED 525 · **Praxis 5355:** III · **CEC 2020:** 4 · **HLP:** 4, 5 · **MCPS PGS:** IV · **InTASC:** 6

## Why this matters on Monday morning
A psychoeducational report lists a reading **standard score of 78**, a working-memory **scaled score of 6**, a teacher-rated hyperactivity **T-score of 65**, and an old report that says the student "reads at a 2.3 grade level." These four numbers live on four different rulers. In this module you learn to put them all on **one ruler** (the z-score) so you can compare them honestly and explain them to a family.

## Learning targets
- I can explain why raw scores need to be transformed before they can be interpreted.
- I can convert any score among z, T, standard score (M 100, SD 15), scaled score (M 10, SD 3), percentile rank, stanine, and NCE.
- I can state what a percentile rank means and what it does not mean.
- I can explain at least four reasons age and grade equivalents mislead.
- I can read descriptive classification labels and note that they vary by publisher.

## Big-picture mind map
```mermaid
mindmap
  root((Derived scores))
    Raw score
      Items correct
      No meaning alone
    Standard scores
      z mean zero
      T mean fifty
      Standard score mean one hundred
      Scaled score mean ten
      NCE mean fifty
    Percentile rank
      Percent scoring at or below
      Ordinal
    Stanine
      Nine bands
      Half SD wide
    Developmental scores
      Age equivalent
      Grade equivalent
      Misleading
    Labels
      Vary by test
      Use with the number
```

## Cornell notes

### ❓ What is a raw score, and why can't you interpret it alone?
- A **raw score** is the number of items correct or points earned. A raw score of 34 means nothing until you know how many items there were, how hard they were, and how peers scored. `[X]`
- **Derived scores** transform raw scores using the **norm group's** distribution, so a score tells you the student's relative standing. `[X]`

### ❓ What is a z-score?
- **z = (X − M) ÷ SD.** It tells you how many standard deviations a score lies above (+) or below (−) the mean. The z scale has a mean of 0 and an SD of 1. `[X]`
- The z-score is the **master key**: every other standard score is just z, multiplied and shifted. `[X]`

### ❓ What are the common standard-score scales?

| Scale | Mean | SD | Formula from z | Where you see it |
|---|---|---|---|---|
| **z-score** | 0 | 1 | z | Research, conversions |
| **T-score** | 50 | 10 | 50 + 10z | Behavior rating scales (e.g., BASC-3), some subtests |
| **Standard score (SS)** | 100 | 15 | 100 + 15z | IQ, index, and achievement composites |
| **Scaled score** | 10 | 3 | 10 + 3z | Wechsler and CELF subtests |
| **NCE** | 50 | 21.06 | 50 + 21.06z | Program evaluation (historically Title I) |

- Reverse formula, any scale: **z = (score − scale mean) ÷ scale SD.** `[X]`

### ❓ What does a percentile rank mean, and not mean?
- A **percentile rank (PR)** is the percent of students in the norm group who scored **at or below** a given score. PR 16 means the student scored as well as or better than 16% of same-age peers. `[X]`
- A PR is **not** a percent correct. A student can answer 70% of items correctly and be at the 10th percentile. `[X]`
- Percentile ranks are **ordinal**, with unequal units: near the middle a few raw-score points move the PR a lot; in the tails they move it very little. Do not average or subtract PRs. `[X]`
- Landmarks: z −2 → PR 2; z −1 → PR 16; z −0.67 → PR 25; z 0 → PR 50; z +0.67 → PR 75; z +1 → PR 84; z +2 → PR 98. `[X]`

### ❓ What are stanines and NCEs?
- **Stanine** ("standard nine"): a 1–9 scale, mean 5, SD about 2. Each band except 1 and 9 is **0.5 SD wide**. Approximate percent of students in stanines 1 through 9: **4, 7, 12, 17, 20, 17, 12, 7, 4**. Stanines are coarse, which reduces over-interpretation of small differences. `[X]`
- **Normal curve equivalent (NCE):** an equal-interval scale from 1 to 99, mean 50, SD 21.06. NCEs match percentile ranks at exactly **1, 50, and 99**, and nowhere else. Because NCEs are equal-interval, they can be averaged for program evaluation. `[X]`

### ❓ How do you convert between scores? The master recipe
1. Convert the score you have to **z**: z = (score − mean) ÷ SD.
2. Convert z to the target scale: target = target mean + (target SD × z).
3. For a **percentile rank**, look up z in a normal-curve table (or use the landmarks above).
4. For a **stanine**, find the band: below −1.75 = 1; −1.75 to −1.25 = 2; −1.25 to −0.75 = 3; −0.75 to −0.25 = 4; −0.25 to +0.25 = 5; then symmetric upward to 9.
5. **Round at the end, not in the middle.** `[X]`

Quick reference conversion table (normal-curve values):

| z | SS (100/15) | Scaled (10/3) | T (50/10) | PR | Stanine | NCE |
|---|---|---|---|---|---|---|
| −2.0 | 70 | 4 | 30 | 2 | 1 | 8 |
| −1.5 | 78 (77.5) | 5.5 | 35 | 7 | 2 | 18 |
| −1.0 | 85 | 7 | 40 | 16 | 3 | 29 |
| −0.67 | 90 | 8 | 43 | 25 | 4 | 36 |
| 0 | 100 | 10 | 50 | 50 | 5 | 50 |
| +0.67 | 110 | 12 | 57 | 75 | 6 | 64 |
| +1.0 | 115 | 13 | 60 | 84 | 7 | 71 |
| +2.0 | 130 | 16 | 70 | 98 | 9 | 92 |

### ❓ Why do age and grade equivalents mislead?
A **grade equivalent (GE)** of 3.5 means: "this raw score equals the **median** raw score of norm-group students in the fifth month of Grade 3." It does **not** mean the student "reads like a third grader." `[X]`
1. **Interpolated and extrapolated.** Norm groups are tested at only a few points in the year; many GEs are estimated, not observed. `[X]`
2. **Unequal units.** A one-year GE gap means a large raw-score difference in Grade 1 and a tiny one in Grade 8. `[X]`
3. **Ordinal.** You cannot average or subtract them meaningfully. `[X]`
4. **Different content.** A fifth grader with a GE of 3.2 did not take the Grade 3 test; they got some fifth-grade items right. The GE does not tell you their instructional level. `[X]`
5. **Not comparable across tests or subjects**, because each test's norms differ. `[X]`
6. **Exaggerate small differences** and invite false "years behind" statements. Many test manuals and measurement experts warn against using them for decisions. `[X]`
- Use standard scores and percentile ranks for decisions; use criterion-referenced data to find instructional level. `[X]`

### ❓ How do descriptive labels like "Low Average" work?
- Publishers attach verbal labels to score ranges, but the **cut points and words differ by test**. On one test 85–115 is "Average"; another labels 90–109 "Average" and 80–89 "Low Average." `[X]`
- Always report the **number, the percentile rank, and the confidence interval** alongside the label, and name the label system you used. `[X]`

## How it works: flowchart
```mermaid
flowchart TD
  A["Start with the score you have"] --> B{"Is it a raw score?"}
  B -- "Yes" --> C["Use the norm tables for age or grade to get a standard score"]
  B -- "No" --> D["Identify the scale mean and SD"]
  C --> D
  D --> E["Compute z = score minus mean, divided by SD"]
  E --> F{"Which target do you need?"}
  F -- "Another standard score" --> G["Target mean plus target SD times z"]
  F -- "Percentile rank" --> H["Look up z in a normal curve table"]
  F -- "Stanine" --> I["Find the half SD band"]
  G --> J["Report number, percentile, confidence interval, and label system"]
  H --> J
  I --> J
```

## Worked example (fictional student)
**Marcus**, age 10, has four scores from different tools. Put them on one ruler.

| Score as reported | Step 1: z | Step 2: SS equivalent | PR (approx.) | Stanine | Plain meaning |
|---|---|---|---|---|---|
| Reading composite SS **78** | (78 − 100) ÷ 15 = **−1.47** | 78 | **7** | 2 | Scored as well as or better than about 7 in 100 same-age peers |
| Working memory scaled **6** | (6 − 10) ÷ 3 = **−1.33** | 100 + 15(−1.33) = **80** | **9** | 2 | Similar standing to reading |
| Teacher-rated hyperactivity T **65** | (65 − 50) ÷ 10 = **+1.5** | — | **93** | 8 | Rated **more** active than about 93% of peers; on clinical scales, high = concern |
| Math class test raw 22 (class M 30, SD 5) | (22 − 30) ÷ 5 = **−1.6** | — | **5** (local) | 2 | Low compared with **this class only** |

**Further conversions for the reading score:** T = 50 + 10(−1.47) = **35.3**; scaled = 10 + 3(−1.47) = **5.6**; NCE = 50 + 21.06(−1.47) ≈ **19**.

**Annotation:** The T-score of 65 is the trap. On a behavior **clinical** scale, a *high* T-score signals concern; on an **adaptive** scale, a *low* one does. Direction depends on what the scale measures. The math score uses **local** norms from one class, so it describes Marcus's standing in that class only. `[I]`

## Exam traps and misconceptions
- **Trap:** "PR 40 means the student got 40% correct." → **Correction:** It means the student scored at or above 40% of the norm group.
- **Trap:** "A GE of 2.3 means the student should be taught with Grade 2 materials." → **Correction:** GEs do not indicate instructional level; use criterion-referenced or informal reading inventory data.
- **Trap:** "NCE 30 = PR 30." → **Correction:** NCEs equal PRs only at 1, 50, and 99.
- **Trap:** "A higher T-score is always better." → **Correction:** On clinical behavior scales, higher means more problems.
- **Trap:** "A drop from PR 50 to PR 40 is as big as from PR 10 to PR 1." → **Correction:** PRs are ordinal; the second drop is far larger in standard-score units.

## PhD extension
- **Theory lineage:** Classical norm-referencing assumes a fixed, representative norm group. **Item response theory (IRT)** scales, such as the Woodcock-Johnson W score and Relative Proficiency Index, place persons and items on the same scale and allow criterion-like statements ("expected to succeed at 90% on tasks peers do at 90%"). `[X]`
- **Evidence quality:** Population IQ-type scores rose across the 20th century (the **Flynn effect**), so **old norms inflate scores**. This matters at eligibility cut points, as in intellectual disability decisions. `[E]`
- **Live debate:** Should IEP goals be written in standard scores ("will increase reading SS from 78 to 85")? Critics note standard scores are **relative**: a student can learn a lot while the SS stays flat because peers also grow. Progress-monitoring metrics such as CBM slope are usually preferred. `[X]` / `[I]`
- **Open question:** Would families understand scores better if reports led with **proficiency-referenced** statements (what the student can do) instead of norm-referenced rank?

## Learn → Master → Teach
- **Learn:** (1) Write the formula for z. (2) What is the mean and SD of a scaled score? (3) Give three reasons grade equivalents mislead.
- **Master:** Convert a standard score of 88 to z, T, scaled, PR, and stanine. **Mastery criterion:** all five correct (z −0.8; T 42; scaled 7.6; PR ≈ 21; stanine 3).
- **Teach:** In 2 minutes, explain to a parent why "reads at a 2.3 grade level" is not the best way to describe their fifth grader. **Hardest colleague question:** "Parents understand grade levels. Isn't refusing to use them just jargon gatekeeping?"

## Cornell summary
Raw scores mean little until they are compared with a norm group. The z-score is the master key: subtract the mean, divide by the SD, then rescale to T, standard, scaled, or NCE scores. Percentile ranks describe relative standing but are ordinal, and stanines are coarse bands. Age and grade equivalents are interpolated, ordinal, and easily misread, so use standard scores, percentile ranks, and confidence intervals instead.

## Sources
- `[X]` AERA, APA, & NCME (2014). *Standards for Educational and Psychological Testing.*
- `[X]` Salvia, J., Ysseldyke, J. E., & Witmer, S. *Assessment in Special and Inclusive Education* (widely used text; multiple editions).
- `[E]` Flynn, J. R. (1987). Massive IQ gains in 14 nations: What IQ tests really measure. *Psychological Bulletin.*
- `[X]` Reynolds, C. R., & Kamphaus, R. W. (2015). *BASC-3* manual (score-direction conventions for clinical vs adaptive scales).
