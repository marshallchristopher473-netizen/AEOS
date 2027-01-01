# Module 4 — Reliability, the Standard Error of Measurement, and Confidence Intervals

> **Course:** SPED 525 · **Praxis 5355:** III · **CEC 2020:** 4 · **HLP:** 4, 5, 6 · **MCPS PGS:** IV · **InTASC:** 6

## Why this matters on Monday morning
Your district uses a standard score of 85 as one piece of evidence in a reading-support decision. **Priya** scored 83. Her mother asks, "If she took it again next week, would she still be below 85?" The honest answer is "maybe not." This module gives you the math to say *how* uncertain a score is, so no team treats an 83 as if it were carved in stone.

## Learning targets
- I can define reliability using the classical model X = T + E.
- I can name and match four types of reliability evidence to the error each one detects.
- I can judge whether a reliability coefficient is high enough for a given decision.
- I can compute a standard error of measurement (SEM) and build 68%, 90%, and 95% confidence intervals.
- I can decide whether the difference between two scores is likely to be real.

## Big-picture mind map
```mermaid
mindmap
  root((Reliability))
    Classical model
      Observed score
      True score
      Error
    Types
      Test retest
      Alternate forms
      Internal consistency
      Interrater
    Standards
      Point nine for eligibility
      Point eight for screening
    SEM
      SD times root of one minus r
      Smaller is better
    Confidence intervals
      Sixty eight percent
      Ninety percent
      Ninety five percent
    Threats
      Short tests
      Restricted range
      Fatigue
      Scoring errors
```

## Cornell notes

### ❓ What is reliability in classical test theory?
- **Classical test theory (CTT):** every observed score (X) = a **true score** (T) + **error** (E). The true score is the average you would get over infinite independent testings; error is random. `[X]`
- **Reliability** is the **consistency** of scores: the proportion of observed-score variance that is true-score variance. A reliability of .90 means about 90% of score variance reflects real differences and 10% reflects error. `[X]`
- Reliability is a property of **scores in a population and a use**, not of the test forever. The *Standards* (2014) call it "reliability/precision." `[X]`

### ❓ How good is good enough?
- Reliability coefficients range from 0 to 1. A widely taught rule of thumb (Salvia, Ysseldyke, and colleagues): `[X]`
  - **≥ .90** for important decisions about **individuals** (eligibility, placement).
  - **≥ .80** for **screening** decisions.
  - **≥ .60** for **group** data used for administrative or research purposes.
- So a subtest with reliability .78 should **not** carry weight in an eligibility decision on its own. Composite scores are usually more reliable than subtests because they contain more items. `[X]`

### ❓ What are the four main types of reliability evidence?

| Type | Procedure | Error source it detects |
|---|---|---|
| **Test-retest** (stability) | Same test, same people, two occasions | Changes over **time** (mood, health, practice) |
| **Alternate (parallel) forms** (equivalence) | Two equivalent forms, same people | Differences in **item sampling** between forms |
| **Internal consistency** | One administration; split-half with the Spearman-Brown correction, or coefficient alpha / KR-20 | Inconsistency **among items** |
| **Interrater (interscorer)** | Two or more scorers rate the same performance | Differences between **scorers** |

- **Spearman-Brown** corrects a split-half correlation up to full length: r_full = 2r_half ÷ (1 + r_half). A half-test r of .70 becomes .82. `[X]`
- **KR-20** is for right/wrong items; **coefficient alpha** works for items with multiple score points. `[X]`
- **Interrater** reliability matters for anything judged: writing samples, observations, open-ended items. Report **percent agreement** (agreements ÷ total × 100) and, ideally, **Cohen's kappa**, which corrects for chance: κ = (observed agreement − chance agreement) ÷ (1 − chance agreement). `[X]`
- In single-case research, interobserver agreement of at least 80% is a common minimum standard. `[X]`

### ❓ What is the standard error of measurement (SEM)?
- The **SEM** estimates how much observed scores would vary around a person's true score if they were tested repeatedly. It is the SD of the error distribution. `[X]`
- **SEM = SD × √(1 − r)**, where SD is the scale's standard deviation and r is the reliability coefficient. `[X]`
- Higher reliability → smaller SEM → narrower confidence interval. `[X]`

| Reliability (SD = 15) | √(1 − r) | SEM |
|---|---|---|
| .96 | .20 | 3.0 |
| .91 | .30 | 4.5 |
| .84 | .40 | 6.0 |
| .75 | .50 | 7.5 |

### ❓ How do you build and interpret a confidence interval?
- A **confidence interval (CI)** is a band around the observed score likely to contain the true score. `[X]`
- **CI = observed score ± (z multiplier × SEM).** Multipliers: **68% → 1.00**; **90% → 1.645**; **95% → 1.96**. `[X]`
- Interpretation in plain words: "If we could test Priya many times, about 95 of 100 bands built this way would capture her true score." In practice: "Her true score is very likely between __ and __." `[X]`
- Many manuals center the CI on the **estimated true score** rather than the observed score, which pulls the band toward the mean (**regression toward the mean**): estimated true score = M + r(X − M). That is why a manual's CI can look lopsided. Always use the manual's table when one exists. `[X]`

### ❓ When is a difference between two scores real?
- Each score carries error, so a **difference** carries more. **SE of the difference: SEdiff = SD × √(2 − r₁ − r₂).** `[X]`
- A difference is statistically reliable at the 95% level if it exceeds **1.96 × SEdiff**. Most manuals provide **critical value** tables for index comparisons; use them. `[X]`
- Statistically significant is not the same as **unusual**: manuals also report **base rates** (how often a difference that size occurs in the norm group). Large discrepancies between indexes are common in typical children. `[E]`

### ❓ What lowers reliability in real testing?
- **Short tests** (fewer items, more error). `[X]`
- **Restricted range** in the sample (a narrow group shrinks correlations). `[E]`
- **Long retest intervals** and real development between testings. `[X]`
- **Examiner and scoring errors.** Studies of completed protocols repeatedly find clerical and scoring mistakes, some large enough to change a composite score. `[E]`
- **Student factors:** fatigue, anxiety, illness, low effort, medication changes. `[X]`
- **CBM-specific:** a single probe is less reliable than the median of three, and slopes based on few data points are unstable; research suggests needing many weeks of data before trusting a slope. `[E]`

## How it works: flowchart
```mermaid
flowchart TD
  A["Find the observed score and the scale SD"] --> B["Find the reliability coefficient in the manual for this age and score"]
  B --> C{"Is reliability at least .90 for an individual decision?"}
  C -- "No" --> D["Treat the score as supporting evidence only"]
  C -- "Yes" --> E["Compute SEM = SD times square root of 1 minus r"]
  D --> E
  E --> F["Choose confidence level: 68, 90, or 95 percent"]
  F --> G["Multiply SEM by 1.00, 1.645, or 1.96"]
  G --> H["Add and subtract from the score, or use the manual table"]
  H --> I{"Does the band cross a decision cut point?"}
  I -- "Yes" --> J["Do not decide from this score alone; gather more data"]
  I -- "No" --> K["Report the band with the score and percentile"]
```

## Worked example (fictional student)
**Priya** earned a reading composite of **82** (M 100, SD 15). The manual reports reliability **r = .91** at her age.

1. **SEM** = 15 × √(1 − .91) = 15 × √.09 = 15 × 0.30 = **4.5**.
2. **68% CI:** 82 ± 4.5 → **77.5 to 86.5**.
3. **90% CI:** 82 ± (1.645 × 4.5 = 7.4) → **74.6 to 89.4**.
4. **95% CI:** 82 ± (1.96 × 4.5 = 8.8) → **73.2 to 90.8**, reported as **73–91**.
5. **Decision check:** the district's cut point is 85. All three bands **include 85**, so the team cannot be confident she is truly below it. The score is consistent with a true score in the low-average or below-average range.
6. **Difference check:** Priya's math composite is 96 (r = .88). SEdiff = 15 × √(2 − .91 − .88) = 15 × √.21 ≈ **6.9**. Critical difference = 1.96 × 6.9 ≈ **13.5**. The actual difference is 96 − 82 = **14**, so it is just beyond the critical value: probably a real difference, but check the manual's base-rate table before calling it unusual.

**Annotation:** The math is not the point; the **humility** is. A family-friendly version: "Priya's reading score is 82. Because no test is perfect, her true reading skill is very likely somewhere between 73 and 91, which ranges from below average to the low end of average." `[I]`

## Exam traps and misconceptions
- **Trap:** "Reliability means the test measures what it should." → **Correction:** That is **validity**. Reliability is consistency; a test can be reliably wrong.
- **Trap:** "A 95% CI means there is a 95% chance this child's true score is in this band." → **Correction:** Strictly, 95% of bands built this way would capture the true score; in practice say "very likely between."
- **Trap:** "Higher reliability gives a wider CI." → **Correction:** Higher reliability gives a **smaller** SEM and a **narrower** CI.
- **Trap:** "Any difference between two index scores is meaningful." → **Correction:** Compare with the critical value (SEdiff) **and** the base rate.
- **Trap:** "Percent agreement is enough for interrater reliability." → **Correction:** It ignores chance agreement; kappa corrects for it.

## PhD extension
- **Theory lineage:** CTT (Spearman, early 1900s) assumes one SEM for everyone. **Generalizability theory** (Cronbach and colleagues, 1972) separates multiple error sources (raters, occasions, items) at once. **Item response theory** gives a **conditional SEM** that varies by score level, usually larger at the extremes, exactly where special education decisions are made. `[X]`
- **Evidence quality:** Coefficient alpha is often reported as if it proved unidimensionality; it does not. Sijtsma (2009) and others argue for alternatives such as omega. `[E]`
- **Live debate:** Should eligibility rules use **bright-line cut scores** at all? Measurement scholars argue that any fixed cut applied to a single fallible score will misclassify students near the line; legal systems prefer bright lines for consistency. `[X]` / `[I]`
- **Open question:** How many CBM data points, under what conditions, are enough to make a **high-stakes** decision from a slope?

## Learn → Master → Teach
- **Learn:** (1) Write the SEM formula. (2) What are the 68/90/95 multipliers? (3) Which reliability type detects scorer differences?
- **Master:** A scaled score of 7 (SD 3) has reliability .81. Build the 90% CI. **Mastery criterion:** SEM ≈ 1.31; 90% CI ≈ 7 ± 2.15 → **4.8 to 9.2**, with a one-sentence plain-language interpretation.
- **Teach:** In 2 minutes, explain to a general educator why "she missed the cut by 2 points" is not a strong argument. **Hardest colleague question:** "If every score has error, how can we ever make a decision?"

## Cornell summary
Every test score is a true score plus error, and reliability tells you how much of the score is signal. Different reliability types catch different errors: time, forms, items, and scorers. The SEM converts reliability into score points, and a confidence interval shows the band where the true score probably lies. When a band crosses a cut point, gather more data instead of deciding from that one score.

## Sources
- `[X]` AERA, APA, & NCME (2014). *Standards for Educational and Psychological Testing* (Chapter on reliability/precision and errors of measurement).
- `[X]` Salvia, J., Ysseldyke, J. E., & Witmer, S. *Assessment in Special and Inclusive Education* (reliability standards for decisions).
- `[X]` Cronbach, L. J., Gleser, G. C., Nanda, H., & Rajaratnam, N. (1972). *The Dependability of Behavioral Measurements.*
- `[E]` Sijtsma, K. (2009). On the use, the misuse, and the very limited usefulness of Cronbach's alpha. *Psychometrika.*
