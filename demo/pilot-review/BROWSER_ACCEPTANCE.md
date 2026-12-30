# Standalone browser acceptance — pilot review demo

`tests/browser-acceptance.mjs` drives the built demo in a real Chromium browser
and asserts what the unit tests cannot see: that the page is a standalone
document, that it makes no third-party request, and that the review gates hold
through the actual UI rather than only through the core API.

This is a bounded check of the demo's own behaviour. It is **not** AEOS P0
verification, a hosted-security sign-off, a P-TER-01 study approval, or evidence
about grading time, workload or learning.

## Why it exists

On 2026-12-29 a blank response could be given a numeric score on `main`. The
Claim criterion on R-004 displayed *"Response is blank. Not scored."* while the
score select and Revise button stayed enabled; choosing 4 recorded
*"Revised to 4"*. The same held for R-006 (off-topic) and for R-005's single
unscored `conventions` criterion.

Every unit test passed throughout. The core permitted the action and the UI only
changed a label, so nothing in the suite was positioned to notice. That is the
gap this check closes, and it closes it before a facilitator sits down with a
teacher rather than after.

## Result

| Base commit verified | `0d7e0802d8d70be31b4cc45af5b325207f560ac6` |
| --- | --- |
| Runner | Chromium via Playwright |
| Surfaces | `file://` (offline), a local HTTP host by `/index.html`, and the same host by directory index (`/`) |
| Result | **38/38 checks passed on each surface, 0 failed** |

**It catches the defect it was written for.** Run against the pre-fix build
(`339a5db`), the same harness reports **33/38, 5 failed**, naming the exact
fault:

```
FAIL  R-004 (blank) score, Revise and Accept are disabled on every unscored criterion
      — claim: score=false revise=false accept=true; evidence: …
FAIL  R-006 (off-topic) …
FAIL  R-005 (partially insufficient) — conventions: score=false revise=false accept=true
FAIL  Scripted numeric REVISE (scores 0–4) on every null criterion is denied
      — 45 attempted, 45 leaked: R-004/claim=0, R-004/claim=1, R-004/claim=2
```

A check that passes but would not have caught the bug is worth nothing, so that
run is part of the evidence, not a footnote.

## What it checks

**Standalone document integrity.** The CSP meta tag is byte-identical to the
reviewed policy; zero scripts appear before it; there are exactly three
first-party scripts and no inline script. A host that injects platform scripts
ahead of the CSP meta was rejected once before, so this is asserted rather than
assumed.

**Containment.** Every request is compared against the page's own origin, and
every asset URL against the demo's own assets resolved relative to the document
URL. Resolving them this way means a directory-index deployment (`…/pilot-review/`)
and query-stringed asset URLs compare correctly instead of being reported as
containment failures.

**Evidence gate.** Accept stays disabled on R-001 until every evidence quote has
been located, then unlocks.

**Unscored criteria stay unscored.** R-004 and R-006 have four null criteria;
R-005 has one. On all three the score select, Revise and Accept are disabled.
The UI is then bypassed and the core driven directly with every score 0–4
against every null criterion in the fixture set — 45 attempts, all denied.

**The guard is targeted, not a lockout.** R-005's scored criteria stay operable
and Flag stays enabled, so the blank-response path remains completable by
flagging and reasoned rejection.

**Decision gates.** Before inspection all three decisions are blocked. After
flagging every criterion, REJECT alone unlocks on R-004. Recording with no
reason is refused and records nothing. A reasoned REJECT reaches the completion
screen reporting that no scores were recorded.

**Reload is exercised against a live decision.** Reset is asserted first, then a
fresh decision is recorded and confirmed, and only then is the page reloaded. Run
straight after Reset the check would only prove an empty session stays empty, and
a build that persisted decisions across reloads would still have passed.

**Invalid evidence, injection, exports, keyboard, 390px.** R-010's bad
link is surfaced and blocks Accept until rejected, and rejecting it does not
re-enable accepting the prewritten score. R-007 warns that the embedded
instruction was not followed. Exports carry the schema id and both caveats, hold
only scalar aggregates, and leak no response ID, pseudonym, response text or
quote; the CSV is long-form `metric,value` with one row per JSON field, and every
null value is blank rather than a zero that would look measured. Reset and reload
each return all 12 responses to NOT STARTED. Tab reaches a real control. At a
390px viewport there is no document-level horizontal overflow and no visible
control under the 24px WCAG 2.5.8 (AA) floor.

## Running it

```bash
node demo/pilot-review/tests/browser-acceptance.mjs            # offline file://
node demo/pilot-review/tests/browser-acceptance.mjs <url>      # a hosted surface
```

It needs Playwright with a Chromium build available, resolved through CJS so an
install outside the repo is found without a hardcoded path. It exits non-zero if
any check fails and prints each failure with the observed values.

Run it before a usability session, and after any change to `app.js`,
`pilot-core.js` or `index.html`.

The file is deliberately **not** named `*.test.js`. The `pilot-demo` CI job runs
`node --test demo/pilot-review/tests/*.test.js` with no browser available, and
this check must not be swept into that glob.

## What this does not establish

- Nothing about any **hosted** surface other than the one it is pointed at.
  Running it against a URL checks that URL at that moment; the result does not
  transfer to another host or a later version.
- Containment here is **observational**: no request was made, which is not proof
  that none could be. Active exfiltration probing and CSP violation reporting
  were not performed.
- **Chromium only.** No Firefox, WebKit, screen-reader or real-mobile-hardware
  pass is claimed, and the 390px check emulates a viewport rather than a device.
- The demo remains synthetic, memory-only and mock-evaluated. Passing every
  check means the review workflow behaves as reviewed. It is not evidence that
  the workflow helps any teacher.
