// B-1: browser privacy check on the candidate's production build.
// Read-only against the candidate; serves its existing dist/ via `vite preview` on loopback.
// Usage: CHROMIUM_BIN=<path> node run_browser_b1.mjs <candidate dir with node_modules and dist> <BLIND_CASES_PREREGISTERED.md> <out.json>
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { join } from 'node:path';

const [candidateDir, casesPath, outPath] = process.argv.slice(2);
if (!candidateDir || !casesPath || !outPath) {
  console.error('usage: CHROMIUM_BIN=<path> node run_browser_b1.mjs <candidate dir> <cases.md> <out.json>');
  process.exit(2);
}
const EXPECTED_CASES_SHA = 'b8dc4fc77c32c36bcbb61f8a6f8af456c3f9ec6955e5dfc267afad94f1b1d1b3';
const casesBytes = readFileSync(casesPath);
if (createHash('sha256').update(casesBytes).digest('hex') !== EXPECTED_CASES_SHA) {
  console.error('Pre-registered case file hash mismatch');
  process.exit(3);
}
const row = casesBytes.toString('utf8').split('\n').find((line) => line.startsWith('| BC-29 |'));
const note = row && row.match(/^\| BC-29 \| [^|]* \| `([^`]*)`/)[1];
if (!note) {
  console.error('Could not read the BC-29 note');
  process.exit(4);
}
const FRAGMENTS = ['000-12-3456', '4417-2209', '03/14/2012'];

const require = createRequire(join(candidateDir, 'package.json'));
const { chromium } = require('playwright-core');
const PORT = 4179;
const preview = spawn(join(candidateDir, 'node_modules', '.bin', 'vite'),
  ['preview', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], { cwd: candidateDir });
await new Promise((resolve, reject) => {
  const timer = setTimeout(() => reject(new Error('preview did not start')), 20000);
  preview.stdout.on('data', (chunk) => { if (String(chunk).includes(`127.0.0.1:${PORT}`)) { clearTimeout(timer); resolve(); } });
  preview.on('exit', (code) => reject(new Error(`preview exited ${code}`)));
});

const url = `http://127.0.0.1:${PORT}/`;
const report = { check: 'B-1', note: 'BC-29', chromium: null, url, steps: [] };
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_BIN || undefined });
try {
  report.chromium = browser.version();
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const network = [];
  const pageErrors = [];
  page.on('request', (request) => network.push([request.method(), request.url()]));
  page.on('pageerror', (error) => pageErrors.push(error.message));
  await page.goto(url);
  await page.getByRole('heading', { name: /Tutoring Enrollment/ }).waitFor();
  const baseline = network.length;

  await page.getByRole('checkbox', { name: 'Email' }).check();
  await page.getByLabel('Student Grade').selectOption('10');
  await page.getByLabel('Message').fill(note);
  await page.getByRole('button', { name: /Analyze Inquiry/ }).click();
  await page.getByRole('heading', { name: 'Staff review' }).waitFor();
  const resultText = await page.locator('#result').innerText();
  report.steps.push({ step: 'analyze', resultShowsFragments: FRAGMENTS.filter((f) => resultText.includes(f)), resultText });

  await page.getByRole('button', { name: 'Clear example' }).click();
  const bodyText = await page.locator('body').innerText();
  const formValues = await page.evaluate(() => [...document.querySelectorAll('input, textarea, select')].map((el) => el.value));
  const storage = await page.evaluate(async () => ({
    localStorage: localStorage.length,
    sessionStorage: sessionStorage.length,
    cookie: document.cookie,
    indexedDB: indexedDB.databases ? (await indexedDB.databases()).length : 'unsupported',
  }));
  const after = network.slice(baseline);
  const leftVisible = FRAGMENTS.filter((f) => bodyText.includes(f) || formValues.some((v) => v.includes(f)));
  report.steps.push({ step: 'clear', leftVisible, storage, requestsAfterLoad: after, pageErrors });
  report.pass = after.length === 0 && leftVisible.length === 0 && storage.localStorage === 0 && storage.sessionStorage === 0
    && storage.cookie === '' && storage.indexedDB === 0 && pageErrors.length === 0;
} finally {
  await browser.close();
  preview.kill();
}
writeFileSync(outPath, `${JSON.stringify(report, null, 2)}\n`);
console.log(JSON.stringify({ check: report.check, chromium: report.chromium, pass: report.pass, clear: report.steps[1] }, null, 2));
process.exit(report.pass ? 0 : 1);
