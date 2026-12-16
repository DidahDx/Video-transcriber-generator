import {describeEvent} from "./event_details.js";
import {jobPath, request} from "./transport.js";

const POLL_INTERVAL = 750;
const MAX_RETRIES = 3;
const REQUEST_TIMEOUT_MS = 15000;
const STORAGE_KEY = "transcriber.modelDownload";

function downloadRequest(id, action) {
  const path = jobPath(id) + (action ? "/" + action : "");
  return request(path, action ? "POST" : "GET", undefined, AbortSignal.timeout(REQUEST_TIMEOUT_MS));
}

function savedDownload() {
  try { return sessionStorage.getItem(STORAGE_KEY); }
  catch { return null; }
}

function saveDownload(id) {
  try {
    if (id) sessionStorage.setItem(STORAGE_KEY, id);
    else sessionStorage.removeItem(STORAGE_KEY);
  } catch { /* The open page can still monitor the job. */ }
}
const STOPPED = ["completed", "failed", "cancelled"];

export function setupModelDownload(manager, onComplete) {
  const status = manager.querySelector("#model-manager-status");
  const progress = manager.querySelector("#model-download-progress");
  const start = manager.querySelector("#download-model");
  const check = manager.querySelector("#check-model");
  const stop = manager.querySelector("#stop-model-download");
  const retry = manager.querySelector("#retry-model-download");
  let failures = 0;
  let id = savedDownload();
  let busy = false;
  let timer;
  let paused = false;
  let polling = false;

  function showProgress(message) {
    busy = start.disabled = check.disabled = true;
    status.textContent = message;
    progress.hidden = false;
    progress.removeAttribute("value");
  }

  function finish(message, complete = false) {
    clearTimeout(timer);
    if (savedDownload() === id) saveDownload(null);
    id = null;
    busy = false;
    start.disabled = check.disabled = false;
    retry.hidden = stop.hidden = true;
    stop.disabled = false;
    progress.hidden = true;
    status.textContent = message;
    if (complete) onComplete();
  }

  async function poll() {
    if (!id || paused || polling || !retry.hidden) return;
    polling = true;
    const active = id;
    try {
      const job = await downloadRequest(active);
      if (id !== active) return;
      if (job.state === "ready") {
        const cancelled = await downloadRequest(active, "cancel");
        if (id === active && cancelled.state === "cancelled") finish("Model download did not start. Try again.");
        return;
      }
      failures = 0;
      if (STOPPED.includes(job.state)) {
        const last = job.events.findLast(event => event.stage === "model_downloaded");
        const complete = job.state === "completed";
        finish(complete ? [last?.message || "Model ready.", last && describeEvent(last)].filter(Boolean).join(" ")
          : job.error?.message || "Model download stopped.", complete);
        return;
      }
      const event = job.events.at(-1);
      status.textContent = job.state === "cancelling" ? "Stopping model download…"
        : [event?.message || "Downloading model…", event && describeEvent(event)].filter(Boolean).join(" ");
      if (event?.total > 0 && event.completed != null) {
        progress.max = event.total;
        progress.value = Math.min(event.completed, event.total);
      } else progress.removeAttribute("value");
    } catch (error) {
      if (id !== active) return;
      failures += 1;
      if (error.status === 404) finish("The model download is no longer available.");
      else if (error.status === 401 || error.status === 403 || failures > MAX_RETRIES) {
        retry.hidden = false;
        progress.hidden = true;
        status.textContent = "Download status unavailable. Reconnect to check whether it is still running.";
      } else status.textContent = "Reconnecting to the model download…";
    } finally {
      polling = false;
      if (id && !paused && retry.hidden) {
        const delay = failures ? POLL_INTERVAL * 2 ** (failures - 1) : POLL_INTERVAL;
        timer = setTimeout(poll, delay);
      }
    }
  }

  retry.onclick = () => reconnect(id);
  stop.onclick = async () => {
    if (!id) return;
    stop.disabled = true;
    const active = id;
    try {
      await downloadRequest(active, "cancel");
      if (active === id && !retry.hidden) reconnect(id);
    }
    catch (error) { status.textContent = error.message; stop.disabled = false; }
  };
  window.addEventListener("pagehide", () => {
    paused = true;
    clearTimeout(timer);
  });
  window.addEventListener("pageshow", event => {
    paused = false;
    if (event.persisted) poll();
  });
  function reconnect(downloadId) {
    clearTimeout(timer);
    id = downloadId;
    failures = 0;
    retry.hidden = true;
    saveDownload(id);
    manager.open = true;
    stop.hidden = false;
    showProgress("Reconnecting to the model download…");
    poll();
  }

  if (id) reconnect(id);

  async function startDownload(options) {
    if (busy) return;
    showProgress("Preparing model download…");
    try {
      const job = await request("/jobs", "POST", {
        operation: "download-model", options, source: options.model,
      }, AbortSignal.timeout(REQUEST_TIMEOUT_MS));
      id = job.id;
      saveDownload(id);
      stop.hidden = false;
      await downloadRequest(id, "start");
      await poll();
    } catch (error) {
      if (id && (!error.status || error.status >= 500)) {
        await poll();
        return;
      }
      if (id) await downloadRequest(id, "cancel").catch(() => {});
      finish(error.message || "Could not start the model download.");
      if (error.code === "JOB_BUSY" && error.active_job?.operation === "download-model") {
        reconnect(error.active_job.id);
      }
    }
  }
  return {startDownload, reconnect};
}
