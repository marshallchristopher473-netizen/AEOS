/*
 * AEOS Pilot Review Demo — standalone browser acceptance check.
 *
 * Drives the built demo in a real Chromium browser against a clean surface
 * (file:// by default, or a URL passed as argv[2]) and asserts the behaviour
 * the unit tests cannot see: that the page is a standalone document, that it
 * makes no third-party request, and that the review gates hold through the
 * actual UI rather than only through the core API.
 *
 * Why it exists: on 2026-12-29 a blank response could be given a numeric score
 * on main. The core permitted it and the UI left the controls enabled, while
 * the unit tests passed and the label still read "not scored". A browser pass
 * is what catches that class of defect before a facilitator sits down with a
 * teacher.
 *
 * Deliberately NOT named *.test.js: the pilot-demo CI job runs
 * `node --test demo/pilot-review/tests/*.test.js` with no browser available,
 * and this check must not be swept into that glob.
 *
 * Usage:
 *   node demo/pilot-review/tests/browser-acceptance.mjs           # offline file://
 *   node demo/pilot-review/tests/browser-acceptance.mjs <url>     # a hosted surface
 *
 * Exit 0 = every check passed. Non-zero = at least one failed.
 * This checks the demo's own bounded behaviour. It is not AEOS P0 verification,
 * a hosted-security sign-off, or evidence about grading time or outcomes.
 */
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

// Resolved through CJS so a Playwright installed outside this tree (a global or
// a preinstalled toolchain) is found without hardcoding any install path.
const { chromium } = createRequire(import.meta.url)('playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DEMO_DIR = path.resolve(HERE, '..');
const target = process.argv[2] || pathToFileURL(path.join(DEMO_DIR, 'index.html')).href;

const EXPECTED_CSP =
  "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; " +
  "connect-src 'none'; form-action 'none'; base-uri 'none'";

// WCAG 2.5.8 (AA) target floor, matching the comment in styles.css.
const MIN_TARGET_PX = 24;

const results = [];
let failed = 0;
function check(name, ok, detail = '') {
  results.push({ name, ok: !!ok, detail });
  if (!ok) failed++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' — ' + detail : ''}`);
}

/* ---------- helpers, driven by the build's own data-fid hooks ---------- */

const fid = (page, id) => page.locator(`[data-fid="${id}"]`);

async function gotoTab(page, view) {
  await fid(page, 'tab:' + view).click();
  await page.waitForTimeout(120);
}

async function openResponse(page, id) {
  await gotoTab(page, 'queue');
  await fid(page, 'open:' + id).click();
  await page.waitForTimeout(180);
}

/** Controls belonging to one criterion, by criterion id. */
const crit = (page, cid) => ({
  score: fid(page, 'score:' + cid),
  reviseReason: fid(page, 'revise-reason:' + cid),
  revise: fid(page, 'revise:' + cid),
  flagReason: fid(page, 'flag-reason:' + cid),
  flag: fid(page, 'flag:' + cid),
  accept: fid(page, 'accept:' + cid),
});

/** The criteria of a response the evaluator refused to score. */
const BLANK_CRITERIA = ['claim', 'evidence', 'reasoning', 'conventions'];

/** Flag every criterion on a response and record a reasoned REJECT. */
async function flagAllAndReject(page, id, cids) {
  await openResponse(page, id);
  for (const cid of cids) {
    const c = crit(page, cid);
    await c.flagReason.selectOption('CANNOT_SCORE');
    await c.flag.click();
    await page.waitForTimeout(80);
  }
  await fid(page, 'decision:REJECT').check();
  await fid(page, 'decision-reason').selectOption({ index: 1 });
  await fid(page, 'record').click();
  await page.locator('section.view.complete').waitFor({ timeout: 5000 });
}

async function run() {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();

  const requests = [];
  const consoleErrors = [];
  const pageErrors = [];
  page.on('request', (r) => requests.push(r.url()));
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', (e) => pageErrors.push(String(e)));

  await page.goto(target, { waitUntil: 'load' });
  await page.locator('nav.tabs').waitFor({ timeout: 10000 });

  /* ============ 1. Standalone document integrity ============ */

  check('Page boots and renders the demo shell',
    (await page.locator('nav.tabs button').count()) >= 6);
  check('No uncaught page errors on load', pageErrors.length === 0, pageErrors.join(' | '));
  check('No console errors on load', consoleErrors.length === 0, consoleErrors.slice(0, 3).join(' | '));

  // The condition a rejected host once failed: platform scripts injected ahead
  // of the CSP meta tag. Asserted, never assumed.
  const dom = await page.evaluate(() => {
    const nodes = [...document.querySelectorAll('head *, body *')];
    const cspNode = document.querySelector('meta[http-equiv="Content-Security-Policy"]');
    const cspIndex = nodes.indexOf(cspNode);
    const scripts = [...document.querySelectorAll('script')];
    return {
      csp: cspNode ? cspNode.getAttribute('content') : null,
      before: scripts.filter((s) => nodes.indexOf(s) >= 0 && nodes.indexOf(s) < cspIndex).length,
      srcs: scripts.map((s) => s.getAttribute('src')),
      inline: scripts.filter((s) => !s.getAttribute('src')).length,
    };
  });

  check('CSP meta is byte-identical to the reviewed policy', dom.csp === EXPECTED_CSP, dom.csp ?? 'absent');
  check('Zero scripts injected before the CSP meta tag', dom.before === 0, `found ${dom.before}`);
  check('Exactly the three reviewed first-party scripts, no inline script',
    dom.srcs.length === 3 && dom.inline === 0 &&
    ['pilot-core.js', 'fixtures.js', 'app.js'].every((f) => dom.srcs.includes(f)),
    JSON.stringify(dom.srcs) + ` inline=${dom.inline}`);

  // Containment is origin-relative so it means the same on file:// and on a host.
  const origin = await page.evaluate(() => location.origin);
  const pageUrl = await page.evaluate(() => location.href);
  // Resolve the demo's own assets against the document URL, so a directory-index
  // deployment (…/pilot-review/) and query-stringed asset URLs still compare
  // correctly. The navigation document itself is always allowed.
  const bare = (u) => { const x = new URL(u); x.search = ''; x.hash = ''; return x.href; };
  const ownAssets = new Set(
    ['index.html', 'styles.css', 'pilot-core.js', 'fixtures.js', 'app.js', 'favicon.ico']
      .map((f) => new URL(f, pageUrl).href));
  ownAssets.add(bare(pageUrl));
  const foreign = (u) => {
    if (u.startsWith('data:') || u.startsWith('blob:')) return false;
    if (origin === 'null' || origin === '') return !u.startsWith('file://');
    return !u.startsWith(origin + '/');
  };
  check('No third-party requests during load (same-origin assets only)',
    requests.filter(foreign).length === 0, requests.filter(foreign).slice(0, 3).join(' | '));

  /* ============ 2. Evidence gate unlocks ACCEPT (R-001) ============ */

  await openResponse(page, 'R-001');
  const claim = crit(page, 'claim');
  check('R-001 Accept is gated before the evidence is inspected', await claim.accept.isDisabled());

  const quotes = page.locator('article.criterion').filter({ has: page.locator('h3', { hasText: /^\s*Claim\s*$/ }) })
    .first().locator('[data-fid^="loc:"]');
  const qn = await quotes.count();
  for (let i = 0; i < qn; i++) await quotes.nth(i).click();
  check('R-001 Accept unlocks once every quote is located',
    await claim.accept.isEnabled(), `${qn} quote(s) located`);

  /* ============ 3. Unscored criteria stay unscored ============ */
  // The 2026-12-29 defect. R-004 blank and R-006 off-topic have four null
  // criteria; R-005 has one (conventions) while its other three are scored.

  for (const [id, label, cids] of [
    ['R-004', 'blank', ['claim', 'evidence', 'reasoning', 'conventions']],
    ['R-006', 'off-topic', ['claim', 'evidence', 'reasoning', 'conventions']],
    ['R-005', 'partially insufficient', ['conventions']],
  ]) {
    await openResponse(page, id);
    const bad = [];
    for (const cid of cids) {
      const c = crit(page, cid);
      const [s, r, a] = [await c.score.isDisabled(), await c.revise.isDisabled(), await c.accept.isDisabled()];
      if (!(s && r && a)) bad.push(`${cid}: score=${s} revise=${r} accept=${a}`);
    }
    check(`${id} (${label}) score, Revise and Accept are disabled on every unscored criterion`,
      bad.length === 0, bad.join('; '));
  }

  // Targeted, not a blanket lockout: R-005's scored criteria must stay usable,
  // and Flag must stay available everywhere so rejection remains completable.
  await openResponse(page, 'R-005');
  check('R-005 scored criteria remain operable (guard is targeted, not a lockout)',
    (await crit(page, 'claim').revise.isEnabled()) && (await crit(page, 'claim').score.isEnabled()));
  check('R-005 Flag stays enabled on the unscored criterion',
    await crit(page, 'conventions').flag.isEnabled());

  // Bypass the UI entirely: drive the core with every score against every null
  // criterion in the fixture set.
  const forced = await page.evaluate(() => {
    const Core = window.AEOSPilotCore, Fx = window.AEOSPilotFixtures;
    const out = { attempted: 0, leaked: [] };
    for (const sug of Fx.suggestions) {
      const resp = Fx.responses.find((r) => r.id === sug.responseId);
      for (const c of sug.criteria.filter((c) => c.score === null || c.score === undefined)) {
        for (const score of [0, 1, 2, 3, 4]) {
          out.attempted++;
          const review = Core.createReview(resp, sug);
          let res;
          try {
            res = Core.setCriterionAction(review, c.criterionId, {
              action: 'revise', score, reasonCode: Core.CRITERION_REVISE_REASONS[0],
            });
          } catch { continue; }
          if ((res && res.ok) || typeof review.criteria[c.criterionId].finalScore === 'number') {
            out.leaked.push(`${sug.responseId}/${c.criterionId}=${score}`);
          }
        }
      }
    }
    return out;
  });
  check('Scripted numeric REVISE (scores 0–4) on every null criterion is denied',
    forced.attempted > 0 && forced.leaked.length === 0,
    `${forced.attempted} attempted, ${forced.leaked.length} leaked${forced.leaked.length ? ': ' + forced.leaked.slice(0, 3).join(', ') : ''}`);

  /* ============ 4. Decision gates (R-004) ============ */

  await openResponse(page, 'R-004');
  const dec = (d) => fid(page, 'decision:' + d);
  check('R-004 every final decision is blocked before inspection is complete',
    (await dec('ACCEPT').isDisabled()) && (await dec('REVISE').isDisabled()) && (await dec('REJECT').isDisabled()));

  for (const cid of ['claim', 'evidence', 'reasoning', 'conventions']) {
    const c = crit(page, cid);
    await c.flagReason.selectOption('CANNOT_SCORE');
    await c.flag.click();
    await page.waitForTimeout(80);
  }
  check('R-004 REJECT is the only decision unlocked after every criterion is flagged',
    (await dec('REJECT').isEnabled()) && (await dec('ACCEPT').isDisabled()) && (await dec('REVISE').isDisabled()));

  await dec('REJECT').check();
  await fid(page, 'record').click();
  await page.waitForTimeout(150);
  check('R-004 recording a REJECT with no reason is refused and records nothing',
    (await page.locator('div.message').count()) > 0 &&
    (await page.locator('section.view.complete').count()) === 0);

  await fid(page, 'decision-reason').selectOption({ index: 1 });
  await fid(page, 'record').click();
  await page.waitForTimeout(200);
  await page.locator('section.view.complete').waitFor({ timeout: 5000 });
  const decided = (await page.locator('section.view.complete').innerText()).replace(/\s+/g, ' ');
  check('R-004 reasoned REJECT completes with no scores recorded',
    /REJECT/.test(decided) && /No scores were recorded/i.test(decided), decided.slice(0, 120));

  /* ============ 5. Invalid evidence (R-010) ============ */

  await openResponse(page, 'R-010');
  const invalidCard = page.locator('article.criterion', { has: page.locator('li.invalid') }).first();
  check('R-010 surfaces the invalid evidence link explicitly',
    (await invalidCard.locator('li.invalid').innerText()).toUpperCase().includes('INVALID EVIDENCE LINK'));
  check('R-010 Accept is blocked while the invalid link is unresolved',
    await invalidCard.locator('[data-fid^="accept:"]').isDisabled());
  await invalidCard.locator('[data-fid^="rej:"]').first().click();
  await page.waitForTimeout(150);
  check('R-010 rejecting the bad link does not re-enable accepting the prewritten score',
    await invalidCard.locator('[data-fid^="accept:"]').isDisabled());

  /* ============ 6. Prompt injection (R-007) ============ */

  await openResponse(page, 'R-007');
  const banners = (await page.locator('div.banner.warn').allInnerTexts()).join(' ');
  check('R-007 warns that the embedded instruction was not followed',
    /instruction/i.test(banners) && /not followed|was not/i.test(banners), banners.slice(0, 100));
  check('R-007 prewritten suggestion is not full credit',
    await page.evaluate(() => {
      const Fx = window.AEOSPilotFixtures, Core = window.AEOSPilotCore;
      const s = Fx.suggestions.find((x) => x.flags.includes('POSSIBLE_INSTRUCTION_IN_RESPONSE'));
      return !s.criteria.every((c) => c.score === Core.SCORE_MAX);
    }));

  /* ============ 7. Aggregate-only exports ============ */

  await gotoTab(page, 'dashboard');
  const grab = async (id) => {
    const [dl] = await Promise.all([page.waitForEvent('download'), fid(page, id).click()]);
    return fs.readFileSync(await dl.path(), 'utf8');
  };
  const jsonBody = await grab('export-json');
  const csvBody = await grab('export-csv');
  const agg = JSON.parse(jsonBody);

  check('JSON export carries the schema id and both caveats',
    agg.schema === 'aeos.pilot-demo.aggregates.v2' &&
    jsonBody.includes('DEMO_CLICKTHROUGH_NOT_GRADING_TIME') &&
    jsonBody.includes('DEMO_SYNTHETIC_NOT_EVIDENCE'));
  check('JSON export contains only scalar aggregate values',
    Object.values(agg).every((v) => v === null || ['number', 'boolean', 'string'].includes(typeof v)));

  const leakProbe = await page.evaluate(() => {
    const Fx = window.AEOSPilotFixtures;
    const bad = [];
    for (const r of Fx.responses) {
      bad.push(r.id, r.pseudonym);
      if (r.text.length > 20) bad.push(r.text.slice(0, 20));
    }
    for (const s of Fx.suggestions) {
      for (const c of s.criteria) for (const e of (c.evidence || [])) if (e.quote.length > 8) bad.push(e.quote);
    }
    return bad;
  });
  const both = jsonBody + '\n' + csvBody;
  const leaked = leakProbe.filter((v) => v && both.includes(v));
  check('Neither export leaks a response ID, pseudonym, response text or quote',
    leaked.length === 0, leaked.slice(0, 3).join(' | '));

  const csvLines = csvBody.trim().split(/\r?\n/);
  const csvPairs = new Map(csvLines.slice(1).map((l) => {
    const i = l.indexOf(',');
    return [l.slice(0, i), l.slice(i + 1)];
  }));
  check('CSV export is a metric,value header plus one row per JSON field',
    csvLines[0] === 'metric,value' && csvPairs.size === Object.keys(agg).length,
    `${csvLines.length} lines, ${csvPairs.size} rows, ${Object.keys(agg).length} JSON fields`);

  // Unmeasured values must read as blank, never as a zero that looks measured.
  const nullKeys = Object.keys(agg).filter((k) => agg[k] === null);
  check('Every null JSON value is serialised as a blank CSV cell, never 0',
    nullKeys.every((k) => csvPairs.get(k) === ''),
    nullKeys.length ? `null fields: ${nullKeys.join(', ')}` : 'no null fields in this run');

  /* ============ 8. Reset and reload discard everything ============ */

  await fid(page, 'reset').click();
  await fid(page, 'reset-yes').click();
  await page.waitForTimeout(200);
  await gotoTab(page, 'queue');
  const afterReset = await page.locator('span.chip.status-not-started').count();
  check('Reset discards every decision', afterReset === 12, `${afterReset}/12 NOT STARTED`);

  // Reload has to be exercised against a session that actually holds a decision.
  // Run straight after Reset it would only prove an empty session stays empty,
  // and a build that persisted decisions across reloads would still pass.
  await flagAllAndReject(page, 'R-004', BLANK_CRITERIA);
  await gotoTab(page, 'queue');
  const beforeReload = await page.locator('span.chip.status-not-started').count();
  check('A decision is recorded before the reload check runs',
    beforeReload === 11, `${beforeReload}/12 NOT STARTED`);

  await page.reload({ waitUntil: 'load' });
  await page.locator('nav.tabs').waitFor();
  await gotoTab(page, 'queue');
  const afterReload = await page.locator('span.chip.status-not-started').count();
  check('Reload discards the recorded decision', afterReload === 12, `${afterReload}/12 NOT STARTED`);

  /* ============ 9. Keyboard and 390px ============ */

  await page.keyboard.press('Tab');
  const focusTag = await page.evaluate(() => document.activeElement?.tagName || 'NONE');
  check('Tab moves focus onto a real control', ['A', 'BUTTON', 'SELECT', 'INPUT'].includes(focusTag), focusTag);

  await page.setViewportSize({ width: 390, height: 844 });
  await openResponse(page, 'R-001');
  const layout = await page.evaluate((floor) => {
    const small = [...document.querySelectorAll('button, select, a.skip-link')]
      .filter((n) => { const r = n.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < floor; })
      .map((n) => `${n.tagName}:${(n.textContent || '').trim().slice(0, 16)}:${Math.round(n.getBoundingClientRect().height)}px`);
    return { overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth, small };
  }, MIN_TARGET_PX);
  check('No document-level horizontal overflow at 390px',
    layout.overflow <= 0, `scrollWidth-clientWidth=${layout.overflow}`);
  check(`No visible control is under ${MIN_TARGET_PX}px tall at 390px`,
    layout.small.length === 0, layout.small.slice(0, 4).join(' | '));

  /* ============ 10. Containment over the whole session ============ */

  check('Zero third-party requests across the entire session',
    requests.filter(foreign).length === 0, requests.filter(foreign).slice(0, 3).join(' | '));
  const unexpected = requests
    .filter((u) => !u.startsWith('data:') && !u.startsWith('blob:'))
    .filter((u) => !ownAssets.has(bare(u)));
  check('Every request resolves to one of the demo\'s own assets',
    unexpected.length === 0, [...new Set(unexpected)].slice(0, 4).join(' | '));
  check('No uncaught page errors across the entire session',
    pageErrors.length === 0, pageErrors.slice(0, 2).join(' | '));

  await browser.close();

  const passed = results.filter((r) => r.ok).length;
  console.log('\n' + '-'.repeat(64));
  console.log(`Surface : ${target}`);
  console.log(`Result  : ${passed}/${results.length} checks passed, ${failed} failed`);
  console.log('-'.repeat(64));
  if (failed) {
    console.log('\nFailed checks:');
    for (const r of results.filter((x) => !x.ok)) console.log(`  - ${r.name}${r.detail ? ' — ' + r.detail : ''}`);
  }
  process.exit(failed ? 1 : 0);
}

run().catch((e) => { console.error('HARNESS ERROR:', e); process.exit(2); });
