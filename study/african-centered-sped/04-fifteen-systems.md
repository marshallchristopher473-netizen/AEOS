# The Fifteen Connected Systems

You asked to connect AC-SPED to fifteen areas. **Recommendation: build one spine, not fifteen products.** All fifteen run through the same loop, and *Before You Sign* already exercises most of them.

```mermaid
flowchart LR
  A["Community names the problem"] --> B["Learn the evidence"]
  B --> C["Design the smallest fix"]
  C --> D["Test it, with a way to fail"]
  D --> E["Share results with the community"]
  E --> F["Teach it to someone else"]
  F --> A
```

**How to read the "grounding" column.** It names a specific person, text or practice. If I could not name one honestly, I say so.

## A. Knowing: how we decide what is true

| System | Standard core | African-centered grounding | In special education | What you build |
|---|---|---|---|---|
| **1. Epistemological Science Network** (*epistemology* = how we know what we know) | Claims linked to evidence, with sources and disagreement visible | Collins: people pushed to the margins see what insiders miss ([1986](https://doi.org/10.2307/800672)) | Family knowledge and test data both enter the record, labeled by type | A claim map: claim → for → against → verdict. [The audit](01-claim-audit.md) is version 1 |
| **2. Scientific Method** | Hypothesis, test, possible failure | Ma'at as a *value*: weigh both sides | "He can't read" becomes "He misreads vowel teams; if we teach them for 6 weeks, accuracy should rise" | One falsifiable sentence per concern |
| **3. Research Methods** | Match design to question; pre-register | Community as partner, not subject ([Israel et al., 1998](https://doi.org/10.1146/annurev.publhealth.19.1.173)) | Families help choose outcomes | [The pilot plan](06-facilitator-and-pilot.md) |
| **4. Data Science** | Clean data, right denominators, honest uncertainty | Ida B. Wells and W.E.B. Du Bois used counts and charts to answer racist claims (*well-known history; not re-sourced here*). Modern rule set: CARE principles, written for Indigenous data ([2020](https://doi.org/10.5334/dsj-2020-043)) | Compare identification *rates* and *unmet need*, not raw counts | A pre/post table with no names |

## B. Learning: how people get good at things

| System | Standard core | African-centered grounding | In special education | What you build |
|---|---|---|---|---|
| **5. Learning Science** | Retrieval, spacing, worked examples, feedback `[E]` | Carol Lee: start from what students already do well in their own language, then bridge to school tasks ([1995](https://doi.org/10.2307/748192)) | Explicit teaching *with* cultural knowledge, never instead of it | Cards and workbook in the [course pack](../mat-sped/before-you-sign/README.md) |
| **6. Learning Systems** | Goals, instruction, assessment and feedback aligned | Collective mastery: the group isn't done until each member can teach it (design value) | Peer teach-back | Learn → Master → Teach gates |
| **7. Note-Taking** | Writing in your own words helps, partly because you can't copy everything ([Mueller & Oppenheimer, 2014](https://doi.org/10.1177/0956797614524581)); later replications have been weaker (*background*) `[Em]` | Call-and-response as a *format*: cue → recall aloud → community check | Speech-to-text or drawing counts | [Cue–Map–Card system](../mat-sped/system/03-note-taking-system.md) + one line: "Who does this serve?" |
| **8. Speed Reading** | **Tripling speed with full comprehension is not supported.** Speed and comprehension trade off ([Rayner et al., 2016](https://consensus.app/papers/details/w:4485968e-87aa-45fd-a433-5d420bc2cbd3/?utm_source=claude_desktop)) `[E]` | **None that I can name honestly.** There is no separate African way to move the eyes | For a dyslexic reader, pushing speed can hurt | Rename it **Fluent and Strategic Reading** |
| **9. Speed Reading Comprehension** | Vocabulary, knowledge and practice raise both. Skilled readers held comprehension up to about 360 words per minute in one small study ([Schwalm et al., 2026](https://consensus.app/papers/details/w:ccb1a2b1-7ed4-45b0-b306-3bcf96966b9f/?utm_source=claude_desktop)) `[Em]` | Black history and literature as the *knowledge base* that makes texts easier | Knowledge-rich text sets, read aloud first | A 20-minute routine: preview → read → close → recall → check |

## C. Building: how we make things

| System | Standard core | African-centered grounding | In special education | What you build |
|---|---|---|---|---|
| **10. Engineering Design Process** | Define, imagine, build, test, improve | Sankofa as a design step: study what the community already built *first* | An accommodation is a prototype; test it | [Market analysis](05-market-gap-analysis.md) → prototype → pilot |
| **11. Software Engineering** | Small, tested, reversible changes | Agency test: users can see, correct and leave | Keyboard, screen-reader and plain-language support by default | [Family guide](family-guide.html), one file with nothing to install |
| **12. Cloud Engineering** | Least privilege, isolation, backups | Accountability test: who holds the data, and can the community delete it? | Student records are high-risk | **Nothing yet, on purpose.** The guide stores no data, so it needs no cloud |
| **13. AI** | Human review, measured error by group | Buolamwini & Gebru: test for *us*, by group ([2018](https://openalex.org/W2788481061)). Obermeyer et al.: a tool can be biased because it predicts *cost* and calls it *need* ([2019](https://doi.org/10.1126/science.aax2342)) | AI may draft and explain. It may never decide eligibility | Rule: evidence → suggestion → human decision → record |

## D. Sustaining: how it lasts

| System | Standard core | African-centered grounding | In special education | What you build |
|---|---|---|---|---|
| **14. Tech Industry** | Problem, buyer, price, proof | Cooperative economics (Ujamaa): revenue shared with facilitators and reviewers | Buyer is usually an organization, not a stressed parent | Paid pilot, *after* evidence |
| **15. Every learning system in this project** | One shared platform | Shared standards, one identity | See map below | Overlay, not rebuild |

### Where it plugs into this repo

| Existing system | Connection | Status |
|---|---|---|
| [MAT-SPED study system](../mat-sped/README.md) | New pack uses the same builder, cards, slides and workbooks | **Done** |
| Praxis 5355 pack | Module 1, 3 and 4 content overlaps law and assessment categories | **Done** (links in slides) |
| BARS / PBIP observation tools | Domain 6: check the setting before the child | Design idea only |
| ELA pilot | Domain 5: evidence-linked feedback, teacher decides | Design idea only |
| AEOS backend (accounts, tenants) | Facilitator accounts, someday | **BLOCKED** by the P0 security gate, Issue #1 |

## Learn, master, teach: one week

| Day | 25 minutes | System practiced |
|---|---|---|
| Mon | Pretest, then read Module 1 | Learning science |
| Tue | Cue–Map–Card notes from memory | Note-taking |
| Wed | Preview → read → recall one source | Fluent reading |
| Thu | Grade one viral claim, for and against | Scientific method, epistemology |
| Fri | Three workbook scenarios | Mastery check |
| Sat | Teach one idea to one adult | Teach |
| Sun | Log one gap, fix one thing | Engineering design |

Next: [05 · Market gap analysis](05-market-gap-analysis.md)
