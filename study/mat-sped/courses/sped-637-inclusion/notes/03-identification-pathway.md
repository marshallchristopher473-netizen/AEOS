# Module 3 — The Identification Pathway: Child Find, MTSS/RTI, Referral, Evaluation, Eligibility, IEP

> **Course:** SPED 637 · **Praxis 5355:** III, IV · **CEC 2020:** 4, 7 · **HLP:** 4, 5, 6 · **MCPS PGS:** IV · **InTASC:** 6

## Why this matters on Monday morning
Your fall screening data show Priya in grade 2 is at the 8th percentile in oral reading fluency. Her mother asks, "Should she be tested for special education?" The right answer is never "Let's wait and see." You need to know the pathway: what general education does first, when a referral is appropriate, and that a parent can **request an evaluation at any time**.

## Learning targets
- I can sequence the steps from **child find** to an **IEP**.
- I can describe the four essential components of **MTSS/RTI**.
- I can explain why RTI **cannot be used to delay or deny** an evaluation.
- I can list what a legally sound evaluation must include and who decides eligibility.

## Big-picture mind map
```mermaid
mindmap
  root((Identification))
    Child find
      Locate
      Identify
      Evaluate
    MTSS and RTI
      Universal screening
      Tiered instruction
      Progress monitoring
      Data based decisions
    Referral
      Parent request
      School referral
      Prior written notice
    Evaluation
      Informed consent
      Multiple measures
      Native language
      All suspected areas
    Eligibility
      Team with parent
      Two prongs
      SLD exclusions
    IEP
      Within 30 days
      Services begin
```

## Cornell notes

### ❓ What is child find?
- IDEA requires every state and district to **locate, identify, and evaluate** all children with disabilities who may need special education, including children who are homeless, wards of the state, in private schools, highly mobile, or **advancing from grade to grade**. `[L]` (34 CFR 300.111)
- Child find is an **affirmative duty**: the school must act on reasonable suspicion even if parents never ask. `[L]`
- For children under 3, child find connects to **Part C** early intervention. `[L]`

### ❓ What is prereferral intervention, and how does it relate to MTSS?
- **Prereferral intervention**: a school-based problem-solving team (names vary by district, `[MD]` verify your school's team name) helps the teacher try targeted strategies before a special education referral. `[X]`
- **MTSS** (multi-tiered system of supports) is the broader framework; **RTI** (response to intervention) is its academic arm, and **PBIS** is its behavioral arm. `[X]`
- **Four essential components** (National Center on RTI): `[X]`
  1. **Universal screening** of all students, usually three times a year.
  2. **Multi-level prevention system**: Tier 1 core for all, Tier 2 targeted small-group, Tier 3 intensive individualized.
  3. **Progress monitoring** with brief, repeated, valid measures (e.g., curriculum-based measurement).
  4. **Data-based decision making** at every level.
- NCII's **Data-Based Individualization (DBI)** describes how to intensify Tier 3: validated program → progress monitoring → diagnostic data → adaptation → repeat. `[X]`

### ❓ Can a school make a family wait for RTI before evaluating?
- **No.** OSEP Memo 11-07 (2011) states that RTI **cannot be used to delay or deny** an evaluation for a child suspected of having a disability. `[L]`
- A **parent may request an initial evaluation at any time**. The school must either seek consent to evaluate or give **prior written notice** refusing, with reasons and the parent's rights. `[L]` (34 CFR 300.301, 300.503)
- RTI data are **useful evidence** inside an evaluation; they are not a gate in front of it. `[L]`

### ❓ What must a legally sound evaluation include?
- **Informed written parental consent** before the initial evaluation. Consent to evaluate is **not** consent for services. `[L]`
- A **variety of assessment tools and strategies**; **no single measure** determines eligibility or the educational program. `[L]`
- Assessment in **all areas of suspected disability** (academic, cognitive, communication, motor, social-emotional, etc. as relevant). `[L]`
- Tests that are **not racially or culturally discriminatory**, given in the child's **native language** or mode of communication when feasible (roots in **Diana v. State Board of Ed, 1970** and **Larry P. v. Riles, 1979**). `[L]`
- Trained, knowledgeable personnel following test-publisher instructions. `[L]`
- **Timeline:** within **60 days of consent** federally unless the state sets its own; check COMAR for Maryland's rule. `[L]` `[MD]`

### ❓ Who decides eligibility, and how?
- A **group of qualified professionals and the parent** decides, not a single psychologist and not a test score. `[L]` (34 CFR 300.306)
- The group applies the **two-prong test**: a qualifying category **and** a need for specially designed instruction. `[L]`
- A child cannot be found eligible if the determinant factor is **lack of appropriate instruction in reading** (including the essential components), **lack of instruction in math**, or **limited English proficiency**. `[L]`
- **SLD-specific requirements:** data showing the child received appropriate instruction by qualified personnel, **repeated assessments at reasonable intervals** shared with parents, and an **observation** in the learning environment. States may permit RTI-based identification and **may not require** an IQ-achievement discrepancy (IDEIA 2004). `[L]` (34 CFR 300.307–300.311)

### ❓ What happens after eligibility?
1. **IEP meeting within 30 days** of the eligibility determination. `[L]`
2. **Parent consent for initial services**. If the parent refuses, the school may not use due process to override, and it is not in violation of FAPE for not providing services. `[L]`
3. Services start **as soon as possible** after the IEP is developed. `[L]`
4. Every teacher responsible for implementing the IEP must have access to it and know their specific responsibilities. `[L]` (34 CFR 300.323(d))

### ❓ What does the evidence say about RTI as an identification model?
- RTI rests on a strong logic: rule out poor instruction before labeling a child, and catch problems early (Fuchs & Fuchs, 2006). `[X]`
- Tier 2 small-group reading interventions in the early grades have solid evidence of effectiveness. `[E]`
- But a large federal evaluation (Balu et al., 2015, IES) found that **grade 1 students just below the screening cut point who were assigned to interventions scored lower** than similar peers just above it. Implementation quality, timing, and replacing core instruction may explain it. `[Em]`
- **Disproportionality** persists: some groups are over-identified in some categories and under-identified in others, and the causes are debated (bias vs. unequal exposure to risk factors). `[X]`

## How it works: flowchart
```mermaid
flowchart TD
  A["Universal screening flags a student"] --> B["Tier 1 check: is core instruction working for most students?"]
  B --> C["Tier 2 targeted intervention with progress monitoring"]
  C --> D{"Adequate response?"}
  D -- "Yes" --> E["Fade support and keep monitoring"]
  D -- "No" --> F["Tier 3 intensive, individualized via DBI"]
  F --> G{"Suspected disability?"}
  G -- "Yes" --> H["Referral with prior written notice and consent"]
  P["Parent requests evaluation at any time"] --> H
  H --> I["Comprehensive evaluation within the timeline"]
  I --> J{"Category plus need for specially designed instruction?"}
  J -- "Yes" --> K["IEP meeting within 30 days"]
  J -- "No" --> L["Consider 504 or continued MTSS"]
```

## Worked example (fictional student)
**Priya, grade 2.** Fall screening: 8th percentile oral reading fluency, weak phonemic segmentation. English is her first language; attendance is strong.

| Step | What the team does | Reasoning |
|---|---|---|
| 1. Tier 1 check | Compares class data: 70% of the class met benchmark. | Core instruction appears adequate, so the problem is not class-wide. |
| 2. Tier 2 | 30-minute phonics group, 4 days/week; weekly progress monitoring. | Evidence-based, matched to the skill deficit. |
| 3. Week 6 | Her mother asks for an evaluation. | The team **must** respond with consent forms or prior written notice. It does not say, "Finish 12 weeks of RTI first." |
| 4. Evaluation | Uses RTI data, cognitive and language testing, observation, parent input. | Multiple measures; RTI data strengthen the SLD rule-out of inadequate instruction. |
| 5. Eligibility | Team, including the mother, finds SLD (basic reading skills) with need for specially designed instruction. | Both prongs met. |

**Annotation:** The RTI data were valuable *inside* the evaluation. The team's key legal move was honoring the parent's request at week 6. `[L]`

## Exam traps and misconceptions
- **Trap:** "Students must complete all three tiers before referral." → **Correction:** RTI cannot delay or deny an evaluation (OSEP Memo 11-07). `[L]`
- **Trap:** "Consent to evaluate means consent to place." → **Correction:** they are separate consents. `[L]`
- **Trap:** "The school psychologist determines eligibility." → **Correction:** a group of qualified professionals **and the parent** does. `[L]`
- **Trap:** "A low IQ-achievement discrepancy score is required for SLD." → **Correction:** since 2004, states may not require a discrepancy model. `[L]`
- **Trap:** "An English learner who is behind in reading has SLD." → **Correction:** LEP cannot be the determinant factor; evaluate in the native language and consider language acquisition. `[L]`

## PhD extension
- **Theory lineage:** RTI joins **prevention science** (public-health tiers) with **behavioral assessment** (CBM, Deno) and replaced the **IQ-discrepancy** model criticized for a "wait to fail" pattern. `[X]`
- **Evidence quality:** Tier 2 intervention effects are well established; RTI as an **identification** method has weaker validity evidence, with concerns about the reliability of "nonresponse" decisions. `[Em]`
- **Live debate:** Should SLD be identified by **response** to instruction, by a **pattern of strengths and weaknesses** (cognitive processing), or by a hybrid? Experts disagree sharply. `[X]`
- **Open research question:** What combination of screening measures and cut scores minimizes both false positives and false negatives for English learners in grades K–2?

## Learn → Master → Teach
- **Learn:** (1) Name the four essential RTI components. (2) What must a school do if a parent requests an evaluation? (3) Name the three exclusionary "determinant factors."
- **Master:** Draw the identification flowchart from memory and annotate each legal requirement. **Mastery criterion:** includes parent request at any time, consent, 60-day/state timeline, team-with-parent decision, and 30-day IEP meeting.
- **Teach:** Explain RTI to a new grade-level colleague in two minutes. **Hardest colleague question:** "So why do we bother with RTI at all if parents can skip it?"

## Cornell summary
Child find requires schools to actively locate and evaluate children who may have disabilities. MTSS/RTI provides screening, tiered instruction, progress monitoring, and data-based decisions, but it never blocks a parent's request for an evaluation. Evaluations must be comprehensive, nondiscriminatory, and consented to, and eligibility is a team decision that includes parents. After eligibility, the IEP is developed within 30 days and services begin with parental consent.

## Sources
- `[L]` IDEA regulations: 34 CFR 300.111 (child find), 300.300–300.311 (consent, evaluation, eligibility, SLD), 300.323 (IEP timing), 300.503 (prior written notice).
- `[L]` OSEP Memo 11-07 (2011). A Response to Intervention process cannot be used to delay-deny an evaluation for eligibility under IDEA.
- `[L]` Diana v. State Board of Education (1970); Larry P. v. Riles (1979).
- `[X]` Fuchs, D., & Fuchs, L. S. (2006). Introduction to response to intervention: What, why, and how valid is it? *Reading Research Quarterly.*
- `[X]` National Center on Response to Intervention (essential components); National Center on Intensive Intervention (Data-Based Individualization).
- `[Em]` Balu, R., Zhu, P., Doolittle, F., Schiller, E., Jenkins, J., & Gersten, R. (2015). *Evaluation of Response to Intervention Practices for Elementary School Reading.* Institute of Education Sciences.
- `[MD]` COMAR 13A.05.01 (verify Maryland evaluation timelines and team procedures).
