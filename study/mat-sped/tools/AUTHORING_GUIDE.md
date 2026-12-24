# Authoring Guide — how every course pack is built

This is the contract every course pack follows. It serves three readers:
the person studying (so every pack feels the same), anyone (human or AI)
adding content (so `build.py` can turn it into decks, cards, and workbooks),
and a future AEOS course module (so the content is machine-readable).

---

## 1. Pack folder layout

```
study/mat-sped/courses/<slug>/
  pack.json        metadata used by build.py
  README.md        course map: what it is, modules, syllabus reconciliation, assignment planners
  notes/01-<topic>.md … notes/08-<topic>.md   one file per chapter/module
  slides.md        the chapter presentations (one section per module)
  cards.tsv        Anki cards (front<TAB>back<TAB>tags)
  workbook.md      completed workbook SOURCE (answers marked; build makes blank + completed copies)
```

`pack.json` example:

```json
{ "slug": "sped-641-methods-of-instruction",
  "title": "SPED 641 — Methods of Instruction for Students with Disabilities",
  "deck": "MAT-SPED::04 Mini 2027::SPED 641 Methods of Instruction",
  "order": 4 }
```

Run `python study/mat-sped/tools/build.py --check --pack <slug>` after writing.
It must print `OK`.

---

## 2. Non-negotiable accuracy rules

1. **No invented syllabus facts.** Towson syllabi are not public. Never claim a
   specific textbook, chapter number, page, due date, point value, or assignment
   as "the" Towson requirement. Say "commonly assigned" or "typical" and point
   the reader to the syllabus reconciliation table.
2. **No fabricated citations.** Cite only works you are certain exist
   (author, year, title). No DOIs, URLs, page numbers, or exact effect sizes
   unless certain. If unsure, describe the idea without a citation.
3. **Evidence tags** on every substantive claim in notes:
   - `[E]` established: replicated research or meta-analysis
   - `[Em]` emerging: promising, limited, or mixed evidence
   - `[X]` expert consensus or professional standard (CEC, IDA, NCII…)
   - `[L]` law or regulation (name it: IDEA §, COMAR, case name)
   - `[MD]` Maryland- or MCPS-specific: **verify the current version**
   - `[I]` reasonable inference or practitioner wisdom, not directly studied
4. **Fictional students only.** Use invented first names, no last names, no
   real schools. Data in examples is synthetic.
5. **Laws and dates come from the fact sheet** (section 7). Do not contradict it.
   Do not add Maryland or MCPS specifics that are not on the fact sheet unless
   you mark them `[MD]` and phrase them as "verify".
6. **Show the debate.** "PhD level" means naming the theory, the evidence quality,
   the critique, and the open question, not just using longer words.

---

## 3. Module notes: `notes/NN-topic.md`

Six to eight modules per course. Each module is roughly 900–1,500 words, plus diagrams.
Use this exact section order (the headings matter: they are the Cornell "cue"
column and are turned into retrieval practice):

```markdown
# Module N — <Title>

> **Course:** SPED 641 · **Praxis 5355:** II.A.3, III.B.2 · **CEC 2020:** 5.1, 5.2 · **HLP:** 16, 12 · **MCPS PGS:** II, IV

## Why this matters on Monday morning
2–4 sentences: a concrete MCPS-style classroom moment.

## Learning targets
- I can … (3–5 observable targets)

## Big-picture mind map
```mermaid
mindmap
  root((Topic))
    Branch one
      Leaf
    Branch two
```

## Cornell notes
### ❓ <Cue question 1>
Notes with evidence tags …
### ❓ <Cue question 2>
…  (6–10 cue questions per module)

## How it works: flowchart
```mermaid
flowchart TD
  A["Step one"] --> B{"Decision?"}
  B -- "Yes" --> C["Action"]
  B -- "No" --> D["Other action"]
```

## Worked example (fictional student)
A short, annotated case showing the skill done well: the reasoning, not just the answer.

## Exam traps and misconceptions
- Trap → correction (3–6 items)

## PhD extension
- Theory lineage, evidence quality, live debates, and one open research question.

## Learn → Master → Teach
- **Learn:** 3 retrieval questions (no peeking)
- **Master:** one application task plus its mastery criterion
- **Teach:** a 2-minute explanation prompt plus the hardest question a colleague would ask

## Cornell summary
3–4 sentences in plain language.

## Sources
- Evidence-tagged list of the works referenced (only real, certain works).
```

### Mermaid rules (so GitHub renders the diagrams)
- **Mind maps:** node text is plain words only. **No** `( ) [ ] { } " : ;`
  or other punctuation inside node text, because brackets change node shapes
  and break parsing. Use a two-space indent per level. One `root((Name))` only.
- **Flowcharts:** always quote labels: `A["Label text"]`, `B{"Question?"}`.
  Never put a `"` inside a label. Edge labels: `-- "text" -->`.
  Do not use `{{ }}` hexagons.
- Keep each diagram to at most 25 nodes.

---

## 4. `slides.md`: the chapter presentations

```
---
marp: true
title: SPED 641 — Methods of Instruction
paginate: true
---
# SPED 641 — Methods of Instruction for SWD
Towson MAT · MCPS cohort · Study deck (not official course material)
---
# Module 1 — <Title>
---
# <Slide title>
- Bullet (max 6 top-level bullets, max 2 levels, short phrases)
  - Sub-bullet
Notes: Speaker notes that let the user TEACH this slide, in 2–4 sentences.
---
```

- A slide with a title and no bullets becomes a section-header slide. Use one per module.
- Per module: one section header, then 3–5 content slides. The last slide of each module is
  "Check for understanding" with 2–3 questions.
- Final slides: "Connect the modules" and "Praxis 5355 links".
- Plain text only: no tables, images, or mermaid in slides.

---

## 5. `cards.tsv`: Anki

- UTF-8, **one card per line, exactly 3 TAB-separated columns**: `front  back  tags`.
- First line is the header: `front	back	tags`
- No TAB characters inside fields. Use `<br>` for line breaks and `<b>` for bold.
- Fronts must be unique within the file.
- Tags: space-separated `[A-Za-z0-9_:-.]` only, e.g. `sped641 m03 law praxis:IV`.
- 12–18 cards per module. Mix the types:
  - definition (term → precise meaning),
  - reverse (description → term),
  - application ("A student… what should the teacher do first?"),
  - contrast ("accommodation vs modification?"),
  - "why" cards (mechanism or rationale).
- One idea per card (minimum information principle). Backs stay under about 50 words.

---

## 6. `workbook.md`: completed workbook source

Answer markers (the build turns these into a **completed** and a **blank** copy):

| Marker | Completed copy | Blank copy |
|---|---|---|
| `{{answer}}` (inline, also inside tables) | **answer** | `________` |
| `<!-- ANSWER -->` … `<!-- /ANSWER -->` (own lines) | ✅ quoted answer | writing lines |
| `<!-- COMPLETED-ONLY -->` … `<!-- /COMPLETED-ONLY -->` | shown | replaced by "build it yourself" |

Markers inside ``` fences are ignored, which keeps Mermaid diagrams intact.
Never nest markers. Never put `{{` `}}` inside a block answer.

Required parts, in order:

1. **How to use this workbook.** Do the blank copy first, check against the completed copy,
   and log errors in Part H.
2. **Part A — Vocabulary Ladder** (25–40 terms). Rungs 1 (foundation) through 4 (expert).
   Table columns:
   `| Rung | Term | Plain-language meaning | Stands on (prerequisite term) | Precision upgrade: say this, not that |`
   The meaning column and the precision-upgrade column use `{{…}}` blanks.
3. **Part B — Vocabulary Tree.** A mermaid mindmap wrapped in COMPLETED-ONLY, followed by
   the same tree as a nested markdown list with `{{…}}` blanks for the leaves.
4. **Part C — Vocabulary Reference Guide** (15–25 high-stakes terms). For each term:
   - **Definition:** {{…}}
   - **Use it accurately:** one model professional sentence (IEP, parent, or colleague register)
   - **Common misuse:** …
   - **Don't confuse with:** …
   - **Collocations:** verbs and nouns that naturally go with it
   - **Register:** legal / clinical / classroom / family-friendly version
5. **Part D — Retrieval practice.** 3–5 short-answer questions per module, with block answers.
6. **Part E — Application scenarios.** 12–20 Praxis-style multiple-choice items
   (4 options A–D, scenario-based). The block answer gives the correct letter, why it is
   right, and why each distractor is wrong.
7. **Part F — Diagram practice.** One flowchart to complete. The model goes in
   COMPLETED-ONLY; the blank copy gets a step list with `{{…}}` blanks.
8. **Part G — Transfer and teach-back task.** A realistic task plus a mastery rubric.
9. **Part H — Gap analysis log.** A table, left mostly empty in both copies:
   `| Item | My answer correct? | Confidence 1–5 | Gap type (knowledge/application/vocabulary/careless) | Fix action | Re-test date |`

---

## 7. Shared fact sheet (verified 2026-12-21; do not contradict)

**Program:** Towson University MAT in Special Education, MCPS hybrid cohort at USG
(Rockville, MD), 39 credits, Fall 2026–Spring 2028, seven-week sessions. Certification areas:
Infant/Primary, Elementary/Middle (1–8), or Secondary/Adult (6–Adult).

**Towson catalog descriptions (verbatim gist):**
- SPED 637 Inclusion for the Classroom Teacher: fundamental concepts in SPED, including RTI,
  UDL, legal requirements, characteristics of SWD, and supports for inclusion.
- EDUC 730 Principles of Learning, Development, and Diversity: no catalog text retrieved.
  Build from the title: learning theory, development, and diversity.
- SPED 607 Curriculum/Methods of Classroom Management for SWD: research and best practices
  for interventions and management strategies that support positive behaviors of SWD.
- SPED 641 Education of SWD: Methods of Instruction: instructional interventions within a
  multi-tiered system of supports, with emphasis on development of IEPs.
- SPED 646 (current catalog title) Variability, Assistive Technology and Evidence Based
  Practices Across Learning Environments: practical application of best practices
  differentiating instruction, and using software to increase access and learning of SWD in
  the general curriculum.
- SPED 525 Formal Tests and Measurements for SWD (PreK-12): trends and issues in SPED
  assessment, specific assessment techniques, observation skills, administration procedures,
  interpretation of results, and using results to improve programming.
- SPED 632 Assessment Issues for CLD Students: assessment for culturally and linguistically
  diverse populations, including the impact of language, culture, acculturation, and SES.
  Infant/Primary and Elem/Middle tracks.
- SPED 601 Curriculum & Methods for Secondary Transition: methodologies for transition from
  school to employment and adult life. Secondary track.
- SPED 647 Literacy I: early literacy aligned to the science of reading (phonological
  awareness, phonics, oral language), developmentally appropriate practice, informal
  assessment, responsive instruction, and family collaboration. Component processes of
  reading and writing; biological, cognitive, linguistic, and sociocultural factors.
- SPED 648/649 Literacy II (the flyer says 648; the catalog lists 649): fluency, vocabulary,
  comprehension, and written expression; formal and informal assessment, data analysis, and
  differentiation within MTSS; multilingual learners, ethical data use, and collaboration.
- SPED 605 Working with Families of SWD: the family system and the impact of disability on it;
  effective communication and family support.
- SPED 797 Clinical Experience I; SPED 798 Clinical Experience II (with SPED 799 seminar):
  supervised clinical practice in a Maryland classroom with documented observations.

**Maryland licensure for special education (MSDE 2025 policy):**
- Content: **Praxis 5355** Special Education: Foundational Knowledge, passing score **145**.
  120 selected-response questions in 2 hours. Categories:
  I Human Development & Individual Learning Differences (32 items, 26%);
  II Effective Planning & Instruction & Productive Learning Environments (38, 32%);
  III Assessment (27, 23%); IV Professional Learning, Practice & Collaboration (23, 19%).
  Aligned to the CEC 2020 Initial Practice-Based standards. Focus is mild-to-moderate in
  general-education settings, with some severe-to-profound items. The old 5354 is no longer accepted.
- Reading instruction (required for SPED): **Praxis 5205 Teaching Reading: Elementary (159)**
  OR **Pearson Foundations of Reading (240)**.
- Performance assessment: edTPA (retiring; last initial submissions December 2027) or
  **edTPA Essentials** (launched August 2026; Special Education Task 1 + Task 2). Any scorable
  entry is accepted through August 31, 2028. The cohort's internship runs Fall 2027–Spring 2028,
  so it will most likely use edTPA Essentials. `[MD]` Verify with the program.

**MCPS Teacher Professional Growth System: six standards (2025–26 handbook):**
I Teachers are committed to students and their learning. II Teachers know the subjects
they teach and how to teach those subjects to students. III Teachers are responsible for
establishing and managing student learning in a positive learning environment.
IV Teachers continually assess student progress, analyze the results, and adapt
instruction to improve student achievement. V Teachers are committed to continuous
improvement and professional development. VI Teachers exhibit a high degree of
professionalism. (Ratings: Meets Standard / Emerging / Below Standard. Based on the NBPTS
core propositions and the *Skillful Teacher* framework.)

**CEC 2020 Initial Practice-Based Professional Preparation Standards:**
1 Engaging in professional learning and practice within ethical guidelines;
2 Understanding and addressing each individual's developmental and learning needs;
3 Demonstrating subject-matter content and specialized curricular knowledge;
4 Using assessment to understand the learner and the learning environment for data-based
decision making; 5 Supporting learning using effective instruction; 6 Supporting social,
emotional, and behavioral growth; 7 Collaborating with team members.

**High-Leverage Practices (McLeskey et al., 2017). Use these numbers:**
Collaboration 1–3; Assessment 4–6; Social/Emotional/Behavioral 7–10 (7 consistent,
organized, respectful environment; 8 feedback; 9 teach social behaviors; 10 FBA → BIP);
Instruction 11–22 (11 prioritize goals; 12 systematically design instruction; 13 adapt
tasks/materials; 14 cognitive and metacognitive strategies; 15 scaffolded supports;
16 explicit instruction; 17 flexible grouping; 18 active engagement; 19 assistive and
instructional technology; 20 intensive instruction; 21 maintenance and generalization;
22 feedback). Note that CEC has since published an updated edition; numbering may differ.

**Federal law and cases (use exactly):**
- EAHCA / P.L. 94-142 (1975) → renamed IDEA (1990) → amendments 1997 (FBA/BIP, general
  curriculum) → IDEIA 2004 (RTI permitted for SLD identification; the state may not require
  a discrepancy model). Part B covers ages 3–21; Part C covers birth–3 with an IFSP.
  **13 IDEA categories:** autism, deaf-blindness, deafness, emotional disturbance, hearing
  impairment, intellectual disability, multiple disabilities, orthopedic impairment, other
  health impairment, specific learning disability, speech or language impairment, traumatic
  brain injury, visual impairment including blindness. Developmental delay is optional
  (states may use it for ages 3–9).
- Six core IDEA principles: FAPE, appropriate evaluation, IEP, LRE, parent and student
  participation, procedural safeguards. Zero reject / child find.
- Initial evaluation within 60 days of consent (federal) unless the state sets a timeline;
  reevaluation at least every 3 years and not more than once a year unless the parent and LEA
  agree; IEP reviewed at least annually. Transition services in the IEP by age 16 federally.
- Discipline: removals over 10 consecutive school days (or a pattern) = change of
  placement → manifestation determination within 10 school days; 45-school-day interim
  alternative educational setting for weapons, drugs, or serious bodily injury.
- Section 504 (Rehabilitation Act 1973); ADA 1990; ADA Amendments Act 2008 (broad
  "substantially limits"); ESSA 2015 (statewide 1% cap on alternate assessments; evidence
  tiers 1–4); FERPA 1974.
- Cases: Brown v. Board (1954); PARC v. Pennsylvania (1971); Mills v. Board of Ed of DC
  (1972); Diana v. State Board of Ed (1970, assess in native language); Larry P. v. Riles
  (1979, IQ tests and overrepresentation of Black students in EMR classes); Lau v. Nichols
  (1974); Board of Ed v. Rowley (1982, "some educational benefit"); Irving ISD v. Tatro (1984,
  clean intermittent catheterization is a related service); Honig v. Doe (1988, stay-put;
  no unilateral expulsion); Cedar Rapids v. Garret F. (1999, continuous nursing is a related
  service); **Schaffer v. Weast (2005, burden of proof is on the party seeking relief; arose
  in Montgomery County, MD)**; Forest Grove v. T.A. (2009, private placement reimbursement);
  Endrew F. v. Douglas County (2017, an IEP must be "reasonably calculated to enable a child
  to make progress appropriate in light of the child's circumstances"); Fry v. Napoleon (2017,
  exhaustion depends on whether the gravamen is denial of FAPE); Perez v. Sturgis (2023, no
  exhaustion for ADA compensatory-damages claims); A.J.T. v. Osseo Area Schools (2025,
  education-related ADA/504 claims face the same standards as other disability-discrimination
  claims; no heightened "bad faith or gross misjudgment" requirement).

**Maryland items (mark `[MD]`, phrase as "verify the current rule"):**
- COMAR 13A.05.01 governs special education in Maryland. The Maryland Online IEP is the IEP platform.
- Maryland begins transition planning earlier than federal law: the IEP in effect when the
  student turns **14** addresses transition.
- Age of majority is 18 (transfer of rights).
- Parents receive documents to be discussed at least 5 business days before an IEP meeting,
  and the draft IEP within 5 business days after it (verify).
- Ready to Read Act (2019): early screening for reading difficulties, including dyslexia risk (verify grades).
- Restraint and seclusion are regulated (COMAR 13A.08.04 and recent legislation further restricting
  seclusion). State only that they are tightly regulated, and verify.
- The Maryland Parent Training and Information Center is The Parents' Place of Maryland.
- Maryland is a WIDA state (ACCESS for ELLs) and uses Dynamic Learning Maps (DLM) for
  alternate assessment (verify).
- DORS (Division of Rehabilitation Services) provides Pre-Employment Transition Services (Pre-ETS) under WIOA.

**Frameworks to use correctly:** UDL Guidelines 3.0 (CAST, 2024): engagement, representation,
action & expression; goal reframed as "learner agency". MTSS/RTI tiers 1–3; NCII's
Data-Based Individualization and intensification. PBIS tiers. Simple View of Reading
(Gough & Tunmer, 1986). Scarborough's Reading Rope (2001). Ehri's phases. Structured
Literacy (IDA). Explicit instruction (Archer & Hughes, 2011). SRSD (Graham & Harris).
SETT framework (Zabala). Cummins BICS/CALP. Kohler's Taxonomy for Transition Programming 2.0.
Turnbull family systems and family-professional partnership principles. Bronfenbrenner.
Vygotsky (ZPD). Piaget. Bandura (social learning and self-efficacy). Skinner (operant).
Cognitive load theory (Sweller). Self-determination theory (Deci & Ryan). Culturally
responsive and sustaining pedagogy (Ladson-Billings; Gay; Paris). Funds of knowledge (Moll et al.).

**Myths to flag when relevant:** "learning styles" matching (no evidence `[E]`);
"left/right brain learners"; Dale's cone percentages; three-cueing/MSV for word reading
(inconsistent with the science of reading); the grief "stages" model applied rigidly to families;
grade/age equivalents as precise measures.
