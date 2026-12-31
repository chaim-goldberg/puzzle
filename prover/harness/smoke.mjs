// Runs inside the container and reports through the exit code. The codes are listed in run_one.py.
//
// smoke.mjs load job.json   import the package
// smoke.mjs use  job.json   run use() on the two cases and compare
// smoke.mjs own  repo/      run the repo's own `npm test`

import { spawn } from "node:child_process";
import { readFileSync, writeFileSync, writeSync } from "node:fs";
import { join } from "node:path";

const [phase, path] = process.argv.slice(2);
const BROWSER = /\b(window|document|navigator|self|location|localStorage|HTMLElement|customElements|requestAnimationFrame|XMLHttpRequest) is not defined/;

const quit = process.reallyExit.bind(process); // taken before the package loads

// Not process.exit: that runs the package's own exit handlers, and they can change the code.
function finish(code, line) {
  const text = "\nprove: " + String(line).split(/\s+/).join(" ") + "\n";
  for (let tries = 0; tries < 200; tries++) {
    try {
      writeSync(1, text);
      break;
    } catch { // the pipe is full of the package's output: give the reader 10 ms
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 10);
    }
  }
  quit(code);
}

function told(error) {
  return `${error?.name ?? typeof error}: ${error?.message ?? error}`.slice(0, 400);
}

// The code for a failure caused by where we run the package, not by the package.
function surroundings(error) {
  const text = String(error?.message);
  if (BROWSER.test(text)) return 46;
  return text.includes("cannot open shared object file") ? 48 : null;
}

// True unless the innermost frame outside Node itself is in an installed package.
function raisedByUs(error) {
  const frames = String(error?.stack).split("\n").filter((l) => /^\s+at /.test(l) && !l.includes("node:"));
  return !frames[0]?.includes("/node_modules/");
}

// True if the planned name itself can't be imported from here. A missing dependency is imported from the package.
function wrongName(error) {
  return ["ERR_MODULE_NOT_FOUND", "ERR_PACKAGE_PATH_NOT_EXPORTED"].includes(error?.code) &&
    String(error.message).split("\n")[0].endsWith(`imported from ${import.meta.filename}`);
}

function matches(got, { expected, tolerance }) {
  if (tolerance === null) return got === expected.trim();
  return got !== "" && Math.abs(Number(got) - Number(expected)) <= tolerance; // false for NaN
}

// How many tests ran, in the words of the common test runners. npm itself has no report.
const PASSED = [/\b(\d+) (?:tests? )?pass(?:ed|ing)?\b/g, /^\s*(?:#|ℹ)\s*(?:\{.*\b)?pass:?\s+(\d+)/gm, /^\s*Passed:\s+(\d+)/gm,
  /\b(\d+) specs?, \d+ failures?\b/g, /\bExecuted (\d+) of \d+\b/g];
const FAILED = [/\b(\d+) (?:tests? )?fail(?:ed|ing|ures?)?\b/g, /^\s*(?:#|ℹ)\s*(?:\{.*\b)?fail:?\s+(\d+)/gm];

function counts(text, patterns) {
  return patterns.flatMap((p) => [...text.matchAll(p)].map((m) => Number(m[1])));
}

async function own() {
  let script;
  try {
    script = JSON.parse(readFileSync(join(path, "package.json"), "utf8")).scripts?.test;
  } catch (error) {
    finish(50, told(error));
  }
  if (!script || /no test specified/.test(script)) finish(49, "package.json has no test script");
  const child = spawn("npm", ["test"], { cwd: path, stdio: ["ignore", "pipe", "pipe"] });
  let tail = "";
  for (const stream of [child.stdout, child.stderr]) {
    stream.setEncoding("utf8").on("data", (text) => {
      process.stdout.write(text);
      tail = (tail + text).slice(-64_000);
    });
  }
  const closed = new Promise((done) => child.on("close", done));
  const status = await new Promise((done) => child.on("exit", done).on("error", () => done(127)));
  await Promise.race([closed, new Promise((done) => setTimeout(done, 2000))]); // a leftover child may hold the pipe
  if (status === 126 || status === 127) finish(50, `the test script exited ${status}`);
  const text = tail.replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, "");
  const passed = counts(text, PASSED);
  if (!passed.length && !counts(text, FAILED).length) finish(53, `the test script exited ${status} and printed no test count`);
  const most = Math.max(0, ...passed); // suites and files are counted too, and there are fewer of them
  if (status !== 0) finish(51, `the test script exited ${status}: ${most} passed`);
  finish(most ? 42 : 49, `the test script exited 0${most ? `: ${most} passed` : " but ran no tests"}`);
}

if (phase === "own") await own();
const job = JSON.parse(readFileSync(path, "utf8"));

if (phase === "load") {
  try {
    await import(job.import_name);
  } catch (error) {
    finish(surroundings(error) ?? (wrongName(error) ? 45 : 52), told(error));
  }
  finish(42, "loaded");
}

let use;
try {
  const file = new URL("./use.mjs", import.meta.url);
  writeFileSync(file, job.code);
  ({ use } = await import(file));
  if (typeof use !== "function") throw new TypeError("the test code exports no use()");
} catch (error) {
  finish(surroundings(error) ?? 45, told(error));
}
for (const [i, one] of job.cases.entries()) {
  let got;
  try {
    got = String(await use(one.input)).trim();
  } catch (error) {
    finish(surroundings(error) ?? (raisedByUs(error) ? 45 : 44), `case ${i + 1}: ${told(error)}`);
  }
  if (!matches(got, one)) finish(43, `case ${i + 1}: expected '${one.expected.slice(0, 100)}', got '${got.slice(0, 100)}'`);
}
finish(42, "both cases match");
