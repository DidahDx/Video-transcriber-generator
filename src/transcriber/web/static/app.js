import {configure, selectedFormats, settingsFor, songSettings, syncSource} from "./settings.js";
import {showResult} from "./result.js";
import {displayMedia} from "./player.js";
import {jobPath, loadConfig, request, upload} from "./transport.js";
import {setupLinkCleanup} from "./link_cleanup.js";
import {setupProviderStatus} from "./provider_status.js";
import {setupModelManager} from "./model_manager.js";
import {size} from "./sizes.js";
import {setupSavedFiles} from "./saved_files.js";
import {describeEvent} from "./event_details.js";
import {clearTranscript} from "./transcript_preview.js";
import {currentTranscript, rememberTranscript, forgetTranscript} from "./current_transcript.js";

const el = id => document.getElementById(id);
const SCREEN_PATHS = {start: "/", saved: "/saved", guide: "/guide"};
const POLL_MILLISECONDS = 750;
const STOPPED = ["completed", "failed", "cancelled"];
const MODEL_JOB = "download-model";
const inlineJob = operation => operation === "transcribe" || operation === MODEL_JOB;
const state = {
  config: null, id: null, uploading: null, poll: null, form: null,
  mode: "auto", player: null, stopRequested: false,
};

function show(screen) {
  for (const name of ["start", "saved", "guide", "job"]) el(name).hidden = name !== screen;
  for (const link of document.querySelectorAll("[data-nav]")) {
    if (link.getAttribute("href") === SCREEN_PATHS[screen]) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
}

function jobView(title, operation, source = "", media = null) {
  const inline = inlineJob(operation);
  const job = el("job");
  (inline ? el("inline-job") : el("main")).append(job);
  job.classList.toggle("embedded", inline);
  el("preview-panel").classList.toggle("active-preview", inline);
  el("example-preview").hidden = inline;
  el("example-badge").hidden = inline;
  el("transcribe-inputs").disabled = inline;
  show(inline ? "start" : "job");
  job.hidden = false;
  el("job-title").textContent = title;
  el("job-title").setAttribute("aria-level", inline ? "3" : "1");
  clearTranscript();
  state.player = displayMedia(media);
  state.stopRequested = false;
  for (const id of ["another", "retry-new"]) {
    el(id).textContent = inline ? "Start a new transcription" : "Start another job";
  }
  el("job-running").hidden = false;
  el("job-error").hidden = true;
  el("job-result").hidden = true;
  el("cancel").disabled = false;
  el("cancel").hidden = false;
  el("job-source").textContent = source;
  el("elapsed").textContent = "";
  el("event-log").textContent = "";
  el("review-upload").hidden = true;
  el("model-download-summary").textContent = "";
  el("diagnostics").hidden = true;
  updateProgress(title);
  el("job-title").focus();
  if (inline) el("preview-panel").scrollIntoView({block: "start"});
}

function updateProgress(message, completed, total, detail = "") {
  if (message !== el("stage").textContent) el("stage").textContent = message;
  const bar = el("progress");
  bar.hidden = completed === undefined;
  if (total > 0) {
    bar.max = total;
    bar.value = Math.min(total, completed);
  } else bar.removeAttribute("value");
  el("metrics").textContent = detail;
}

function renderProgress(job) {
  el("job-source").textContent = job.source;
  el("elapsed").textContent = Math.floor(job.elapsed_seconds) + " s elapsed";
  el("cancel").disabled = job.state === "cancelling" || state.stopRequested;
  const review = el("review-upload");
  review.hidden = true;
  if (job.approval_url && !el("cancel").disabled &&
      /^http:\/\/127\.0\.0\.1:\d+\/review\/[a-f0-9]{48}$/.test(job.approval_url)) {
    review.href = job.approval_url;
    review.hidden = false;
    el("job-title").textContent = "Review upload";
    updateProgress("Check the cost and permissions before sending audio to Google.");
    return;
  }
  if (el("cancel").disabled) {
    updateProgress("Stopping the local worker…");
    return;
  }
  if (job.state === "running" && job.operation === "transcribe") {
    el("job-title").textContent = "Transcribing";
  }
  const last = job.events.at(-1);
  if (state.mode === "none" || !last) {
    updateProgress("Processing your request…");
    return;
  }
  updateProgress(last.message, last.completed, last.total, describeEvent(last));
  const download = job.events.findLast(event =>
    ["model_download_size", "model_downloaded"].includes(event.stage));
  if (download && download !== last) {
    el("model-download-summary").textContent = download.message + " " + describeEvent(download);
  }
  el("diagnostics").hidden = !["plain", "json"].includes(state.mode);
  if (!el("diagnostics").hidden) el("event-log").textContent = job.events.map(event =>
    state.mode === "json" ? JSON.stringify(event) : event.message + " " + describeEvent(event),
  ).join("\n");
}

function failure(error, stopped = false) {
  if (stopped && state.form?.id === "transcribe") el("transcribe-inputs").disabled = false;
  el("job-running").hidden = true;
  el("job-result").hidden = true;
  el("job-error").hidden = false;
  el("job-title").textContent = error.cancelled ? "Job cancelled" : "Job needs attention";
  el("failure-message").textContent = error.message || "The local job did not complete.";
  el("failure-action").textContent = error.action || "Review the source and settings, then try again.";
  el("vocal-setup-link").hidden = !["VOCAL_MODEL_MISSING", "VOCAL_MODEL_INVALID"].includes(error.code);
  const data = el("error-data");
  data.hidden = !error.code;
  data.textContent = state.form?.elements.error_format?.value === "json"
    ? JSON.stringify(error, null, 2) : error.code || "";
  el("job-title").focus();
}

function setJobAddress(id, operation) {
  const route = inlineJob(operation) ? SCREEN_PATHS.start : SCREEN_PATHS.saved;
  history.replaceState(null, "", route + "?job=" + encodeURIComponent(id));
}

async function follow(id, snapshot) {
  try {
    const job = snapshot || await request(jobPath(id));
    if (state.id !== id) return;
    clearTimeout(state.poll);
    el("job-source").textContent = job.source;
    if (job.state === "ready") {
      failure({message: "The job stopped before processing began.", action: "Submit the source again to start a new job."}, true);
    } else if (!STOPPED.includes(job.state)) {
      renderProgress(job);
      state.poll = setTimeout(() => follow(id), POLL_MILLISECONDS);
    } else if (job.state === "completed") {
      if (inlineJob(job.operation)) el("transcribe-inputs").disabled = false;
      if (job.operation === MODEL_JOB) finishModel(job);
      else await finishResult(id, job);
    } else {
      if (currentTranscript()?.id === id) forgetTranscript();
      failure(job.error || {cancelled: true, message: "The local job was stopped."}, true);
    }
  } catch (error) {
    if (state.id !== id) return;
    if (error.status === 404) {
      if (currentTranscript()?.id === id) forgetTranscript();
      failure(error, true);
    } else {
      updateProgress("Reconnecting to the local job…");
      state.poll = setTimeout(() => follow(id), POLL_MILLISECONDS);
    }
  }
}

async function finishResult(id, job) {
  el("job-running").hidden = true;
  el("job-result").hidden = false;
  el("job-title").textContent = job.operation === "verify" ? "Bundle verified" : "Transcript ready";
  if (job.operation === "transcribe") el("another").textContent = "Clear current transcript";
  el("job-title").focus();
  const previous = currentTranscript();
  const position = previous?.id === id ? previous.position : 0;
  if (job.operation === "transcribe" && job.has_transcript) rememberTranscript(id, position);
  try {
    const player = await showResult(job, state.player, () => state.id === id);
    if (state.id === id && job.operation === "transcribe" && job.has_transcript) {
      state.player = player;
      if (player && position > 0) {
        const seek = () => {
          if (player.isConnected && Number.isFinite(player.duration)) {
            player.currentTime = Math.min(position, player.duration);
          }
        };
        if (Number.isFinite(player.duration)) seek();
        else player.addEventListener("loadedmetadata", seek, {once: true});
      }
    }
  } catch (error) {
    if (state.id === id) failure(error, true);
  }
}

function finishModel(job) {
  el("job-title").textContent = "Model ready";
  el("job-title").focus();
  el("cancel").hidden = true;
  el("elapsed").textContent = "";
  el("model-download-summary").textContent = "";
  const download = job.events.findLast(event => event.stage === "model_downloaded");
  updateProgress(download?.message || "The selected model is available locally.",
    download?.completed, download?.total, download ? describeEvent(download) : "");
  el("transcribe").dispatchEvent(new Event("models-changed"));
}

function collect(form) {
  const operation = form.id;
  const options = settingsFor(form);
  const inputs = [];
  const payload = {operation, options};
  if (operation !== "verify" && !options.formats) throw {message: "Choose at least one export format."};
  if (operation === "verify") {
    for (const file of el("bundle").files) inputs.push(["bundle", file]);
    if (inputs.filter(([, file]) => file.name.endsWith(".manifest")).length !== 1) {
      throw {message: "Choose exactly one .manifest file and its matching exports."};
    }
    return {payload, inputs};
  }
  if (operation === "reexport") {
    inputs.push(["transcript", el("saved-json").files[0]]);
    return {payload, inputs};
  }

  payload.mode = form.elements.mode.value;
  if (payload.mode === "file") {
    const file = el("media").files[0];
    if (!file) throw {field: el("media"), message: "Choose an audio or video file."};
    inputs.push(["media", file]);
  } else if (payload.mode === "link") {
    payload.source = el("url").value.trim();
    if (!el("url").checkValidity() || !/^https?:\/\//i.test(payload.source)) {
      throw {field: el("url"), message: "Enter a full link starting with https:// or http://."};
    }
    if (!el("youtube-method").hidden && form.elements.youtube_method.value === "captions") {
      options.youtube_captions = true;
    } else {
      options.audio_only = true;
      if (form.elements.direct_url.checked) options.direct_url = true;
    }
  } else {
    payload.source = el("local-path").value.trim();
    if (!payload.source) throw {field: el("local-path"), message: "Enter a path within the approved local media folder."};
  }
  if (!options.youtube_captions && el("provider").value === "gemini") {
    options.provider = "gemini";
    options.profile = el("gemini-profile").value.trim();
    if (!new RegExp("^(?:" + state.config.profile_pattern + ")$").test(options.profile)) {
      throw {field: el("gemini-profile"), message: "Enter a valid Gemini profile name."};
    }
  }
  if (!options.youtube_captions && !options.provider && form.elements.audio_kind.value === "song") {
    Object.assign(options, songSettings(state.config));
  }
  for (const name of ["reference", "anchors"]) {
    const field = form.elements[name];
    if (!options.provider && !field.disabled && field.files[0]) inputs.push([name, field.files[0]]);
  }
  if (inputs.some(([role]) => role === "anchors") && !inputs.some(([role]) => role === "reference")) {
    throw {field: form.elements.reference, message: "Choose a lyric or transcript file before adding alignment anchors."};
  }
  if (options.start_seconds && options.end_seconds && Number(options.end_seconds) <= Number(options.start_seconds)) {
    throw {field: form.elements.end_seconds, message: "End time must be later than start time."};
  }
  return {payload, inputs};
}

function clearValidation(form) {
  const field = form.querySelector('[aria-invalid="true"]');
  if (!field) return;
  field.removeAttribute("aria-invalid");
  const ids = field.getAttribute("aria-describedby").split(" ").filter(id => id !== "form-error");
  if (ids.length) field.setAttribute("aria-describedby", ids.join(" "));
  else field.removeAttribute("aria-describedby");
  const error = el("form-error");
  error.hidden = true;
  form.querySelector(".action-row").before(error);
}

async function start(form) {
  clearValidation(form);
  const errorNode = form.querySelector(".error");
  errorNode.hidden = true;
  if (!form.reportValidity()) return;
  let input;
  try { input = collect(form); }
  catch (error) {
    errorNode.textContent = error.message;
    errorNode.hidden = false;
    if (error.field) {
      const field = error.field;
      const description = field.getAttribute("aria-describedby");
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", [description, errorNode.id].filter(Boolean).join(" "));
      field.closest("details")?.setAttribute("open", "");
      field.closest("#settings")?.setAttribute("open", "");
      field.after(errorNode);
      field.focus();
    }
    return;
  }
  if (form.id === "transcribe" && currentTranscript()) {
    if (!window.confirm("Replace the current transcript? Any exported files will still be available.")) return;
  }
  await submitJob(form, input);
}

async function submitJob(form, input) {
  if (form.id === "transcribe" && el("transcribe-inputs").disabled) return;
  state.form = form;
  state.mode = input.payload.options.quiet ? "none" : input.payload.options.progress || "auto";
  state.id = null;
  const media = input.inputs.find(([role]) => role === "media")?.[1];
  const {operation, source, mode} = input.payload;
  const label = media?.name || (mode === "link" ? new URL(source).hostname : source);
  jobView(operation === MODEL_JOB ? "Preparing model download" : "Preparing your job", operation, label, media);
  el("cancel").disabled = true;
  try {
    const {id} = await request("/jobs", "POST", input.payload);
    state.id = id;
    if (operation !== "transcribe") setJobAddress(id, operation);
    el("cancel").disabled = false;
    for (const [role, file] of input.inputs) {
      state.uploading = upload(id, role, file, (sent, total) =>
        updateProgress("Reading selected file…", sent, total, size(sent)));
      await state.uploading.done;
      state.uploading = null;
    }
    await request(jobPath(id) + "/start", "POST");
    if (operation === "transcribe") {
      rememberTranscript(id, 0);
      setJobAddress(id, operation);
    }
    await follow(id);
  } catch (error) {
    state.uploading = null;
    if (state.stopRequested) return;
    if (!state.id) failure(error, true);
    else {
      const id = state.id;
      const job = await request(jobPath(id) + "/cancel", "POST").catch(() => null);
      const active = operation === "transcribe" && error.code === "JOB_BUSY" && error.active_job;
      if (active?.operation === MODEL_JOB) {
        failure(error, true);
        state.reconnectDownload(active.id);
        const previous = currentTranscript();
        if (previous) await restoreJob(previous.id);
        el("model-manager").scrollIntoView({block: "nearest"});
      } else if (active?.operation === "transcribe" && !currentTranscript()) {
        await restoreJob(error.active_job.id, error.active_job);
      } else if (STOPPED.includes(job?.state)) failure(error, true);
      else await follow(id, job);
    }
  }
}

function returnToForm(reset = false) {
  clearTimeout(state.poll);
  if (state.id && currentTranscript()?.id === state.id) forgetTranscript();
  state.id = null;
  clearTranscript();
  state.player = displayMedia(null);
  el("transcribe-inputs").disabled = false;
  el("preview-panel").classList.remove("active-preview");
  el("example-preview").hidden = false;
  el("example-badge").hidden = false;
  const form = state.form || el("transcribe");
  if (reset) form.reset();
  const screen = form.id === "transcribe" ? "start" : "saved";
  history.replaceState(null, "", SCREEN_PATHS[screen]);
  show(screen);
  const source = (form.id === "transcribe" ? form.elements.mode : null);
  if (source) [...source].find(choice => choice.checked)?.focus();
  else form.querySelector('input[type="file"]').focus();
}

async function stop() {
  const id = state.id;
  if (!id) return;
  state.stopRequested = true;
  clearTimeout(state.poll);
  el("cancel").disabled = true;
  updateProgress("Stopping the local job…");
  state.uploading?.abort();
  try {
    const job = await request(jobPath(id) + "/cancel", "POST");
    await follow(id, job);
  } catch {
    state.stopRequested = false;
    await follow(id);
  }
}

function setupForm(config) {
  configure(config);
  setupSavedFiles();
  setupProviderStatus(config);
  const transcribe = el("transcribe");
  setupLinkCleanup(transcribe, config);
  state.reconnectDownload = setupModelManager(transcribe, config);
  const update = () => {
    clearValidation(transcribe);
    syncSource(transcribe, config);
  };
  transcribe.addEventListener("input", update);
  el("known-lyrics").addEventListener("click", () => {
    const field = transcribe.elements.reference;
    el("settings").open = true;
    field.closest("details").open = true;
    field.focus();
  });
  transcribe.addEventListener("reset", () => queueMicrotask(update));
  update();
  el("media").addEventListener("change", () => {
    const file = el("media").files[0];
    if (file) el("file-hint").textContent = file.name + " · " + size(file.size);
  });
  transcribe.addEventListener("reset", () => {
    el("file-hint").textContent = "Choose a file or drop it here.";
    transcribe.querySelector(".error").hidden = true;
  });
  const drop = el("file-source");
  drop.addEventListener("dragover", event => {
    event.preventDefault();
    if (!el("transcribe-inputs").disabled) drop.classList.add("over");
  });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", event => {
    event.preventDefault();
    drop.classList.remove("over");
    const file = event.dataTransfer.files[0];
    if (!file || el("transcribe-inputs").disabled) return;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    el("media").files = transfer.files;
    el("media").dispatchEvent(new Event("change"));
  });
  for (const id of ["transcribe", "reexport", "verify"]) {
    el(id).addEventListener("submit", event => { event.preventDefault(); start(el(id)); });
  }
  el("cancel").addEventListener("click", stop);
  el("edit").onclick = () => returnToForm();
  el("retry-new").onclick = () => returnToForm(true);
  el("another").onclick = () => {
    if (state.form?.id === "transcribe" && currentTranscript()) {
      if (!window.confirm("Clear the current transcript from this tab? Any exported files will still be available.")) return;
    }
    returnToForm(true);
  };
}

function drawWaveform(id, bars) {
  const waveform = el(id);
  for (let index = 0; index < bars; index++) {
    const bar = document.createElement("i");
    bar.style.setProperty("--peak", Math.round(10 + 82 * Math.abs(Math.sin(index * .47) * Math.cos(index * .13))) + "%");
    waveform.append(bar);
  }
}

function pageStatus(message = "", canRetry = false) {
  el("page-status").textContent = message;
  el("page-status").hidden = !message;
  el("retry-page").hidden = !canRetry;
}

function enableForms() {
  el("transcribe-inputs").disabled = false;
  for (const button of el("saved").querySelectorAll('button[type="submit"]')) button.disabled = false;
}

async function restoreJob(id, snapshot) {
  let job;
  try {
    job = snapshot || await request(jobPath(id));
  } catch (error) {
    if (error.status === 404) {
      if (currentTranscript()?.id === id) forgetTranscript();
      const address = new URL(location.href);
      address.searchParams.delete("job");
      history.replaceState(null, "", address);
      pageStatus("This job is no longer available. You can start a new transcription.");
    } else {
      pageStatus("Could not reconnect to the previous job.", true);
    }
    enableForms();
    return;
  }
  pageStatus();
  enableForms();
  state.id = id;
  state.form = el(inlineJob(job.operation) ? "transcribe" : job.operation);
  state.mode = job.progress_mode || "auto";
  if (job.operation === "transcribe" && (job.state === "running" || job.state === "cancelling")) {
    if (currentTranscript()?.id !== id) rememberTranscript(id, 0);
  }
  setJobAddress(id, job.operation);
  jobView("Reconnecting to your job", job.operation, job.source);
  await follow(id, job);
}

export async function openPage() {
  const page = Object.keys(SCREEN_PATHS).find(key => SCREEN_PATHS[key] === location.pathname) || "start";
  show(page);
  try {
    state.config = await loadConfig();
    setupForm(state.config);
    drawWaveform("waveform", 40);
    drawWaveform("ribbon", 64);
  } catch {
    pageStatus("Could not connect to the local service. Check that the launcher is running.", true);
    return;
  }
  const id = new URLSearchParams(location.search).get("job") || (page === "start"
    ? currentTranscript()?.id || state.config.active_transcription : null);
  if (id) await restoreJob(id);
  else {
    pageStatus();
    enableForms();
  }
}

window.addEventListener("pagehide", () => {
  const current = currentTranscript();
  if (state.id === current?.id && state.player) {
    rememberTranscript(state.id, state.player.currentTime);
    state.player.pause();
  }
});
