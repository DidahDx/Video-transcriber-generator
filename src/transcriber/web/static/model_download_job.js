import {describeEvent} from "./event_details.js";
import {jobPath, request} from "./transport.js";

const POLL_INTERVAL = 750;
const STOPPED = ["completed", "failed", "cancelled"];

export function setupModelDownload(manager, onComplete) {
  const status = manager.querySelector("#model-manager-status");
  const progress = manager.querySelector("#model-download-progress");
  const start = manager.querySelector("#download-model");
  const check = manager.querySelector("#check-model");
  const stop = manager.querySelector("#stop-model-download");
  let id;
  let busy = false;
  let timer;

  function finish(message, complete = false) {
    clearTimeout(timer);
    id = null;
    busy = false;
    start.disabled = check.disabled = false;
    stop.hidden = true;
    stop.disabled = false;
    progress.hidden = true;
    status.textContent = message;
    if (complete) onComplete();
  }

  async function poll() {
    const active = id;
    try {
      const job = await request(jobPath(active));
      if (id !== active) return;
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
      timer = setTimeout(poll, POLL_INTERVAL);
    } catch (error) {
      if (id === active) finish(error.message || "Could not check the model download.");
    }
  }

  stop.onclick = async () => {
    if (!id) return;
    stop.disabled = true;
    try { await request(jobPath(id) + "/cancel", "POST"); }
    catch (error) { status.textContent = error.message; stop.disabled = false; }
  };
  window.addEventListener("pagehide", () => clearTimeout(timer));
  window.addEventListener("pageshow", event => { if (event.persisted && id) poll(); });

  return async options => {
    if (busy) return;
    busy = start.disabled = check.disabled = true;
    status.textContent = "Preparing model download…";
    progress.hidden = false;
    progress.removeAttribute("value");
    try {
      const job = await request("/jobs", "POST", {
        operation: "download-model", options, source: options.model,
      });
      id = job.id;
      await request(jobPath(id) + "/start", "POST");
      stop.hidden = false;
      await poll();
    } catch (error) {
      if (id) await request(jobPath(id) + "/cancel", "POST").catch(() => {});
      finish(error.message || "Could not start the model download.");
    }
  };
}
