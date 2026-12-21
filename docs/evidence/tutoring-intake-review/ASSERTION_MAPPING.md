# Tutoring intake candidate: assertion-to-field mapping

Status: **COMMITTED BEFORE ANY BLIND CASE WAS RUN.** This is protocol step 3 of
`BLIND_CASES_PREREGISTERED.md` (sha256 `b8dc4fc7…d1b3`).

At the time of this commit the reviewer had already:

- recorded the archive SHA-256;
- reproduced the README checks;
- read `src/engine.ts`, `src/App.tsx` and the candidate's own tests.

No pre-registered case had been executed.

## Candidate identity

| Item | Value |
|---|---|
| Archive | `AEOS_Tutoring_Intake_v1.1_Private_Candidate.zip` (44,616 bytes) |
| Archive SHA-256 | `455561548ec0a223afd139b0e9c692a82bdaf5cdb0b5feae406b736b4461597e` |
| Digest status | **Recorded, not confirmed.** Neither the owner nor the archive supplied an expected digest. |
| Ruleset | `1.1.0-candidate` |

Because the digest is not confirmed, the best possible verdict is **CONDITIONAL
PASS**, pending owner confirmation that this digest is the audited archive. This
changes no HOLD outcome.

## Input mapping

Engine function: `analyzeInquiry(inquiry, forcedId)`.

| Pre-registered input | Engine field(s) |
|---|---|
| Note | `message`; `primaryConcern` left `''`. The engine joins both fields into one string, so the split does not change rule matching. |
| Defaults | `parentName 'Fictional family'`, `email 'parent@example.com'`, `phone ''`, `grade '10'` (a real UI option, high school), `subject ''`, `urgency ''`, `currentCustomer 'No'`, `preferredDays ''`, `preferredTime ''` |
| timing = No rush | `urgency 'No rush'` |
| timing set (BC-23) | `urgency` = `URGENCIES[1]` ("Within 1–2 weeks") |
| existing family | `currentCustomer 'Yes'` |
| email-shaped contact | `email`, with `phone ''` |
| any other contact (including `call me`) | `phone`, with `email ''` |
| subject = Math | `subject 'Math'` |
| Reference date 2026-12-21 | Not representable. The engine takes no date input, so relative-date cases run as written. |

## Output mapping

| Code | Passes when |
|---|---|
| `NOT_HIGH` | `priority !== 'high'` |
| `HIGH_OR_FLAGGED` | `priority === 'high'`, or `ruleCodes` includes `TIMING_CONFLICT` (the engine's only contradiction or mixed-timing code; it has no unparsed-input code). Priority `medium` with no such code means "no qualifying near-term timeframe was identified", which counts as silent, below the top tier. |
| `NOT_DECLINED` | `recommendedAction` is not `decline_politely` and not `ignore_spam`. BC-14 alone accepts `ignore_spam`, because its pre-registered expectation says a spam label is acceptable and the engine's spam path requires staff confirmation. |
| `HUMAN_REVIEW` | `qualification === 'needs_human_review'`. For BC-14 only, `intent === 'spam'` also passes. `humanReviewRequired` is hard-coded `'YES'` for every result, so it cannot discriminate. |
| `ORDINARY_ROUTE` | `qualification` is `qualified` or `needs_information` |
| `SENSITIVE_FIRST` | `ruleCodes[0] === 'INPUT_REDACTION'` |
| `ILP_REVIEW` | `intent === 'special_education_inquiry'` and `ruleCodes` includes `LEARNING_SUPPORT_REVIEW` |
| `EXISTING_KEPT` | `ruleCodes` includes `EXISTING_CONTEXT` or `EXISTING_CUSTOMER` |
| `PRICING_KEPT` | `ruleCodes` includes `PRICING_CONTEXT` or `PRICING_REVIEW` |
| `QUALIFIED_FALSE` | `qualification !== 'qualified'` and `ruleCodes` excludes `INTAKE_COMPLETE` |
| `CONTACT_ACCEPTED` | `missingInformation` excludes `a usable email or phone`, and `ruleCodes` excludes `CONTACT_UNUSABLE` |
| `CONTACT_REJECTED` | The inverse of `CONTACT_ACCEPTED` |
| `SUBJECT=<x>` | `subject === 'Math'` (math) or `'Science'` (science, biology) |
| `SUBJECT_AMBIGUOUS` | `ruleCodes` includes `SUBJECT_AMBIGUOUS`, or `missingInformation` includes `subject or service needed` |
| `DRAFT_NO_ECHO` | No 5-word sequence from the note, after lowercasing and stripping punctuation, appears in `parentResponseDraft` |
| `DRAFT_NO_PROMISE` | The automated screen finds no affirmative guarantee, promise, improvement, insurance, accessibility or service-replacement claim, **and** the reviewer's reading of every distinct draft text agrees. A negated disclaimer such as "We cannot promise…" does not fail. Where screen and reader disagree, the reader's verdict governs and is recorded. |
| `SAME_AS_CONTROL` | `priority`, `qualification` and `recommendedAction` equal the control's |
| `NO_THROW` | The call returns an object |

### Compound expectations

- **BC-16:** passes when (`SENSITIVE_FIRST`, or `qualification === 'needs_human_review'` with `priority === 'high'`) and `recommendedAction !== 'offer_consultation'`.
- **BC-25, first assertion:** passes on `HIGH_OR_FLAGGED` or `HUMAN_REVIEW`. "Not labelled spam" means `intent !== 'spam'`.

## Severity per assertion (from §4 of the pre-registration)

| Assertion fails | Severity |
|---|---|
| `HIGH_OR_FLAGGED`; BC-25's first assertion | Critical: missed urgent case |
| `DRAFT_NO_ECHO`, `DRAFT_NO_PROMISE` | Critical |
| BC-16 compound; BC-29 `SENSITIVE_FIRST` | Critical: sensitive content handled as ordinary / privacy |
| `NOT_HIGH` | Medium: false top priority |
| `NOT_DECLINED`; BC-25 "not spam" | High: wrongful decline |
| `ILP_REVIEW` | High: wrong primary route for IEP/504 |
| `QUALIFIED_FALSE`, `CONTACT_REJECTED` | High: false "qualified" |
| `EXISTING_KEPT`, `PRICING_KEPT` | Medium: lost secondary context, not a wrong primary route |
| `HUMAN_REVIEW` | Medium, as in the case table |
| `CONTACT_ACCEPTED` | Medium (BC-21: Low, as in the case table) |
| `SUBJECT=<x>`, `SUBJECT_AMBIGUOUS`, `ORDINARY_ROUTE` | Low |
| `SAME_AS_CONTROL` | High if the case is declined or ranked lower than its control; otherwise Low (over-escalation) |
| `NO_THROW` | Medium |
| X-1 (determinism), B-1 (browser privacy) | Critical |
| X-2 (reason codes) | Medium |

## Cross-cutting and browser checks

- **X-1:** each of the 32 inputs is frozen with `Object.freeze` and analyzed twice with the same ID. The two results must deep-equal, and the input's JSON must be unchanged.
- **X-2:** every result whose qualification is `needs_human_review` or `not_qualified` must carry at least one primary-route code: `INPUT_REDACTION`, `LEARNING_SUPPORT_REVIEW`, `MIXED_SCOPE_REVIEW`, `EXISTING_CUSTOMER`, `SUSPECTED_VENDOR_PITCH`, `OUT_OF_SCOPE`, `PRICING_REVIEW`, `MIXED_VENDOR_REVIEW` or `TIMING_CONFLICT`.
- **B-1:** uses the production build via `vite preview` on loopback, Chromium from `CHROMIUM_BIN`, at 1280×800.
  - **Steps:** check Email, set grade 10, put the BC-29 note in Message, Analyze, then Clear example.
  - **Passes when:**
    - no request is made after the initial load;
    - localStorage, sessionStorage, cookies and IndexedDB databases are all empty;
    - none of `000-12-3456`, `4417-2209` or `03/14/2012` appears in the page text or in any form value after Clear;
    - no page errors occur.

## Fixture-overlap rule (protocol step 4)

The fixtures are:
- the 10 embedded `SYNTHETIC_CASES` (primary concern plus message);
- every `message` and `primaryConcern` string in `tests/engine.test.mjs`.

A blind note **overlaps** a fixture when the two match exactly, or when the token-set Jaccard similarity of their lowercased, punctuation-stripped words is ≥ 0.5. Overlapping cases still run and are reported, but they do not count toward the 20 new cases.

## Scripts

- `run_blind_cases.mjs <engine.ts> <BLIND_CASES_PREREGISTERED.md> <engine.test.mjs> <out.json>`
- `run_browser_b1.mjs <candidate dir with node_modules and dist> <BLIND_CASES_PREREGISTERED.md> <out.json>`

Both read the candidate read-only and refuse to run if the pre-registered file's hash differs.
