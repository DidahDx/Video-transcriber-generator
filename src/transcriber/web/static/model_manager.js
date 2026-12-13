import {request} from "./transport.js";
import {size} from "./sizes.js";

export function setupModelManager(form, config, startDownload) {
  const manager = form.querySelector("#model-manager");
  if (!manager) return;
  const list = manager.querySelector("#cached-models");
  const status = manager.querySelector("#model-manager-status");
  const cache = () => form.elements.model_dir.value.trim();
  const model = () => form.elements.model.value.trim() || config.options.model;
  const route = (action, values) => "/models" + action + "?" + new URLSearchParams(values);

  async function refresh() {
    const selectedCache = cache();
    list.replaceChildren();
    try {
      const {models} = await request(route("", {cache: selectedCache}));
      if (selectedCache !== cache()) return;
      if (!models.length) {
        const empty = document.createElement("li");
        empty.textContent = "No models downloaded in this cache.";
        list.append(empty);
      }
      for (const entry of models) list.append(modelRow(entry, selectedCache));
    } catch (error) {
      status.textContent = error.message;
    }
  }

  function modelRow(entry, selectedCache) {
    const row = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = entry.name + " · " + size(entry.size);
    const use = modelButton("Use", entry.name, () => {
      form.elements.model.value = entry.name;
      form.elements.model_revision.value = "";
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
    const name = model();
    const selectedCache = cache();
    const device = form.elements.device.value;
    const revision = form.elements.model_revision.value.trim();
    status.textContent = "Checking this computer…";
    try {
      const result = await request(route("/check", {cache: selectedCache, name, device}));
      if (name !== model() || selectedCache !== cache() || device !== form.elements.device.value
        || revision !== form.elements.model_revision.value.trim()) {
        status.textContent = "The model settings changed. Check again to use the new settings.";
        return;
      }
      status.textContent = describeCheck(result);
      if (!download || result.cuda_available === false) return;
      if (result.memory_ok === false && !window.confirm("This model may run slowly or run out of memory. Download it anyway?")) return;
      await startDownload({model: name, model_dir: selectedCache, model_revision: revision});
    } catch (error) {
      status.textContent = error.message;
    }
  }

  manager.addEventListener("toggle", () => { if (manager.open) refresh(); });
  form.elements.model_dir.addEventListener("change", () => { if (manager.open) refresh(); });
  manager.querySelector("#check-model").onclick = () => check(false);
  manager.querySelector("#download-model").onclick = () => check(true);
  form.addEventListener("models-changed", () => { if (manager.open) refresh(); });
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
  if (result.cached) parts.push("A revision of this model is already downloaded.");
  else if (result.estimated_size) parts.push("Approximate download size " + size(result.estimated_size) + ".");
  else parts.push("The Hub will check the download size before fetching weights.");
  if (result.memory_bytes) parts.push(size(result.memory_bytes) + " total system memory.");
  if (result.disk_ok === false) parts.push("This model may need more free storage.");
  if (result.memory_ok === false) parts.push("Try a smaller model if you run out of memory.");
  if (result.cuda_available === false) parts.push("CUDA is unavailable. Select CPU or Auto.");
  return parts.join(" ");
}
