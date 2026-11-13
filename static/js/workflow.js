/* Shared request/polling lifecycle. Never retry a write automatically. */
(function(root) {
  "use strict";

  class RequestError extends Error {
    constructor(message, details = {}) {
      super(message);
      this.name = details.name || "RequestError";
      this.status = details.status || 0;
      this.retryable = !!details.retryable;
      this.retryAfter = details.retryAfter || 0;
    }
  }

  function csrfToken(scope) {
    const doc = root.document;
    const input = (scope && scope.querySelector("input[name='csrfmiddlewaretoken']")) ||
      (doc && doc.querySelector("input[name='csrfmiddlewaretoken']"));
    if (input && input.value) return input.value;
    const cookie = ((doc && doc.cookie) || "").split(";").find(c => c.trim().startsWith("csrftoken="));
    try { return cookie ? decodeURIComponent(cookie.trim().slice(10)) : ""; }
    catch (_) { return ""; }
  }

  function errorMessage(body, fallback) {
    if (!body || typeof body !== "object") return fallback;
    if (typeof body.error === "string") return body.error.slice(0, 500);
    if (typeof body.detail === "string") return body.detail.slice(0, 500);
    const messages = Object.entries(body).slice(0, 4).map(([key, value]) => {
      const text = Array.isArray(value) ? value.filter(v => typeof v === "string").join(" ") :
        (typeof value === "string" ? value : "");
      return text ? `${key === "non_field_errors" ? "" : key + ": "}${text}` : "";
    }).filter(Boolean);
    return messages.length ? messages.join(" · ").slice(0, 500) : fallback;
  }

  function httpMessage(status) {
    if (status === 401) return "Your session has expired. Refresh this page to sign in.";
    if (status === 403) return "Access was denied. Refresh this page and check your sign-in before trying again.";
    if (status === 404) return "This item is no longer available.";
    if (status === 429) return "Please wait a moment before trying again.";
    return status >= 500 ? "The service is unavailable. Please try again later." : `Request failed (${status}).`;
  }

  const requests = new Set();
  const polls = new Set();

  async function requestJSON(url, settings = {}) {
    const { timeoutMs = 15000, csrf = false, csrfRoot, acceptStatuses = [], signal, ...options } = settings;
    const controller = new root.AbortController();
    const headers = new root.Headers(options.headers || {});
    headers.set("Accept", "application/json");
    if (csrf) headers.set("X-CSRFToken", csrfToken(csrfRoot));
    let timedOut = false;
    const cancel = () => controller.abort();
    if (signal) {
      signal.addEventListener("abort", cancel, { once: true });
      if (signal.aborted) cancel();
    }
    const timer = root.setTimeout(() => { timedOut = true; controller.abort(); }, timeoutMs);
    requests.add(controller);
    let rejectAbort;
    const aborted = new Promise((_, reject) => { rejectAbort = reject; });
    const onAbort = () => rejectAbort(new RequestError(
      timedOut ? "The request timed out. Check your connection and try again." : "Request cancelled.",
      { name: timedOut ? "TimeoutError" : "AbortError", retryable: timedOut },
    ));
    controller.signal.addEventListener("abort", onAbort, { once: true });
    if (controller.signal.aborted) onAbort();

    try {
      // Keep the deadline through body decoding, not just receipt of headers.
      return await Promise.race([aborted, (async () => {
        if (controller.signal.aborted) return await aborted;
        const response = await root.fetch(url, {
          credentials: "same-origin", cache: "no-store", ...options, headers, signal: controller.signal,
        });
        if (response.redirected) throw new RequestError(httpMessage(401), { status: 401 });
        let body;
        try { body = await response.json(); }
        catch (_) {
          throw new RequestError(response.ok ? "The server returned an unreadable response. Refresh this page and try again." :
            httpMessage(response.status), { status: response.status, retryable: response.status >= 500 });
        }
        if (!response.ok && !acceptStatuses.includes(response.status)) {
          const retryAfter = Number(response.headers.get("Retry-After"));
          throw new RequestError(errorMessage(body, httpMessage(response.status)), {
            status: response.status, retryable: response.status === 429 || response.status >= 500,
            retryAfter: Number.isFinite(retryAfter) && retryAfter > 0 ? Math.min(600, retryAfter) : 0,
          });
        }
        return body;
      })()]);
    } catch (error) {
      if (error instanceof RequestError) throw error;
      if (controller.signal.aborted) {
        throw new RequestError(timedOut ? "The request timed out. Check your connection and try again." : "Request cancelled.",
          { name: timedOut ? "TimeoutError" : "AbortError", retryable: timedOut });
      }
      throw new RequestError("Unable to reach the server. Check your connection and try again.", { retryable: true });
    } finally {
      root.clearTimeout(timer);
      controller.signal.removeEventListener("abort", onAbort);
      if (signal) signal.removeEventListener("abort", cancel);
      requests.delete(controller);
    }
  }

  function poll(settings) {
    const { request, isTerminal, onUpdate, onComplete, onStop, onRetry,
      intervalMs = 2000, maxDurationMs = 180000, maxErrors = 4 } = settings;
    let active = true;
    let timer;
    let inFlight;
    let failures = 0;
    let lastData = null;
    let resolveDone;
    const done = new Promise(resolve => { resolveDone = resolve; });
    const handle = { stop: () => finish("cancelled"), done, get active() { return active; } };
    polls.add(handle);
    const deadline = root.setTimeout(() => finish("delayed"), maxDurationMs);

    function finish(reason, error, data) {
      if (!active) return;
      active = false;
      root.clearTimeout(timer);
      root.clearTimeout(deadline);
      if (inFlight) inFlight.abort();
      polls.delete(handle);
      const result = { reason, error, lastData, data };
      try {
        if (reason === "complete" && onComplete) onComplete(data);
        else if (reason !== "cancelled" && onStop) onStop(result);
      } finally { resolveDone(result); }
    }

    async function tick() {
      if (!active) return;
      inFlight = new root.AbortController();
      try {
        const data = await request(inFlight.signal);
        if (!active) return; // cancelled/replaced requests must not update the page
        const terminal = isTerminal(data);
        failures = 0;
        lastData = data;
        if (onUpdate) onUpdate(data);
        if (!active) return;
        if (terminal) { finish("complete", null, data); return; }
        timer = root.setTimeout(tick, intervalMs);
      } catch (error) {
        if (!active) return;
        failures++;
        if (!error.retryable || failures >= maxErrors) { finish("error", error); return; }
        if (onRetry) onRetry(error, failures);
        timer = root.setTimeout(tick, Math.max(intervalMs * Math.min(3, failures), (error.retryAfter || 0) * 1000));
      }
    }
    // Defer the first tick so callers can hold/cancel the returned handle.
    timer = root.setTimeout(tick, 0);
    return handle;
  }

  const SUBMISSION_LABELS = {
    pending: "Pending", running: "Running", accepted: "Accepted", wrong_answer: "Wrong Answer",
    tle: "Time Limit Exceeded", compile_error: "Compilation Error", runtime_error: "Runtime Error",
    internal_error: "Evaluation Unavailable",
  };

  function submissionTerminal(data, id) {
    if (!data || data.id !== Number(id) || !Object.prototype.hasOwnProperty.call(SUBMISSION_LABELS, data.status)) {
      throw new RequestError("The server returned an unexpected submission. Resume checking the saved submission.");
    }
    return data.status !== "pending" && data.status !== "running";
  }

  function jobTerminal(data, id) {
    if (!data || data.job_id !== Number(id) || !["queued", "running", "done", "failed"].includes(data.status)) {
      throw new RequestError("The server returned an unexpected job status. Resume checking the existing job.");
    }
    return data.status === "done" || data.status === "failed";
  }

  function solutionPayload(question, subquestion, code, languageId, customInput) {
    const payload = { question, code, language_id: languageId };
    if (subquestion != null) payload.subquestion = subquestion;
    if (customInput !== undefined) payload.custom_input = customInput;
    return payload;
  }

  function readId(key) {
    try {
      const id = Number(root.sessionStorage.getItem(key));
      return Number.isSafeInteger(id) && id > 0 ? id : null;
    } catch (_) { return null; }
  }

  function saveId(key, id) {
    try {
      if (Number.isSafeInteger(Number(id)) && Number(id) > 0) root.sessionStorage.setItem(key, String(id));
    } catch (_) { /* Storage may be disabled; the visible result link still works. */ }
  }

  function forgetId(key) {
    try { root.sessionStorage.removeItem(key); } catch (_) {}
  }

  if (root.addEventListener) root.addEventListener("pagehide", () => {
    for (const handle of polls) handle.stop();
    for (const controller of requests) controller.abort();
  });

  const api = { requestJSON, poll, csrfToken, errorMessage, RequestError, submissionTerminal, jobTerminal,
    submissionLabel: data => SUBMISSION_LABELS[data.status] || "Unknown status", solutionPayload, readId, saveId, forgetId };
  root.ELabWorkflow = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
