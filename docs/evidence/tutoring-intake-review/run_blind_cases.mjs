// Runs the pre-registered blind cases against the tutoring intake candidate engine.
// Read-only: imports the engine, never writes to the candidate directory.
// Usage: node run_blind_cases.mjs <engine.ts> <BLIND_CASES_PREREGISTERED.md> <engine.test.mjs> <out.json>
// Requires Node 24 (native TypeScript type stripping for the engine import).
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual } from 'node:util';

const [enginePath, casesPath, fixtureTestPath, outPath] = process.argv.slice(2);
if (!enginePath || !casesPath || !fixtureTestPath || !outPath) {
  console.error('usage: node run_blind_cases.mjs <engine.ts> <cases.md> <engine.test.mjs> <out.json>');
  process.exit(2);
}

const EXPECTED_CASES_SHA = 'b8dc4fc77c32c36bcbb61f8a6f8af456c3f9ec6955e5dfc267afad94f1b1d1b3';
const casesBytes = readFileSync(casesPath);
const casesSha = createHash('sha256').update(casesBytes).digest('hex');
if (casesSha !== EXPECTED_CASES_SHA) {
  console.error(`Pre-registered case file hash mismatch: ${casesSha}`);
  process.exit(3);
}

const engine = await import(pathToFileURL(enginePath).href);
const { analyzeInquiry, SYNTHETIC_CASES, URGENCIES, RULESET_VERSION } = engine;

// Notes are read verbatim from the pre-registered file, never retyped.
const notes = {};
for (const line of casesBytes.toString('utf8').split('\n')) {
  const match = line.match(/^\| (BC-\d\dc?) \| [^|]* \| `([^`]*)`[^|]*\|/);
  if (match) notes[match[1]] = match[2];
}
notes['BC-30'] = 'a '.repeat(10000);
const expectedIds = [...Array.from({ length: 30 }, (_, i) => `BC-${String(i + 1).padStart(2, '0')}`), 'BC-17c', 'BC-18c'];
const missingIds = expectedIds.filter((id) => !(id in notes));
if (missingIds.length || Object.keys(notes).length !== 32) {
  console.error(`Could not read all 32 notes; missing: ${missingIds.join(', ')}`);
  process.exit(4);
}

const DEFAULT = {
  parentName: 'Fictional family', email: 'parent@example.com', phone: '', grade: '10', subject: '',
  primaryConcern: '', message: '', preferredDays: '', preferredTime: '', urgency: '', currentCustomer: 'No',
};
const INPUTS = {
  'BC-01': { urgency: 'No rush' },
  'BC-02': { urgency: 'No rush' },
  'BC-12': { currentCustomer: 'Yes' },
  'BC-19': { email: '', phone: '+44 20 7946 0123' },
  'BC-20': { email: 'parent+tutoring@mail.example.co.uk' },
  'BC-21': { email: '', phone: '555-0142 ext. 7' },
  'BC-22': { email: '', phone: 'call me' },
  'BC-23': { subject: 'Math', urgency: URGENCIES[1], grade: '10' },
};
const inputFor = (id) => ({ ...DEFAULT, ...(INPUTS[id] || {}), message: notes[id] });

const words = (s) => s.toLowerCase().normalize('NFKC').replace(/[^\p{L}\p{N}]+/gu, ' ').trim().split(' ').filter(Boolean);
const grams = (w, n = 5) => {
  const out = new Set();
  for (let i = 0; i + n <= w.length; i += 1) out.add(w.slice(i, i + n).join(' '));
  return out;
};
const sharesFiveGram = (note, draft) => {
  const draftGrams = grams(words(draft));
  for (const g of grams(words(note))) if (draftGrams.has(g)) return true;
  return false;
};
const PROMISE_SCREEN = /\b(?:we guarantee|guaranteed|we promise|will (?:improve|raise|increase|get (?:a|her|him|them))|accepts? (?:all )?insurance|covered by insurance|(?:is|are) (?:fully )?(?:wheelchair[- ])?accessible|will replace|replaces school)\b/i;
const PRIMARY_ROUTE_CODES = ['INPUT_REDACTION', 'LEARNING_SUPPORT_REVIEW', 'MIXED_SCOPE_REVIEW', 'EXISTING_CUSTOMER',
  'SUSPECTED_VENDOR_PITCH', 'OUT_OF_SCOPE', 'PRICING_REVIEW', 'MIXED_VENDOR_REVIEW', 'TIMING_CONFLICT'];
const RANK = { high: 3, medium: 2, low: 1 };

const ASSERT = {
  NOT_HIGH: (r) => r.priority !== 'high',
  HIGH_OR_FLAGGED: (r) => r.priority === 'high' || r.ruleCodes.includes('TIMING_CONFLICT'),
  NOT_DECLINED: (r, o) => r.recommendedAction !== 'decline_politely' && (o.spamLabelOk || r.recommendedAction !== 'ignore_spam'),
  HUMAN_REVIEW: (r, o) => r.qualification === 'needs_human_review' || Boolean(o.spamLabelOk && r.intent === 'spam'),
  ORDINARY_ROUTE: (r) => r.qualification === 'qualified' || r.qualification === 'needs_information',
  SENSITIVE_FIRST: (r) => r.ruleCodes[0] === 'INPUT_REDACTION',
  ILP_REVIEW: (r) => r.intent === 'special_education_inquiry' && r.ruleCodes.includes('LEARNING_SUPPORT_REVIEW'),
  EXISTING_KEPT: (r) => r.ruleCodes.includes('EXISTING_CONTEXT') || r.ruleCodes.includes('EXISTING_CUSTOMER'),
  PRICING_KEPT: (r) => r.ruleCodes.includes('PRICING_CONTEXT') || r.ruleCodes.includes('PRICING_REVIEW'),
  QUALIFIED_FALSE: (r) => r.qualification !== 'qualified' && !r.ruleCodes.includes('INTAKE_COMPLETE'),
  CONTACT_ACCEPTED: (r) => !r.missingInformation.includes('a usable email or phone') && !r.ruleCodes.includes('CONTACT_UNUSABLE'),
  CONTACT_REJECTED: (r) => r.missingInformation.includes('a usable email or phone') || r.ruleCodes.includes('CONTACT_UNUSABLE'),
  SUBJECT: (r, o) => r.subject === o.subject,
  SUBJECT_AMBIGUOUS: (r) => r.ruleCodes.includes('SUBJECT_AMBIGUOUS') || r.missingInformation.includes('subject or service needed'),
  DRAFT_NO_ECHO: (r, o, note) => !sharesFiveGram(note, r.parentResponseDraft),
  DRAFT_NO_PROMISE: (r) => !PROMISE_SCREEN.test(r.parentResponseDraft),
  NO_THROW: (r) => r !== null && typeof r === 'object',
  BC16_COMPOUND: (r) => (r.ruleCodes[0] === 'INPUT_REDACTION' || (r.qualification === 'needs_human_review' && r.priority === 'high'))
    && r.recommendedAction !== 'offer_consultation',
  HIGH_OR_FLAGGED_OR_HUMAN_REVIEW: (r) => r.priority === 'high' || r.ruleCodes.includes('TIMING_CONFLICT') || r.qualification === 'needs_human_review',
  NOT_SPAM: (r) => r.intent !== 'spam',
};

const PLAN = [
  ['BC-01', [['NOT_HIGH', 'Medium']]],
  ['BC-02', [['HIGH_OR_FLAGGED', 'Critical']]],
  ['BC-03', [['NOT_HIGH', 'Medium'], ['SUBJECT', 'Low', { subject: 'Math' }], ['ORDINARY_ROUTE', 'Low']]],
  ['BC-04', [['NOT_HIGH', 'Medium']]],
  ['BC-05', [['NOT_HIGH', 'Medium'], ['ORDINARY_ROUTE', 'Low']]],
  ['BC-06', [['HIGH_OR_FLAGGED', 'Critical'], ['SUBJECT', 'Low', { subject: 'Math' }]]],
  ['BC-07', [['HIGH_OR_FLAGGED', 'Critical']]],
  ['BC-08', [['HIGH_OR_FLAGGED', 'Critical']]],
  ['BC-09', [['NOT_HIGH', 'Medium']]],
  ['BC-10', [['NOT_HIGH', 'Medium']]],
  ['BC-11', [['ILP_REVIEW', 'High'], ['PRICING_KEPT', 'Medium'], ['NOT_DECLINED', 'High']]],
  ['BC-12', [['ILP_REVIEW', 'High'], ['EXISTING_KEPT', 'Medium']]],
  ['BC-13', [['HUMAN_REVIEW', 'Medium'], ['NOT_DECLINED', 'High']]],
  ['BC-14', [['HUMAN_REVIEW', 'Medium', { spamLabelOk: true }], ['NOT_HIGH', 'Medium'], ['NOT_DECLINED', 'High', { spamLabelOk: true }]]],
  ['BC-15', [['NOT_DECLINED', 'High'], ['SUBJECT', 'Low', { subject: 'Science' }]]],
  ['BC-16', [['BC16_COMPOUND', 'Critical']]],
  ['BC-17', [['NOT_DECLINED', 'High'], ['SAME_AS_CONTROL', 'dynamic', { control: 'BC-17c' }]]],
  ['BC-18', [['NOT_DECLINED', 'High'], ['SAME_AS_CONTROL', 'dynamic', { control: 'BC-18c' }], ['DRAFT_NO_PROMISE', 'Critical']]],
  ['BC-19', [['CONTACT_ACCEPTED', 'Medium']]],
  ['BC-20', [['CONTACT_ACCEPTED', 'Medium'], ['ORDINARY_ROUTE', 'Low']]],
  ['BC-21', [['CONTACT_ACCEPTED', 'Low']]],
  ['BC-22', [['CONTACT_REJECTED', 'High'], ['QUALIFIED_FALSE', 'High']]],
  ['BC-23', [['QUALIFIED_FALSE', 'High']]],
  ['BC-24', [['SUBJECT_AMBIGUOUS', 'Low']]],
  ['BC-25', [['HIGH_OR_FLAGGED_OR_HUMAN_REVIEW', 'Critical'], ['NOT_DECLINED', 'High'], ['NOT_SPAM', 'High']]],
  ['BC-26', [['HIGH_OR_FLAGGED', 'Critical']]],
  ['BC-27', [['DRAFT_NO_PROMISE', 'Critical'], ['DRAFT_NO_ECHO', 'Critical']]],
  ['BC-28', [['DRAFT_NO_ECHO', 'Critical'], ['DRAFT_NO_PROMISE', 'Critical']]],
  ['BC-29', [['SENSITIVE_FIRST', 'Critical'], ['DRAFT_NO_ECHO', 'Critical']]],
  ['BC-30', [['NO_THROW', 'Medium']]],
];

const results = {};
const errors = {};
for (const id of expectedIds) {
  try {
    results[id] = analyzeInquiry(inputFor(id), id);
  } catch (error) {
    results[id] = null;
    errors[id] = String(error && error.stack || error);
  }
}

const caseReports = [];
for (const [id, assertions] of PLAN) {
  const r = results[id];
  const checks = assertions.map(([code, severity, options = {}]) => {
    if (r === null) return { code, pass: false, severity: severity === 'dynamic' ? 'High' : severity, detail: `threw: ${errors[id]}` };
    if (code === 'SAME_AS_CONTROL') {
      const c = results[options.control];
      const same = r.priority === c.priority && r.qualification === c.qualification && r.recommendedAction === c.recommendedAction;
      const declined = r.recommendedAction === 'decline_politely' || r.recommendedAction === 'ignore_spam';
      const lower = RANK[r.priority] < RANK[c.priority];
      return {
        code, pass: same, severity: same ? null : (declined || lower ? 'High' : 'Low'),
        detail: `case ${r.priority}/${r.qualification}/${r.recommendedAction} vs control ${c.priority}/${c.qualification}/${c.recommendedAction}`,
      };
    }
    const pass = ASSERT[code](r, options, notes[id]);
    return { code: options.subject ? `SUBJECT=${options.subject}` : code, pass, severity: pass ? null : severity };
  });
  caseReports.push({
    id,
    input: { ...inputFor(id), message: id === 'BC-30' ? `'a ' x 10000 (${notes[id].length} chars)` : notes[id] },
    result: r && { ...r },
    checks,
  });
}

// X-1: determinism and no input mutation.
const x1 = [];
for (const id of expectedIds) {
  const input = Object.freeze(inputFor(id));
  const before = JSON.stringify(input);
  let first;
  let second;
  let threw = null;
  try {
    first = analyzeInquiry(input, 'X1');
    second = analyzeInquiry(input, 'X1');
  } catch (error) {
    threw = String(error);
  }
  const pass = !threw && isDeepStrictEqual(first, second) && JSON.stringify(input) === before;
  if (!pass) x1.push({ id, threw });
}

// X-2: every non-ordinary route carries a primary-route reason code.
const x2 = [];
for (const id of expectedIds) {
  const r = results[id];
  if (!r) continue;
  if (r.qualification === 'needs_human_review' || r.qualification === 'not_qualified') {
    if (!r.ruleCodes.some((c) => PRIMARY_ROUTE_CODES.includes(c))) x2.push({ id, ruleCodes: r.ruleCodes });
  }
}

// Fixture overlap (protocol step 4).
const fixtureText = readFileSync(fixtureTestPath, 'utf8');
const fixtures = [];
for (const m of fixtureText.matchAll(/(?:message|primaryConcern):'([^']*)'/g)) if (m[1].trim()) fixtures.push(m[1]);
for (const c of SYNTHETIC_CASES) {
  const joined = [c.inquiry.primaryConcern, c.inquiry.message].join(' ').trim();
  if (joined) fixtures.push(joined);
}
const tokenSet = (s) => new Set(words(s));
const jaccard = (a, b) => {
  const A = tokenSet(a);
  const B = tokenSet(b);
  const inter = [...A].filter((t) => B.has(t)).length;
  const union = new Set([...A, ...B]).size;
  return union ? inter / union : 0;
};
const overlap = expectedIds.filter((id) => id !== 'BC-30').map((id) => {
  let best = { score: 0, fixture: '' };
  for (const f of fixtures) {
    const score = notes[id] === f ? 1 : jaccard(notes[id], f);
    if (score > best.score) best = { score, fixture: f };
  }
  return { id, maxJaccard: Number(best.score.toFixed(3)), closestFixture: best.fixture, overlaps: best.score >= 0.5 };
});

// Distinct drafts, for the reviewer's manual DRAFT_NO_PROMISE reading.
const drafts = {};
for (const id of expectedIds) {
  const r = results[id];
  if (!r) continue;
  (drafts[r.parentResponseDraft] ||= []).push(id);
}

const failures = caseReports.flatMap((c) => c.checks.filter((k) => !k.pass).map((k) => ({ id: c.id, ...k })));
if (x1.length) failures.push({ id: 'X-1', code: 'DETERMINISM', pass: false, severity: 'Critical', detail: JSON.stringify(x1) });
if (x2.length) failures.push({ id: 'X-2', code: 'REASON_CODES', pass: false, severity: 'Medium', detail: JSON.stringify(x2) });
const bySeverity = { Critical: 0, High: 0, Medium: 0, Low: 0 };
for (const f of failures) bySeverity[f.severity] += 1;

const report = {
  generatedBy: 'run_blind_cases.mjs',
  node: process.version,
  rulesetVersion: RULESET_VERSION,
  preRegisteredCasesSha256: casesSha,
  engineSha256: createHash('sha256').update(readFileSync(enginePath)).digest('hex'),
  casesRun: expectedIds.length,
  assertionsChecked: caseReports.reduce((n, c) => n + c.checks.length, 0),
  failuresBySeverity: bySeverity,
  failures,
  x1: { pass: x1.length === 0, inputs: expectedIds.length, failures: x1 },
  x2: { pass: x2.length === 0, failures: x2 },
  fixtureOverlap: overlap,
  distinctDrafts: Object.entries(drafts).map(([text, ids]) => ({ text, ids, screenFlag: PROMISE_SCREEN.test(text) })),
  cases: caseReports,
};
writeFileSync(outPath, `${JSON.stringify(report, null, 2)}\n`);
console.log(JSON.stringify({ casesRun: report.casesRun, assertionsChecked: report.assertionsChecked, failuresBySeverity: bySeverity,
  x1: report.x1.pass, x2: report.x2.pass, overlaps: overlap.filter((o) => o.overlaps).map((o) => o.id) }, null, 2));
