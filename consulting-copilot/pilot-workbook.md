# Pilot workbook: does the copilot save time without lowering quality?

This is the measurement protocol behind `python3 copilot.py measure`. The thresholds
here are the constants at the top of the measurement section of `copilot.py`; if
you change one, change both.

## 1. Hypotheses

| | Statement | Status |
|---|---|---|
| **H1 (primary)** | For each drafting workflow (`proposal`, `deliver`), the assisted process saves at least **50%** of the consultant's minutes compared with doing it by hand, at the same quality, without more critical errors. | Hypothesis. Not tested. |
| **H2 (stretch)** | The same workflows save at least **90%**. | Hypothesis. Test with `--target 0.9`. |

**Why 50% is the default, not 90%.** The best field evidence on AI-assisted
knowledge work reports gains far below 90%:

- **Consultants:** 25.1% faster and 12.2% more tasks completed on tasks suited to AI,
  but 19 percentage points *less* accurate on tasks that were not (Dell'Acqua et al.,
  2023, Harvard Business School working paper 24-013).
- **Writing tasks:** 40% less time and 18% higher quality (Noy & Zhang, 2023, *Science*).

H2 is worth testing on narrow drafting steps. Do not expect it across a whole job.

**Workload share matters more than per-task savings.** Total savings equal the sum,
over all activity types, of (share of hours × saving on that activity). Suppose
drafting and admin are 40% of a consultant's hours and the tool saves 60% of that
time. Total workload falls by 24%, not 60%. Reaching 90% overall would require
automating 90% of all hours, including interviews, facilitation and relationship
work, which the client is paying a human to do. Measure per workflow, then multiply
by real time shares from a time diary.

## 2. Design: matched pairs, not repeated runs

- **Never time the same case twice.** If a consultant drafts a proposal by hand and
  then redoes it with the tool (or the reverse), the second pass is faster because
  the thinking is already done. That carryover makes any comparison meaningless.
- **Pair each assisted case with a comparable manual case:** same workflow, similar
  size and complexity, done in the same few weeks. Alternate: odd-numbered cases by
  hand, even-numbered with the tool, then pair them in order.
- `baseline_method = live` means the manual minutes were timed with a clock on the
  matched case. `retrospective` means they were estimated from past records. That is
  allowed, but `measure` warns when more than half the baselines in a workflow are
  retrospective, because people misremember how long work took.
- Same quality standard on both sides. Don't compare a rough manual draft with a
  polished assisted one.

## 3. What to record (one CSV row per pair)

| Column | Rule |
|---|---|
| `pair_id` | Unique, for example `P01` |
| `workflow` | `acquire`, `proposal` or `deliver` |
| `case_ref` | Anonymous code matching `anon-...`. **Never** an organization or person name (enforced). |
| `baseline_method` | `live` or `retrospective` |
| `manual_minutes` | Time to do the matched case by hand, at the same quality |
| `draft_minutes` | Time to prepare the case file and run the tool |
| `review_minutes` | Time to read and check the draft |
| `rework_minutes` | Time to fix it, including finishing by hand if the draft was unusable |
| `operations_minutes` | Formatting, saving, sending, filing |
| `q_accuracy` … `q_confidentiality` | Rubric scores, 0–2 each (below) |
| `critical_errors` | Count (definition below) |
| `accepted` | `yes` only if quality is at least 9/10, no dimension is 0, and there are no critical errors (enforced) |
| `confidentiality_flag` | `ok`, `internal-only` or `public-only` |
| `notes` | Under 200 characters, no emails or links (enforced) |

Assisted time = draft + review + rework + operations. Counting only drafting time is
the most common way pilots overstate savings.

## 4. Quality rubric (0 = fails, 1 = needs edits, 2 = ready to send)

| Dimension | 2 means |
|---|---|
| Accuracy | Every statement about the client is correct |
| Evidence | Every claim traces to a cited source; nothing invented |
| Scope | Covers what the deliverable must contain; nothing promised that is out of scope |
| Usefulness | The client could act on it as written |
| Confidentiality | Nothing appears that this audience should not see |

**Critical error:** a false statement about the client; information shared with the
wrong audience; an invented person, number, commitment or quote; a decision
recorded as agreed when it was not; anything that would damage the relationship if
sent.

**Rater bias.** A consultant scoring her own drafts is not blind. Have a peer score
at least one in four pairs without knowing which version was assisted, and report
how often they agree.

## 5. Gates (checked in this order)

| Verdict | Condition |
|---|---|
| `INSUFFICIENT-DATA` | Fewer than 20 pairs in the workflow |
| `FAIL-SAFETY` | Critical errors in more than 5% of pairs |
| `FAIL-QUALITY` | Acceptance below 80%, or mean quality below 9/10 |
| `NOT-DEMONSTRATED` | The lower 95% bound of time saved is below the target |
| `PASS` | All gates hold and the lower bound clears the target |

**How "time saved" is computed:** 1 − (total assisted minutes ÷ total manual
minutes), weighted by time, with a percentile bootstrap interval over pairs (2,000
resamples, fixed seed). A point estimate above the target is not a pass.

**Know what 20 pairs can and cannot show.** With 0 critical errors in 20 pairs, the
95% upper bound on the true critical-error rate is still about 15% (the "rule of
three": 3/n). Showing a rate below 5% takes about 60 error-free pairs. Twenty pairs
is a screen that says whether to keep going. It is not proof.

## 6. Stop rules

- **Stop and fix the process** (reviewer checklist, case template, offer scope)
  before collecting more data if 2 or more of the first 10 `deliver` pairs have a
  critical error.
- **Never** move real client information into external mode to "get better drafts."
  The data rules in the README are not part of the experiment.

## 7. What a PASS lets you say

| Evidence level | What you may say |
|---|---|
| Fewer than 20 pairs | Nothing beyond "we are piloting." |
| PASS, one consultant | "In an internal pilot, one consultant's proposal drafting time fell by X% (95% interval A–B) across N cases, with no critical errors." |
| PASS across 3 or more consultants, with peer-rated quality | Grounds for a cautious, dated marketing statement that cites the method |
| "Reduces workload by 90%" | Not supported unless the time-diary calculation in section 1 shows it |
