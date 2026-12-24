# Module 6 — Evaluating EdTech and AI Tools: Evidence Tiers, Fidelity, Privacy, and AI Risks

> **Course:** SPED 646 · **Praxis 5355:** IV, II · **CEC 2020:** 1, 5, 4 · **HLP:** 19, 6, 4 · **MCPS PGS:** V, VI · **InTASC:** 9, 8

## Why this matters on Monday morning
A vendor email promises that its "AI-powered, research-based" reading app will "close gaps for students with IEPs." A colleague wants to paste a student's present levels into a free chatbot to draft IEP goals. Both are tempting, and both raise the same questions: **Where is the evidence? Will we implement it as designed? What happens to student data?** This module gives you a repeatable way to say yes, no, or "not yet."

## Learning targets
- I can explain ESSA's four evidence tiers and where to find independent evidence.
- I can describe implementation fidelity and why usage data matter.
- I can apply FERPA, COPPA, and Maryland student data privacy rules to a tool decision.
- I can name four AI risks (bias, hallucination, privacy, over-reliance) and a safeguard for each.
- I can complete a structured tool evaluation before adopting a product.

## Big-picture mind map
```mermaid
mindmap
  root((Evaluating tools))
    Evidence
      Tier one strong
      Tier two moderate
      Tier three promising
    Sources
      Clearinghouses
      Tools charts
      Independent studies
    Fidelity
      Adherence
      Dosage
      Quality
    Privacy
      FERPA
      COPPA
      Maryland law
    AI risks
      Bias
      Hallucination
      Privacy
    Fit
      Accessibility
      Alignment
      Cost and support
```

## Cornell notes

### ❓ What are ESSA's evidence tiers?
ESSA (2015) defines "evidence-based" in four tiers. Each requires a **statistically significant positive effect** on a relevant outcome, without strong contrary evidence from similar studies: `[L]`

| Tier | Label | Study design required |
|---|---|---|
| **1** | Strong | At least one well-designed and well-implemented **experimental** study (randomized controlled trial) |
| **2** | Moderate | At least one well-designed and well-implemented **quasi-experimental** study |
| **3** | Promising | At least one well-designed and well-implemented **correlational** study with statistical controls for selection bias |
| **4** | Demonstrates a rationale | A well-specified **logic model** informed by research, with ongoing efforts to examine effects |

- Some federal funding streams require Tiers 1–3 for certain activities. A Tier 4 label is a **starting point**, not proof. `[L]`
- Ask: Was the study done with **students like mine** (disability, grade, language)? Was the **outcome** the one I care about? Was it **independent** of the vendor? `[X]`
- Independent sources: the What Works Clearinghouse (U.S. Department of Education), Evidence for ESSA (Johns Hopkins), and the **NCII tools charts** for academic and behavioral interventions and progress-monitoring tools. `[X]`

### ❓ What is implementation fidelity, and why does it matter?
- **Fidelity** is the degree to which a program is delivered as designed. Common dimensions (Dane & Schneider, 1998): **adherence**, **exposure/dosage**, **quality of delivery**, **participant responsiveness**, and **program differentiation**. `[X]`
- A Tier 1 program used 10 minutes a week instead of the 30 minutes per day tested in the study is **not** the evidence-based program. `[I]`
- Use the tool's **usage dashboards** (minutes, lessons completed, accuracy) as fidelity data, and check whether students with IEPs actually get the planned dosage. `[X]`
- Low effects often reflect **low implementation**, not a bad product, and vice versa. Measure both before deciding. `[X]`

### ❓ What do FERPA and COPPA require?
- **FERPA** (1974) protects the privacy of **education records**. Schools may share records with vendors under the **school official** exception only if the vendor performs a service the school would otherwise do, is under the school's **direct control** regarding the data, and uses data only for authorized purposes. `[L]`
- **COPPA** (Children's Online Privacy Protection Act), enforced by the FTC, requires operators of online services directed to **children under 13** to obtain verifiable parental consent before collecting personal information. FTC guidance has allowed schools to consent on parents' behalf only for **educational** purposes, not commercial ones. The FTC amended the COPPA Rule in 2025; verify current school-authorization guidance. `[L]`
- The **Protection of Pupil Rights Amendment (PPRA)** adds rules for surveys on sensitive topics. `[L]`
- **Maryland** has a student data privacy law (the Student Data Privacy Act of 2015) limiting how operators of school online services use student data; verify the current requirements and MCPS's approved-tool list and vetting process before using any new tool. `[MD]`
- Practical rule: **never** enter student names, IDs, disability information, or other personally identifiable information into a tool that has not been approved by your district. `[X]`

### ❓ What are the main risks of AI tools?
1. **Bias:** models learn from data that reflect social biases, which can show up in content, feedback, or recommendations (for example, lower expectations for dialects or disability-related language). **Safeguard:** review outputs critically; compare across student groups. `[Em]`
2. **Hallucination (confabulation):** AI can produce fluent, confident, **false** statements, fake citations, or wrong math. **Safeguard:** verify every fact and citation against a reliable source. `[E]`
3. **Privacy:** prompts may be stored or used for training. **Safeguard:** use only district-approved tools; never enter PII or IEP content into unapproved tools. `[L]`
4. **Over-reliance:** students (and teachers) may offload thinking the task was meant to build, and teachers may accept generic outputs. **Safeguard:** define what the human must do; use AI for feedback or practice, not to replace the target skill. `[Em]`
5. **Accessibility and equity:** AI tools may not work with screen readers or for students with limited home internet. **Safeguard:** test with AT before adoption. `[X]`
- **IEPs and AI:** an IEP must be **individualized** and developed by the team with the parent. AI-drafted goals risk generic content and privacy violations; any AI use must follow district policy, and professionals remain responsible for every word. `[L]` / `[X]`
- The U.S. Department of Education's Office of Educational Technology report *Artificial Intelligence and the Future of Teaching and Learning* (2023) recommends keeping **humans in the loop** and aligning AI to educational goals. `[X]`

### ❓ How do you evaluate a tool before adopting it?
1. **Need:** What problem, for which students, measured how? `[X]`
2. **Evidence:** ESSA tier, independent studies, similar students. `[X]`
3. **Alignment:** curriculum, IEP goals, and the target skill. `[X]`
4. **Accessibility:** WCAG conformance (ask for an accessibility conformance report), works with the student's AT. `[X]`
5. **Privacy:** district approval, data agreement, FERPA/COPPA/Maryland compliance. `[L]`
6. **Implementation:** training, dosage, fidelity monitoring, tech support. `[X]`
7. **Data:** what progress data it produces, and whether they are valid for decisions. `[X]`
8. **Cost and sustainability.** `[X]`

## How it works: flowchart
```mermaid
flowchart TD
  A["Define the need and the students"] --> B{"Is the tool district approved for privacy?"}
  B -- "No" --> C["Do not use with student data; request review"]
  B -- "Yes" --> D["Check evidence tier and independent studies"]
  D --> E{"Evidence with similar students and outcomes?"}
  E -- "No" --> F["Pilot only with a logic model and data plan"]
  E -- "Yes" --> G["Check accessibility with the student's AT"]
  F --> G
  G --> H{"Accessible and aligned to the target skill?"}
  H -- "No" --> I["Reject or request vendor fixes"]
  H -- "Yes" --> J["Plan training, dosage, and fidelity checks"]
  J --> K["Monitor usage and student outcomes"]
  K --> L{"Improving outcomes at fidelity?"}
  L -- "Yes" --> M["Continue and share results"]
  L -- "No" --> N["Adjust implementation or discontinue"]
```

## Worked example (fictional student)
**Context:** A Grade 3 team considers "ReadRise," a **fictional** adaptive phonics app, for **Devon** and four other students in Tier 3 reading.

| Question | Finding | Judgment |
|---|---|---|
| Need | Decoding of multisyllabic words; CBM below the 10th percentile | Clear |
| Evidence | Vendor reports one quasi-experimental study (Tier 2) in general-education Grade 2 classes; no SWD subgroup | Moderate evidence, **weak fit** for Devon |
| Privacy | Not on the district's approved list | **Stop** until reviewed |
| Accessibility | No conformance report; audio prompts lack captions | Barrier for a classmate with hearing loss |
| Fidelity | Study dosage: 20 min/day, 4 days/week | Team schedule allows 2 days/week |
| Data | Dashboard shows "levels completed" only | Not a valid progress-monitoring measure |

**Decision:** Do not adopt now. Request privacy review and an accessibility report; meanwhile continue the existing explicit phonics intervention with CBM progress monitoring. If approved later, pilot at the studied dosage with CBM data.

**Annotation:** The team did not reject the app for being "tech." They rejected an **unverified fit**, an **unapproved data flow**, and a **dosage mismatch**. `[I]`

## Exam traps and misconceptions
- **Trap:** "Research-based" in marketing means ESSA Tier 1. → **Correction:** Check the actual study design and independence.
- **Trap:** "If it worked in the study, it will work here." → **Correction:** Effects depend on population fit and fidelity.
- **Trap:** "Free tools are fine because there's no contract." → **Correction:** Free tools often monetize data; privacy review still applies.
- **Trap:** "Removing the student's name makes IEP text safe for any AI tool." → **Correction:** Combinations of details can identify a student; use only approved tools and follow policy.
- **Trap:** "AI-generated content is accurate if it sounds authoritative." → **Correction:** Fluency is not accuracy; verify.

## PhD extension
- **Theory lineage:** Evidence-based practice in education borrows from medicine (evidence hierarchies) and implementation science (fidelity, adaptation, sustainability). `[X]`
- **Evidence quality:** Edtech effects in rigorous trials are often **smaller** than in vendor or developer-led studies; independent replication is rare. `[Em]`
- **Live debate:** Is the RCT-first hierarchy appropriate for students with low-incidence disabilities, where large trials are infeasible? **Single-case design** standards offer an alternative evidence route. `[X]`
- **Open question:** How should schools evaluate **generative AI** tools whose outputs change with each prompt and update, making traditional efficacy studies quickly outdated?

## Learn → Master → Teach
- **Learn:** (1) Name the four ESSA tiers and their designs. (2) What are the five dimensions of fidelity? (3) What three conditions make a vendor a FERPA "school official"?
- **Master:** Complete the eight-step evaluation for one tool used in your placement (no student data). **Mastery criterion:** every step has a specific finding and the decision follows from them.
- **Teach:** In 2 minutes, explain to a colleague why pasting IEP text into a public chatbot is a problem. **Hardest colleague question:** "Everyone already uses it; isn't the district policy just behind the times?"

## Cornell summary
Before adopting a tool, check its evidence tier, whether studies match your students and outcomes, and whether you can implement it at the dosage tested. FERPA, COPPA, and Maryland's student data privacy law limit what student data vendors may collect and use, so use only district-approved tools. AI tools add risks of bias, hallucination, privacy breaches, and over-reliance, so keep humans responsible and verify outputs. A structured evaluation turns marketing claims into a defensible decision.

## Sources
- `[L]` Every Student Succeeds Act (2015), definition of evidence-based (Section 8101); FERPA (1974); COPPA (1998) and FTC COPPA Rule; PPRA.
- `[MD]` Maryland Student Data Privacy Act of 2015 (verify current provisions).
- `[X]` U.S. Department of Education, Office of Educational Technology (2023). *Artificial Intelligence and the Future of Teaching and Learning.*
- `[X]` Dane, A. V., & Schneider, B. H. (1998). Program integrity in primary and early secondary prevention: Are implementation effects out of control? *Clinical Psychology Review.*
- `[X]` What Works Clearinghouse; National Center on Intensive Intervention tools charts; Evidence for ESSA.
