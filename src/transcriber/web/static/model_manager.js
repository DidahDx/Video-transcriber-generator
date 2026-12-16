import {request} from "./transport.js";
import {size} from "./sizes.js";
import {setupModelDownload} from "./model_download_job.js";

export function setupModelManager(form, config) {
  const manager = form.querySelector("#model-manager");
  if (!manager) return;
  const list = manager.querySelector("#cached-models");
  const status = manager.querySelector("#model-manager-status");
  const {startDownload, reconnect} = setupModelDownload(manager, () => form.dispatchEvent(new Event("models-changed")));
  const picker = manager.querySelector("#model-to-download");
  const selectedSize = manager.querySelector("#model-selected-size");
  let checking = false;
  let inventory = [];
  const active = manager.querySelector("#active-model");
  form.querySelector("#change-model").onclick = () => {
    const input = form.elements.model;
    for (const section of form.querySelectorAll("details")) {
      if (section.contains(input)) section.open = true;
    }
    input.focus();
  };
  function showActive() {
    const name = form.elements.model.value.trim() || config.options.model;
    const revision = form.elements.model_revision.value.trim();
    const cached = inventory.some(entry => [entry.name, entry.repository].includes(name)
      && (!revision || entry.revisions?.includes(revision)));
    const availability = cached ? "Downloaded" : config.model_names.includes(name) ? "Download required" : "Custom model";
    active.textContent = "Active model · " + name + " · " + availability;
  }
  if (picker) {
    for (const name of config.model_names || []) {
      const estimate = config.model_sizes?.[name];
      picker.add(new Option(estimate ? name + " · ~" + size(estimate) : name, name));
    }
  }
  const cache = () => form.elements.model_dir.value.trim();
  const model = () => picker?.value || form.elements.model.value.trim() || config.options.model;
  const revision = () => picker?.value ? "" : form.elements.model_revision.value.trim();
  const route = (action, values) => "/models" + action + "?" + new URLSearchParams(values);

  function showEstimate() {
    if (!selectedSize) return;
    const estimate = config.model_sizes?.[model()];
    selectedSize.textContent = estimate
      ? "Approximate model size " + size(estimate) + "."
      : "Model file sizes will be checked before download.";
  }

  async function refresh() {
    const selectedCache = cache();
    list.replaceChildren();
    active.textContent = "Checking downloaded models…";
    try {
      const {models} = await request(route("", {cache: selectedCache}));
      if (selectedCache !== cache()) return;
      inventory = models;
      showActive();
      if (!models.length) {
        const empty = document.createElement("li");
        empty.textContent = "No models downloaded in this cache.";
        list.append(empty);
      }
      for (const entry of models) list.append(modelRow(entry, selectedCache));
    } catch (error) {
      active.textContent = "Model cache unavailable.";
      status.textContent = error.message;
    }
  }

  function modelRow(entry, selectedCache) {
    const row = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = entry.name + " · " + size(entry.size);
    const revisions = entry.revisions || [entry.revision];
    const commits = document.createElement("select");
    const pinned = () => {
      const name = form.elements.model.value.trim() || config.options.model;
      return [entry.name, entry.repository].includes(name) ? form.elements.model_revision.value.trim() : "";
    };
    if (revisions.length > 1) {
      commits.setAttribute("aria-label", "Cached revision for " + entry.name);
      for (const hash of revisions) commits.add(new Option(hash, hash));
      if (revisions.includes(pinned())) commits.value = pinned();
      commits.onchange = () => { commits.dataset.chosen = commits.value; };
      label.append(commits);
    }
    const use = modelButton("Use", entry.name, () => {
      const selected = commits.dataset.chosen || pinned() || entry.revision;
      if (!revisions.includes(selected)) {
        status.textContent = "That revision is unavailable. Clear Exact Hub revision or choose a cached revision.";
        return;
      }
      form.elements.model.value = entry.name;
      form.elements.model_revision.value = selected || "";
      commits.value = selected;
      delete commits.dataset.chosen;
      if (picker) picker.value = "";
      form.dispatchEvent(new Event("input"));
      showActive();
      showEstimate();
      status.textContent = "Selected " + entry.name + ".";
    });
    const remove = modelButton("Delete", entry.name, async () => {
      if (!window.confirm("Delete all cached revisions of " + entry.name + " from this model cache?")) return;
      remove.disabled = true;
      try {
        await request(route("/remove", {cache: selectedCache}), "POST", {repository: entry.repository});
        status.textContent = "Deleted " + entry.name + " from this cache.";
        await refresh();
      } catch (error) {
        status.textContent = error.message;
        remove.disabled = false;
      }
    });
    row.append(label, use, remove);
    return row;
  }

  async function check(download) {
    if (checking) return;
    checking = true;
    const name = model();
    const selectedCache = cache();
    const device = form.elements.device.value;
    const selectedRevision = revision();
    status.textContent = download ? "Checking model file sizes…" : "Checking this computer…";
    try {
      const params = {cache: selectedCache, name, device};
      if (download) Object.assign(params, {size: "1", revision: selectedRevision});
      const result = await request(route("/check", params));
      if (name !== model() || selectedCache !== cache() || device !== form.elements.device.value
        || selectedRevision !== revision()) {
        status.textContent = "The model settings changed. Check again to use the new settings.";
        return;
      }
      status.textContent = describeCheck(result);
      if (!download || result.cuda_available === false) return;
      const planned = result.download;
      if (!Number.isFinite(planned?.download_bytes)) {
        status.textContent += " Download size is unavailable. Check your connection and try again.";
        return;
      }
      if (planned.download_bytes === 0) return;
      const caution = result.memory_ok === false ? "\nThis model may run slowly or run out of memory." : "";
      if (!window.confirm("Download " + size(planned.download_bytes) + " for " + name + "?" + caution)) return;
      await startDownload({model: name, model_dir: selectedCache, model_revision: planned.revision || selectedRevision});
    } catch (error) {
      status.textContent = error.message;
    } finally {
      checking = false;
    }
  }

  picker?.addEventListener("change", () => { status.textContent = ""; showEstimate(); });
  form.elements.model.addEventListener("input", () => {
    form.elements.model_revision.value = "";
    showEstimate();
  });
  form.addEventListener("input", () => { if (manager.open) showActive(); });
  form.addEventListener("reset", () => queueMicrotask(() => {
    showEstimate();
    if (manager.open) refresh();
  }));
  showEstimate();
  manager.addEventListener("toggle", () => { if (manager.open) refresh(); });
  form.elements.model_dir.addEventListener("change", () => { if (manager.open) refresh(); });
  manager.querySelector("#check-model").onclick = () => check(false);
  manager.querySelector("#download-model").onclick = () => check(true);
  form.addEventListener("models-changed", () => { if (manager.open) refresh(); });
  return reconnect;
}

function modelButton(action, name, handler) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary";
  button.textContent = action;
  button.setAttribute("aria-label", action + " " + name);
  button.onclick = handler;
  return button;
}

function describeCheck(result) {
  const parts = [size(result.free_bytes) + " free in the model cache."];
  if (result.download) {
    const {total_bytes: total, download_bytes: remaining} = result.download;
    if (Number.isFinite(total)) parts.push("Model size " + size(total) + ".");
    if (remaining === 0) parts.push("The selected model is already downloaded.");
    else if (Number.isFinite(remaining)) parts.push(size(remaining) + " to download.");
  } else if (result.cached) parts.push("A revision of this model is already downloaded.");
  else if (result.estimated_size) parts.push("Approximate download size " + size(result.estimated_size) + ".");
  else parts.push("The Hub will check the download size before fetching weights.");
  if (result.memory_bytes) parts.push(size(result.memory_bytes) + " total system memory.");
  if (result.disk_ok === false) parts.push("This model may need more free storage.");
  if (result.memory_ok === false) parts.push("Try a smaller model if you run out of memory.");
  if (result.cuda_available === false) parts.push("CUDA is unavailable. Select CPU or Auto.");
  return parts.join(" ");
}
