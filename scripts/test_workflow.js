#!/usr/bin/env node
/* Dependency-free checks for the shared request/polling lifecycle. */
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const scriptPath = path.join(__dirname, "..", "static", "js", "workflow.js");

/**
 * Load workflow.js in a VM with a deterministic timer queue. Timers run in
 * delay order, so a short poll interval always wins over the long deadline.
 */
function loadWorkflow(overrides = {}) {
  const source = fs.readFileSync(scriptPath, "utf8");
  const timers = [];
  let nextId = 1;
  const context = {
    console,
    module: { exports: {} },
    setTimeout: (callback, delay = 0) => {
      const id = nextId++;
      timers.push({ id, callback, delay });
      return id;
    },
    clearTimeout: id => {
      const index = timers.findIndex(timer => timer.id === id);
      if (index >= 0) timers.splice(index, 1);
    },
    AbortController,
    Headers,
    URLSearchParams,
    Number,
    Object,
    Promise,
    Set,
    JSON,
    ...overrides,
  };
  context.globalThis = context;
  context.runNextTimer = () => {
    if (!timers.length) return false;
    let best = 0;
    for (let index = 1; index < timers.length; index++) {
      if (timers[index].delay < timers[best].delay) best = index;
    }
    const [timer] = timers.splice(best, 1);
    timer.callback();
    return true;
  };
  vm.createContext(context);
  vm.runInContext(source, context, { filename: scriptPath });
  return context;
}

function response(body, status = 200, headers = {}) {
  return new Response(JSON.stringify(body), {
    status, headers: { "Content-Type": "application/json", ...headers },
  });
}

/* Let every already-resolved promise chain settle. */
const settle = () => new Promise(resolve => setImmediate(resolve));

test("requestJSON keeps the deadline through JSON body decoding", async () => {
  const context = loadWorkflow({ fetch: () => new Promise(() => {}) });
  const request = context.ELabWorkflow.requestJSON("/slow", { timeoutMs: 10 });
  context.runNextTimer();
  await assert.rejects(request, error => error.name === "TimeoutError" && error.retryable === true);
});

test("requestJSON reports malformed JSON instead of treating it as success", async () => {
  const context = loadWorkflow({
    fetch: async () => new Response("{not-json", { status: 200, headers: { "Content-Type": "application/json" } }),
  });
  await assert.rejects(context.ELabWorkflow.requestJSON("/bad"), error => error.message.includes("unreadable"));
});

test("poll does not overlap requests, ignores a late response, and can resume", async () => {
  let calls = 0;
  const responses = [response({ status: "running" }), response({ status: "done" })];
  const context = loadWorkflow({
    fetch: async () => { calls++; return responses.shift(); },
  });
  const updates = [];
  let completion;
  const done = new Promise(resolve => { completion = resolve; });
  const handle = context.ELabWorkflow.poll({
    request: signal => context.ELabWorkflow.requestJSON(`/status/${calls}`, { signal }),
    isTerminal: data => data.status === "done",
    intervalMs: 5,
    maxDurationMs: 100,
    onUpdate: data => updates.push(data.status),
    onComplete: data => completion(data),
  });
  context.runNextTimer();
  await settle();
  assert.equal(calls, 1);
  assert.deepEqual(updates, ["running"]);
  context.runNextTimer();
  await settle();
  const result = await done;
  assert.deepEqual(result, { status: "done" });
  assert.equal(calls, 2);
  handle.stop();
});

test("poll stops after bounded retryable failures", async () => {
  let calls = 0;
  const context = loadWorkflow({
    fetch: async () => { calls++; throw new TypeError("offline"); },
  });
  let stopped;
  const done = new Promise(resolve => { stopped = resolve; });
  const handle = context.ELabWorkflow.poll({
    request: signal => context.ELabWorkflow.requestJSON("/status", { signal }),
    isTerminal: () => false,
    intervalMs: 0,
    maxDurationMs: 1000,
    onRetry: () => {},
    onStop: state => stopped(state),
  });
  for (let index = 0; index < 4; index++) {
    context.runNextTimer();
    await settle();
  }
  const result = await done;
  handle.stop();
  assert.equal(result.reason, "error");
  assert.equal(result.error.retryable, true);
  assert.equal(calls, 4);
});

test("poll honors the deadline and Retry-After before retrying", async () => {
  const context = loadWorkflow({
    fetch: async () => response({}, 429, { "Retry-After": "2" }),
  });
  let stopped;
  const done = new Promise(resolve => { stopped = resolve; });
  const handle = context.ELabWorkflow.poll({
    request: signal => context.ELabWorkflow.requestJSON("/status", { signal }),
    isTerminal: () => false,
    intervalMs: 0,
    maxDurationMs: 1,
    onStop: state => stopped(state),
  });
  context.runNextTimer();
  await settle();
  context.runNextTimer();
  await settle();
  const result = await done;
  handle.stop();
  assert.equal(result.reason, "delayed");
  assert.equal(result.lastData, null);

  assert.throws(() => context.ELabWorkflow.jobTerminal({ job_id: 2, status: "done" }, 1), /unexpected job/i);
  assert.throws(() => context.ELabWorkflow.submissionTerminal({ id: 2, status: "accepted" }, 1), /unexpected submission/i);
});

test("faculty job statuses and rendered-token CSRF are explicit", () => {
  const context = loadWorkflow();
  assert.equal(context.ELabWorkflow.jobTerminal({ job_id: 1, status: "done" }, 1), true);
  assert.equal(context.ELabWorkflow.jobTerminal({ job_id: 1, status: "failed" }, 1), true);
  assert.equal(context.ELabWorkflow.jobTerminal({ job_id: 1, status: "running" }, 1), false);
  assert.equal(context.ELabWorkflow.jobTerminal({ job_id: 1, status: "queued" }, 1), false);
  assert.throws(() => context.ELabWorkflow.jobTerminal({ job_id: 1, status: "complete" }, 1), /unexpected job/i);
  assert.equal(context.ELabWorkflow.csrfToken({ querySelector: () => ({ value: "rendered-token" }) }), "rendered-token");
});
