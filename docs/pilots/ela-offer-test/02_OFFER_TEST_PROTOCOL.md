# ELA Offer Test — Protocol

**Status:** review-only draft. Nothing in this protocol authorizes or instructs outreach, charges, live checkout,
delivery, refunds, or launch. Every checkout/refund step described below is gated and test-mode only; passing a
gate does not authorize live activity.

## 1. Purpose and non-claims

The evidence question is whether individual teachers would pay for the bounded offer in
[01_BOUNDED_SCOPE_ONE_PAGER.md](01_BOUNDED_SCOPE_ONE_PAGER.md) at a pre-registered price, and whether delivery and
refunds could work. This framing is not an instruction to conduct a test.

The only ELA evidence is one 12-slide lesson artifact inspected in the founder's prior review; it was not
re-inspected in this PR, and its location is not in the repo. There is no evidence yet for teacher demand, live
support, billing, AI usage, or implementation outcomes. No AI request occurred in the reviewed audit, and broader
AEOS usage data was unavailable.

It cannot support claims about learning, time saved, AI quality, or implementation. A positive result is a
demand signal for this one offer at this one price, and nothing more.

## 2. Pre-registration (review-only template)

This blank table is for review only. Filling or committing it does not authorize contacting prospects or taking any
other live action.

| Field | Value |
| --- | --- |
| Hypothesis (one sentence) | |
| Price tested (must match the scope sheet) | |
| Prospect source and channel | |
| Number of prospects to contact (N) | |
| Test window (start date, end date) | |
| **ADVANCE threshold:** paid sales (S6) of N contacted | |
| **STOP threshold:** paid sales (S6) at or below which the offer is dropped | |
| **Safety threshold:** refunds or delivery failures that force STOP regardless of sales | |
| Frozen by / date / commit SHA | |

Report counts, not percentages, while N is under 30.

## 3. Test-mode checkout and refund gate

This checklist is gated and test-mode only. It does not authorize sending a live payment link, accepting a charge,
or switching to live mode. Any test evidence belongs in the founder's private store, never in GitHub; do not record
card numbers anywhere.

| # | Check | Pass (Y/N) | Evidence location | Date |
| --- | --- | --- | --- | --- |
| 3.1 | Checkout created in the payment provider's **test mode** at the scope-sheet price | | | |
| 3.2 | Test purchase completes and the receipt shows the correct price, seller name, and terms link | | | |
| 3.3 | Test refund completes and the provider shows the payment reversed | | | |
| 3.4 | Processing fee for the test transaction read from the provider (not estimated) | | | |
| 3.5 | Test transaction logged in the offer-test log with `payment_mode = test` and excluded from all counts | | | |
| 3.6 | Live mode remains out of scope and is not enabled under this review-only pack | | | |

## 4. Funnel stages

These definitions are for interpreting evidence only; they do not instruct anyone to create a contact, checkout,
payment, delivery, or refund event. Each stage is counted only when an event is independently observed. Stages are
never inferred from a later stage.

| Stage | Event that counts | Does **not** count |
| --- | --- | --- |
| S1 Contacted | Outreach message sent | Prospect identified but not contacted |
| S2 Replied | Any reply from the prospect | Automatic out-of-office replies |
| S3 Scope viewed | Prospect received the one-pager or saw it on a call | Link sent but no confirmation it was seen |
| S4 Stated intent | Prospect says they want to buy | Positive feedback, "interesting", or "maybe later" |
| S5 Checkout started | Provider shows a started checkout (leave blank if the provider cannot show this) | Link clicked with no checkout session |
| S6 Paid | Live-mode payment confirmed by the provider, if independently authorized outside this pack | Test-mode payments, promises to pay, invoices sent |
| S7 Delivered | Files sent to the buyer | Files prepared but not sent |
| S8 Receipt confirmed | Buyer confirms they received the files | Silence |
| R1 / R2 Refund | Refund requested / refund completed by the provider | |

**Revenue is the sum of S6 amounts minus completed refunds.** Stated intent (S4) is never reported as demand or
revenue.

## 5. Log fields — [templates/offer_test_log.csv](templates/offer_test_log.csv)

One row per prospect. The filled log lives in the private store. The copy in GitHub stays blank.

| Column | Rule |
| --- | --- |
| `prospect_id` | P01, P02, … Never a name or email. The ID-to-contact key lives only in the private store. |
| `source_channel` | Where the prospect came from, such as a referral or a teacher community |
| `role` | Self-described role, such as classroom teacher. Leave blank if not offered. |
| `s1_contacted_date` … `s8_receipt_confirmed_date` | ISO date (YYYY-MM-DD) of the observed event, otherwise blank |
| `payment_mode` | `live` or `test`. Test rows are excluded from every count. |
| `amount_paid_usd` | From the provider, at S6 |
| `refund_requested_date`, `refunded_date`, `refund_amount_usd` | From the provider |
| `stop_condition` | The scope-sheet stop condition that fired, if any |
| `notes_no_pii` | Free text. No names, emails, or student information. |

## 6. Unit economics — [templates/unit_economics_ledger.csv](templates/unit_economics_ledger.csv)

One row per paid sale. **Every cost carries a status: `ACTUAL` or `NOT MEASURED`.** No cost is estimated, averaged,
or copied from another product.

| Cost | Source that makes it `ACTUAL` |
| --- | --- |
| Processing fee | The provider's transaction record |
| Delivery time | Minutes logged at the time of delivery, not recalled afterwards |
| Labor cost | Delivery minutes × the hourly rate the DO sets once, in the pre-registration commit |
| AI cost | The AI provider's usage record for that sale. `0` is `ACTUAL` only when the delivery record shows no AI request was made for that sale. |
| Other direct cost | An invoice or receipt |

**Contribution margin** = net revenue − (processing fee + labor cost + AI cost + other direct cost).
It is computed only when every cost in the row is `ACTUAL`. Otherwise the cell reads `UNCALCULATED`.

**Starting position:** no AI request occurred in the reviewed audit, and broader AEOS usage data was unavailable.
AI cost per delivery is therefore `NOT MEASURED` until the first sale's own record exists.

## 7. Decision at the end of the test window

For review of independently collected evidence, compare the log with the thresholds in section 2. This framework
does not authorize collecting new evidence or taking live action. Choose exactly one:

| Decision | When |
| --- | --- |
| **STOP** | Paid sales at or below the STOP threshold, or the safety threshold was reached, or any scope-sheet stop condition fired |
| **REVISE** | Results fall between the thresholds; any change or further activity requires a separate review outside this pack |
| **ADVANCE** | Paid sales at or above the ADVANCE threshold, the safety threshold was not reached, and every sale has a complete ledger row |

ADVANCE means only that a separate review may be considered. It does not authorize a larger offer test, paid pilot,
marketing claims, platform work, or student-data use.

## 8. Review-only completion

This pack is a review-only draft. It does not become an operational test when its fields are filled, and it does not
authorize contacting prospects, accepting payments, delivering an offer, or issuing refunds.
