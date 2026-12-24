# Module 5 — Accessible Educational Materials: AEM, NIMAS, Captions, Alt Text, WCAG, and Section 508

> **Course:** SPED 646 · **Praxis 5355:** II, IV · **CEC 2020:** 5, 1 · **HLP:** 13, 19 · **MCPS PGS:** II, VI · **InTASC:** 8, 9

## Why this matters on Monday morning
You post a slide deck, a scanned PDF worksheet, and a YouTube video to your class's learning platform. A student who is blind cannot read the scanned PDF with a screen reader; a student who is hard of hearing gets auto-captions that turn "mitosis" into "my toes is"; a student with low vision cannot see the gray-on-white text. None of these barriers is about the student. They are about the **materials**, and you can fix most of them in minutes.

## Learning targets
- I can define accessible educational materials (AEM) and name the main specialized formats.
- I can explain NIMAS and the NIMAC and who is eligible for materials derived from them.
- I can apply WCAG's POUR principles and key Level AA criteria to my own documents and media.
- I can write effective alt text and judge caption quality.
- I can state the role of Section 508 and the ADA in K–12 digital accessibility.

## Big-picture mind map
```mermaid
mindmap
  root((Accessible materials))
    AEM
      Braille
      Large print
      Audio
      Digital text
    NIMAS
      Source files
      NIMAC
      Print disabilities
    WCAG
      Perceivable
      Operable
      Understandable
      Robust
    Everyday fixes
      Headings
      Alt text
      Captions
      Contrast
    Law
      IDEA
      Section 508
      ADA Title Two
      Section 504
```

## Cornell notes

### ❓ What are accessible educational materials?
- **AEM** are print- and technology-based educational materials designed or converted so they are usable across the widest range of learners, regardless of format. The National Center on Accessible Educational Materials at CAST (the **AEM Center**) leads federal technical assistance on AEM. `[X]`
- **Specialized formats:** **braille**, **large print**, **audio** (human or synthesized), and **accessible digital text** (text that can be read aloud, resized, and navigated). `[X]`
- The best AEM are **born accessible**: created accessible from the start, rather than converted later. `[X]`

### ❓ What are NIMAS and the NIMAC?
- **NIMAS** (National Instructional Materials Accessibility Standard) is a technical standard, created under IDEA 2004, for **source files** of textbooks and core instructional materials, so publishers provide files that can be converted into specialized formats. `[L]`
- The **NIMAC** (National Instructional Materials Access Center), housed at the American Printing House for the Blind, stores these files. States and districts that choose to coordinate with the NIMAC have obligations under IDEA (34 CFR §§300.172, 300.210). `[L]`
- Materials from NIMAC files can go only to students who meet eligibility under federal copyright law (students who are blind or have other print disabilities); verify the current definition, which was updated after the Marrakesh Treaty implementation. `[L]`
- Students who do not qualify for NIMAC-derived materials may still need accessible materials under IDEA, Section 504, or the ADA; districts must provide them in a **timely manner**. `[L]`
- **Bookshare** provides free accessible ebooks for qualifying U.S. students with print disabilities; **Learning Ally** offers human-read audiobooks by subscription. `[X]`
- In Maryland and MCPS, verify the current process and contact for requesting accessible formats. `[MD]`

### ❓ What is WCAG, and what does POUR mean?
- The **Web Content Accessibility Guidelines (WCAG)**, from the W3C, are the international standard for digital accessibility. Versions: 2.0 (2008), 2.1 (2018), 2.2 (2023). Each success criterion is rated **Level A** (minimum), **AA** (the usual legal target), or **AAA**. `[X]`
- **POUR** principles: `[X]`
  1. **Perceivable:** users can perceive content (alt text, captions, contrast, resizable text).
  2. **Operable:** users can operate it (keyboard access, enough time, no seizure-inducing flashing, clear navigation).
  3. **Understandable:** content and operation are clear (readable language, predictable behavior, input help).
  4. **Robust:** content works with assistive technologies such as screen readers.
- Key Level AA facts teachers use: **contrast ratio at least 4.5:1** for normal text and **3:1** for large text; **captions** for prerecorded video (Level A) and live video (AA); content usable **without color alone**. `[X]`

### ❓ How do you make everyday documents accessible?
1. Use **built-in heading styles** (Heading 1, 2, 3), not just bold text, so screen-reader users can navigate. `[X]`
2. Use real **lists** and simple **tables** with header rows; avoid tables for layout. `[X]`
3. Write **descriptive link text** ("UDL Guidelines 3.0"), not "click here." `[X]`
4. Add **alt text** to meaningful images; mark decorative images as decorative. `[X]`
5. Check **color contrast** and never rely on color alone ("answers in red"). `[X]`
6. Avoid **scanned PDFs** of text: they are images. Use the original digital file or run OCR, then check tags and reading order. `[X]`
7. Run the built-in **accessibility checker** in your office software, then fix what it finds; checkers miss some problems, so review manually. `[X]`

### ❓ How do you write good alt text?
- Describe the **purpose** of the image in context, briefly (often under about 150 characters). Do not start with "image of." `[X]`
- The same photo needs different alt text in different lessons: in a science lesson, "Monarch caterpillar eating a milkweed leaf"; in an art lesson, the color and composition may matter. `[X]`
- **Complex images** (graphs, diagrams) need a short alt text plus a **longer description** or data table nearby. `[X]`

### ❓ What makes captions good?
- **Accurate** (words and spelling), **synchronized**, **complete** (including speaker identification and meaningful sounds), and **readable**. `[X]`
- **Auto-captions** are a starting point; edit them, especially for technical vocabulary and names. `[X]`
- **Audio description** narrates important visual content for blind viewers (required at Level AA for prerecorded video). **Transcripts** help everyone search and review. `[X]`
- Captions also help multilingual learners, students with attention or processing differences, and anyone in a noisy room: a curb-cut effect. `[Em]`

### ❓ What laws cover digital accessibility in schools?
- **Section 508** of the Rehabilitation Act requires **federal agencies** to make their information and communication technology accessible; its 2017 refresh adopted WCAG 2.0 Level AA. Many states and districts use 508 as a procurement benchmark. `[L]`
- **Section 504** and the **ADA** require public schools to provide equal access and effective communication. In April 2024, the U.S. Department of Justice issued an **ADA Title II rule** requiring state and local governments, including public school districts, to make web content and mobile apps conform to **WCAG 2.1 Level AA**, with compliance dates based on population size. Verify the current compliance date for MCPS. `[L]`
- **IDEA** requires accessible materials for students with IEPs who need them (including NIMAS provisions). `[L]`

## How it works: flowchart
```mermaid
flowchart TD
  A["Plan to share a material"] --> B{"Is it born accessible digital text?"}
  B -- "No, scanned or image" --> C["Find the source file or run OCR and tag it"]
  B -- "Yes" --> D["Use headings, lists, and descriptive links"]
  C --> D
  D --> E["Add alt text or mark images decorative"]
  E --> F["Check contrast and meaning without color"]
  F --> G{"Includes video or audio?"}
  G -- "Yes" --> H["Edit captions; add transcript and audio description if needed"]
  G -- "No" --> I["Run the accessibility checker"]
  H --> I
  I --> J{"Student needs a specialized format?"}
  J -- "Yes" --> K["Request braille, large print, audio, or NIMAC derived files"]
  J -- "No" --> L["Share and gather student feedback"]
  K --> L
```

## Worked example (fictional student)
**Rosa**, Grade 9, has low vision and uses a screen reader and magnification. Her biology teacher's unit folder contains a scanned PDF lab, a slide deck with light-gray text, a diagram of the cell, and a video with auto-captions.

| Item | Barrier | Fix | Time |
|---|---|---|---|
| Scanned PDF lab | Image of text; screen reader reads nothing | Retype in the word processor with heading styles, or use OCR and check reading order | 15 min |
| Slides with light-gray text | Contrast below 4.5:1 | Switch to a high-contrast theme | 2 min |
| Cell diagram | No alt text; complex image | Short alt text plus a labeled list of organelles and functions below it | 10 min |
| Video | Auto-captions mangle vocabulary | Edit captions; add transcript | 15 min |

**Annotation:** Every fix also helps other students: the retyped lab works with TTS for students with dyslexia; the captions help multilingual learners. Rosa still needs her individual accommodations (for example, tactile models), but the **materials** are no longer the barrier. `[I]`

## Exam traps and misconceptions
- **Trap:** "A PDF is accessible because it's digital." → **Correction:** Scanned PDFs are images; accessibility depends on tagged, real text.
- **Trap:** "Auto-captions meet the requirement." → **Correction:** Captions must be accurate; edit auto-captions.
- **Trap:** "Alt text should describe everything in the picture." → **Correction:** Describe the image's purpose in context; use long descriptions for complex images.
- **Trap:** "Only students with IEPs need accessible materials." → **Correction:** Section 504 and the ADA also apply, and born-accessible materials help everyone.
- **Trap:** "Section 508 applies directly to every school district." → **Correction:** 508 binds federal agencies; districts are covered by 504 and the ADA, and often adopt 508 or WCAG standards.

## PhD extension
- **Theory lineage:** AEM sits at the intersection of disability rights (504, ADA), copyright law, and universal design. The shift from "convert on request" to **born accessible** mirrors the shift from retrofitting to UDL. `[X]`
- **Evidence quality:** Accessibility standards are **consensus and legal** standards; outcome research on specific features (e.g., captions for learning) is growing but uneven, with stronger evidence for captions' benefits on comprehension and vocabulary in some populations. `[X]` / `[Em]`
- **Live debate:** Should districts **refuse to purchase** inaccessible edtech, even if teachers prefer it? Procurement policy is a powerful lever, but enforcement and vendor transparency vary. `[I]`
- **Open question:** As AI tools generate alt text and captions automatically, how accurate are they for **instructional** content, and who is accountable for errors?

## Learn → Master → Teach
- **Learn:** (1) What does POUR stand for? (2) What is the AA contrast ratio for normal text? (3) What does the NIMAC store?
- **Master:** Audit one of your own documents and one video with the checklist above, and fix every issue. **Mastery criterion:** checker shows no errors, headings and alt text are meaningful, captions are accurate.
- **Teach:** In 2 minutes, show a colleague how to use heading styles and the accessibility checker. **Hardest colleague question:** "I don't have time to fix every worksheet. Where do I start?"

## Cornell summary
Accessible educational materials work across formats such as braille, large print, audio, and digital text, and the best ones are born accessible. NIMAS provides publisher source files through the NIMAC for eligible students with print disabilities, while 504 and the ADA cover others. WCAG's POUR principles guide everyday fixes: headings, alt text, contrast, accurate captions, and keyboard access. The 2024 ADA Title II rule makes WCAG 2.1 AA the target for school districts' web content, so verify local compliance dates.

## Sources
- `[L]` IDEA regulations, 34 CFR §§300.172, 300.210 (NIMAS/NIMAC); Section 504; ADA Title II and the 2024 DOJ web accessibility rule; Section 508 (2017 refresh).
- `[X]` W3C (2018, 2023). *Web Content Accessibility Guidelines (WCAG) 2.1 and 2.2.*
- `[X]` National Center on Accessible Educational Materials (AEM Center) at CAST. AEM guidance.
- `[X]` American Printing House for the Blind. National Instructional Materials Access Center (NIMAC).
