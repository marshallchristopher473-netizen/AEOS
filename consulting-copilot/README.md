# Consulting Copilot

A draft-only command-line tool for a solo nonprofit consultant. It turns a small,
structured case file into the three documents that consume most non-billable
time — a prospect screen with an outreach draft, a scoped proposal, and a
session summary with a decision log — and it measures whether that actually
saves time.

**Status: prototype.** No time-saving or quality claim has been validated. The
`measure` command and [`pilot-workbook.md`](pilot-workbook.md) exist to test the
claim before anyone makes it.

## Quick start

Python 3.10+ and nothing else (standard library only).

```sh
cd consulting-copilot
python3 -m unittest -v                                   # 54 tests
python3 copilot.py acquire  fixtures/example-public.json --today 2026-11-29
python3 copilot.py proposal fixtures/example-public.json
python3 copilot.py deliver  fixtures/example-session.json
python3 copilot.py measure  timings-example.csv
python3 copilot.py proposal fixtures/example-public.json --out proposal-draft.md  # never overwrites
```

## What each command does

| Command | Input | Output | Data allowed |
|---|---|---|---|
| `acquire` | Public evidence about a prospect | Fit verdict (PURSUE / NURTURE / SKIP / DO-NOT-CONTACT) and, for PURSUE only, an outreach draft | Public or synthetic only |
| `proposal` | Case file | Proposal draft: understanding, objectives, scope, exclusions, timeline, fee placeholder, acceptance | Any (external model: public/synthetic only) |
| `deliver` | Session notes and decisions | Summary, decision log, "before circulating" checklist; unconfirmed owners and dates are flagged | Any (external model: public/synthetic only) |
| `measure` | Paired timing log (CSV) | Time saved with a 95% interval, acceptance, critical errors, pilot verdict | Anonymized only |

Every draft starts with a `DRAFT` banner, cites its evidence as `[E1]`, `[E2]`…,
and leaves names, fees and dates the tool cannot know as `[PLACEHOLDERS]`.
**Nothing is ever sent.** The consultant reviews, edits and sends.

## Data rules

Each case file carries a `classification`:

| Classification | Meaning | Local provider | DeepSeek provider |
|---|---|---|---|
| `synthetic` | Invented for testing | Yes | Only if every evidence item is `public`, with `--consent-external` |
| `public` | Published information only | Yes | With `--consent-external` |
| `internal` | Client information | Yes | **Refused** |
| `restricted` | Sensitive client information (conflicts, personnel, finances, equity findings) | Yes | **Refused** |

The refusal happens before any network setup and is covered by tests. Public
evidence must carry an `https://` source; internal evidence must not carry a
link, so private document URLs never end up in a draft.

### About the DeepSeek provider

- **Default is local.** `--provider local` is a deterministic template engine with
  no network access. It is not AI. It is the baseline the AI must beat.
- **Models** (checked against DeepSeek's changelog on 2026-11-29): `deepseek-flash`
  (default; currently served by DeepSeek-V4.1-Flash-1017) and `deepseek-v4-pro`.
  `deepseek-chat` and `deepseek-reasoner` were retired on 2026-07-24. Re-check
  <https://api-docs.deepseek.com/updates/> before changing `MODELS`.
- **Training terms.** DeepSeek's Open Platform privacy policy lists using service
  content to train and improve its models. That is why external mode is limited to
  public or synthetic cases. Even if an opt-out setting is offered, do not treat it
  as the only safeguard. Restricted work stays local unless a written data
  processing agreement that prohibits training is in place and reviewed.
- **Output is checked, not trusted.** A model revision is rejected (and the local
  draft kept) if it changes the banner, invents or drops a citation, adds a link,
  fills a placeholder, or removes the confidentiality notice. Quoted evidence is
  treated as data: brackets inside excerpts are neutralized so a web page cannot
  forge a citation or placeholder.
- Set the key in your shell (`export DEEPSEEK_API_KEY=...`), never in a file in
  this repository.

## Case file format

See [`fixtures/example-public.json`](fixtures/example-public.json) and
[`fixtures/example-session.json`](fixtures/example-session.json). Unknown fields
are rejected so typos fail loudly.

```jsonc
{
  "organization": "Sample Community Foundation",
  "classification": "public",            // synthetic | public | internal | restricted
  "offer": "alignment",                  // key in OFFERS (copilot.py)
  "evidence": [
    {"id": "E1", "kind": "public", "excerpt": "...", "date": "2026-10-15",
     "url": "https://example.org/..."}   // url required for public, forbidden for internal
  ],
  "fit": {                               // used by acquire
    "suppressed": false,                 // conflict of interest, prior-employer restriction, opt-out
    "trigger": "leadership-transition", "trigger_id": "E1",
    "buyer_path": true, "funding_path": true
  },
  "decisions": [                         // used by deliver
    {"action": "...", "owner": null, "due": null, "status": "proposed", "evidence_id": "E1"}
  ]
}
```

Offers (`alignment`, `governance`, `transition`, `accountability`, `equity`,
`strategy`) live in the `OFFERS` table in `copilot.py`. Each consultant edits that
table to match their own practice.

## Where real client data goes

**Not in this repository.** It is public. Keep real case files and live timing
logs in the consultant's own encrypted storage. As a backstop, `private/`,
`*.private.json`, `*.private.csv` and `timings-live*.csv` are git-ignored here.
Keep the table that maps anonymous codes (`anon-proposal-01`) to real clients
somewhere else entirely, and never send it to a model.

## Measuring

Follow [`pilot-workbook.md`](pilot-workbook.md). In short: log at least 20
matched pairs per workflow, score quality on a 0–10 rubric, record critical
errors, and run `python3 copilot.py measure your-log.csv --target 0.5`. The
verdict is `PASS` only if the **lower** 95% bound of time saved clears the
target and the safety and quality gates hold.
