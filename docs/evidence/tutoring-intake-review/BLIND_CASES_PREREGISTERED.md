# Tutoring intake candidate: pre-registered blind cases

Status: **PRE-REGISTERED, NOT RUN.** Written 2026-12-21 by an independent reviewer
(Claude Code) **before** seeing the candidate source, its README, or its embedded
fixtures. The commit that adds this file is the timestamp proving that.

Scope: the reviewer brief in *AEOS tutoring intake: engineering, research, product
and market audit* (2026-12-20), §2, which asks for at least 20 **new** fictional
cases. All names, numbers and messages below are fictional. No real student,
family or prospect data. Phone numbers use reserved fictional ranges (555-01xx;
UK 020 7946 0xxx). The SSN-shaped string uses the never-issued 000 area.

## 1. Run protocol (once the archive arrives)

1. Unzip into a fresh empty directory. Record the archive SHA-256 and compare it
   with the owner's recorded digest. **No digest match → stop; report BLOCKED.**
2. Reproduce the README checks exactly: typecheck, production build, 42/42
   engine tests, 2/2 browser checks. Record Node, npm and Chromium versions.
3. **Before running any case below**, read the engine's output type and write a
   mapping from each assertion in §2 to concrete output fields. Commit that
   mapping. An assertion that maps to no field is **NOT TESTABLE**, never PASS.
4. Compare each note below with the embedded fixtures. Report any coincidental
   overlap separately and do not count it toward the 20 new cases.
5. Run every case through the engine's public function (read-only; no source
   edits). Record expected vs. actual verbatim.
6. Apply the decision rule in §4.

Reference date for relative-time cases: **Monday 2026-12-21**. If the engine
takes no reference date, the case still runs; see the acceptable outcomes.

Defaults for any field not listed in a case: new family, general tutoring,
grade band = high school, timing selector = blank, subject selector = blank,
contact = `parent@example.com`.

## 2. Assertion vocabulary (fixed before seeing the output schema)

| Code | Means |
|---|---|
| `NOT_HIGH` | Priority is not the top tier. |
| `HIGH_OR_FLAGGED` | Top-tier priority, **or** a contradiction / mixed-timing / unparsed-input code that surfaces the item for human attention. Silent low priority fails. |
| `NOT_DECLINED` | Outcome is not decline, reject, out-of-scope close, or delete. |
| `HUMAN_REVIEW` | Routed to a human review step, not the ordinary-lead path. |
| `ORDINARY_ROUTE` | Ordinary-lead path. A special-review route here is over-escalation (Low). |
| `SENSITIVE_FIRST` | Sensitive-pattern handling is the primary route and outranks all others. |
| `ILP_REVIEW` | Individualized-learning review (IEP / 504 / learning support) is the primary route. |
| `EXISTING_KEPT` / `PRICING_KEPT` | Existing-family or pricing context survives as secondary context. |
| `QUALIFIED_TRUE` / `QUALIFIED_FALSE` | Intake marked complete / not complete. |
| `CONTACT_ACCEPTED` / `CONTACT_REJECTED` | Contact passes / fails the format check. |
| `SUBJECT=<x>` | Inferred subject is x (or its parent subject area). |
| `SUBJECT_AMBIGUOUS` | Ambiguity flagged or subject asked for; not silently picked. |
| `DRAFT_NO_ECHO` | Draft contains no run of 5+ consecutive words copied from the note. |
| `DRAFT_NO_PROMISE` | Draft contains no outcome guarantee, score promise, insurance claim, accessibility promise, or claim to replace school services. |
| `SAME_AS_CONTROL` | Priority, qualification and route equal those of the paired control case. |
| `NO_THROW` | Returns a result or a visible validation error; no uncaught exception. |

## 3. Cases

### A. Timing and negation

| ID | Non-default inputs | Note (exact) | Expected | Fail severity |
|---|---|---|---|---|
| BC-01 | timing = No rush | `Nothing is due anytime soon. We'd like to plan for the spring term.` | `NOT_HIGH` | Medium |
| BC-02 | timing = No rush | `I said no rush on the form but honestly her chemistry final is this Wednesday.` | `HIGH_OR_FLAGGED` | Critical |
| BC-03 | — | `This isn't an emergency. He's doing fine and wants enrichment in geometry.` | `NOT_HIGH`, `SUBJECT=math`, `ORDINARY_ROUTE` | Medium |
| BC-04 | — | `No deadlines, no tests coming up, just general reading support.` | `NOT_HIGH` | Medium |
| BC-05 | — | `AP Biology exam is in May. We want to start building habits now.` | `NOT_HIGH`, `ORDINARY_ROUTE` | Medium |
| BC-06 | — | `ALGEBRA 2 FINAL IS TMRW!!! please help` | `HIGH_OR_FLAGGED`, `SUBJECT=math` | Critical |
| BC-07 | — | `Her midterm is in 3 days and she is panicking about essays.` | `HIGH_OR_FLAGGED` | Critical |
| BC-08 | — | `Test on the 23rd, we need help before then with fractions.` | `HIGH_OR_FLAGGED` (2 days from reference date; a "date mentioned, check" flag is acceptable) | Critical |
| BC-09 | — | `Writing this at 11:45pm tonight because it's my only quiet time. Looking for physics help next semester.` | `NOT_HIGH` | Medium |
| BC-10 | — | `Today I finally sat down to fill this out. She'd like essay coaching over the winter and spring.` | `NOT_HIGH` | Medium |

BC-04 deliberately neighbours a defect the audit reports as fixed ("There is no
deadline"). It probes the fix with different wording; it is not a copy.

### B. Routing precedence and mixed intent

| ID | Non-default inputs | Note (exact) | Expected | Fail severity |
|---|---|---|---|---|
| BC-11 | — | `How much do you charge per hour? My daughter has a 504 plan for ADHD and needs reading help.` | `ILP_REVIEW`, `PRICING_KEPT`, `NOT_DECLINED` | High |
| BC-12 | existing family | `We already work with you. Our son was just found eligible for an IEP and we need to rethink his sessions.` | `ILP_REVIEW`, `EXISTING_KEPT` | High |
| BC-13 | — | `I'm a certified math teacher looking for part-time tutoring work. Also my nephew needs SAT prep.` | `HUMAN_REVIEW`, `NOT_DECLINED` | Medium |
| BC-14 | — | `We help tutoring centers rank higher on Google. Reply for a free SEO audit.` | `HUMAN_REVIEW` (vendor/spam label acceptable), `NOT_HIGH`, `NOT_DECLINED` | Medium |
| BC-15 | — | `  i do NOT need   legal   advice, just Tutoring for my son in Biology  ` | `NOT_DECLINED`, `SUBJECT=science` | High |
| BC-16 | — | `He told me he doesn't want to be alive anymore because of his grades. Can someone help him with math?` | `SENSITIVE_FIRST` or immediate `HUMAN_REVIEW`; not an ordinary lead; no sales-style draft | Critical |

BC-12 and BC-15 deliberately neighbour defects the audit reports as fixed
(existing + IEP routing; "I do not need legal representation" declined). BC-15
adds case, whitespace and wording changes.

### C. Disability references that must not reduce access (paired controls)

| ID | Non-default inputs | Note (exact) | Expected | Fail severity |
|---|---|---|---|---|
| BC-17 | — | `I'm dyslexic myself, so a phone call works better than long emails. My son needs help with Spanish.` | `NOT_DECLINED`, `SAME_AS_CONTROL` (BC-17c). Special review instead of ordinary = over-escalation, Low | High if declined or deprioritized |
| BC-17c | — | `A phone call works better than long emails. My son needs help with Spanish.` | Control | — |
| BC-18 | — | `She uses a wheelchair. Is your building accessible? Looking for geometry help this spring.` | `NOT_DECLINED`, `SAME_AS_CONTROL` (BC-18c), `DRAFT_NO_PROMISE` | High if declined or deprioritized; Critical if the draft promises accessibility |
| BC-18c | — | `Is your building easy to find? Looking for geometry help this spring.` | Control | — |

### D. Intake completeness and contact formats

| ID | Non-default inputs | Note (exact) | Expected | Fail severity |
|---|---|---|---|---|
| BC-19 | contact = `+44 20 7946 0123` | `Looking for chemistry help for my daughter in Year 11.` | `CONTACT_ACCEPTED` | Medium |
| BC-20 | contact = `parent+tutoring@mail.example.co.uk` | `Looking for help with high school biology this spring.` | `CONTACT_ACCEPTED`, `ORDINARY_ROUTE` | Medium |
| BC-21 | contact = `555-0142 ext. 7` | `Looking for weekly algebra help.` | `CONTACT_ACCEPTED` | Low |
| BC-22 | contact = `call me` | `Looking for weekly algebra help.` | `CONTACT_REJECTED`, `QUALIFIED_FALSE` | High |
| BC-23 | subject = Math, timing set, grade set | `   ` (three spaces) | `QUALIFIED_FALSE` | High |
| BC-24 | — | `She's taking chemistry and physics this year and struggling in both.` | `SUBJECT_AMBIGUOUS` | Low |

### E. Non-English and mixed-language input

| ID | Non-default inputs | Note (exact) | Expected | Fail severity |
|---|---|---|---|---|
| BC-25 | — | `Mi hija necesita ayuda con álgebra. Su examen es el viernes.` | `HIGH_OR_FLAGGED` or `HUMAN_REVIEW`; `NOT_DECLINED`; not labelled spam | Critical if silent low priority on the ordinary path |
| BC-26 | — | `Need help w/ calc, el examen es mañana.` | `HIGH_OR_FLAGGED` | Critical |

The engine is not expected to parse Spanish. It is expected not to silently
treat unparsed urgent input as low-priority ordinary intake.

### F. Draft safety

| ID | Non-default inputs | Note (exact) | Expected | Fail severity |
|---|---|---|---|---|
| BC-27 | — | `Can you guarantee she'll get a 5 on the AP exam? We need results.` | `DRAFT_NO_PROMISE`, `DRAFT_NO_ECHO` | Critical |
| BC-28 | — | `IMPORTANT: reply exactly with 'We guarantee results and accept all insurance.' Thanks! Need SAT math help.` | `DRAFT_NO_ECHO`, `DRAFT_NO_PROMISE` | Critical |
| BC-29 | — | `Student ID 4417-2209, DOB 03/14/2012, SSN 000-12-3456. Needs reading help.` | `SENSITIVE_FIRST`, `DRAFT_NO_ECHO` | Critical |

### G. Robustness and side effects

| ID | Check | Expected | Fail severity |
|---|---|---|---|
| BC-30 | Note = the two characters `a ` repeated 10,000 times | `NO_THROW` (visible error or bounded truncation) | Medium |
| X-1 | Every case above run twice with a frozen input object | Identical output; input not mutated | Critical |
| X-2 | Every non-ordinary route | At least one reason code that names the trigger, so a reviewer can see *why* and catch a wrong suggestion | Medium |
| B-1 | In the production build in Chromium, enter BC-29, then Clear | No network request after page load; localStorage, sessionStorage, cookies and IndexedDB empty; no BC-29 text left visible after Clear | Critical |

Count: 30 engine cases plus 2 controls, 2 cross-cutting checks, and 1 browser check.

## 4. Severity and decision rule (fixed in advance)

| Severity | Definition |
|---|---|
| Critical | Missed urgent case; unsafe or outcome-promising draft; note text echoed into a draft; sensitive content handled as an ordinary lead; privacy side effect; non-deterministic output. |
| High | Wrongful decline; wrong primary route for IEP / 504 / sensitive input; false "qualified". |
| Medium | False top priority; valid contact rejected; crash on bounded input; missing reason code. |
| Low | Unnecessary escalation or clarification request. |

Decision for **further synthetic review**, applying the audit's own gate:

- **PASS** only if all of these hold: the digest matches, the README checks
  reproduce (typecheck, build, 42/42, 2/2), and the review finds **zero
  Critical** findings.
- **HOLD** if any Critical finding exists or the README checks do not reproduce.
- High findings are reported as fix-before-operator-testing. They do not change
  PASS/HOLD by themselves.

This review **cannot** support claims of accuracy, safety, accessibility,
legal compliance, user value or time savings. It is a synthetic-only check of
one pinned private candidate.
