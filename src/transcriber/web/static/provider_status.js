import {request} from "./transport.js";

export function setupProviderStatus(config) {
  const panel = document.getElementById("provider-settings");
  const select = panel.querySelector("#key-provider");
  const profile = panel.querySelector("#key-profile");
  const button = panel.querySelector("#check-key");
  const status = panel.querySelector("#key-status");
  for (const [id, name] of Object.entries(config.providers)) {
    select.add(new Option(name, id));
  }
  profile.defaultValue = config.default_profile;
  const pattern = new RegExp("^(?:" + config.profile_pattern + ")$");
  let pending;

  function clear() {
    pending?.abort();
    pending = null;
    status.textContent = "";
    panel.querySelector("code").textContent = "";
    button.disabled = false;
  }

  async function check() {
    if (pending) return;
    if (!pattern.test(profile.value.trim())) {
      status.textContent = "Enter a short profile name in lowercase, such as work.";
      return;
    }
    clear();
    const controller = new AbortController();
    pending = controller;
    button.disabled = true;
    status.textContent = "Checking the system credential store…";
    const payload = {provider: select.value, profile: profile.value.trim()};
    try {
      const result = await request("/providers/status", "POST", payload, controller.signal);
      if (pending !== controller) return;
      const action = result.saved ? "replace" : "connect";
      panel.querySelector("code").textContent =
        "uv run --no-sync transcribe providers " + action + " " +
        payload.provider + " --profile " + payload.profile;
      status.textContent = result.saved
        ? "Key saved locally. Provider access has not been tested."
        : "No key saved for this profile.";
    } catch (error) {
      if (pending !== controller) return;
      status.textContent = error.code === "PROFILE_INVALID"
        ? error.action
        : "Could not check the key. Unlock your system credential store and try again.";
    } finally {
      if (pending === controller) {
        pending = null;
        button.disabled = false;
      }
    }
  }

  panel.addEventListener("input", clear);
  profile.form.addEventListener("reset", clear);
  profile.addEventListener("keydown", event => {
    if (event.key === "Enter") {
      event.preventDefault();
      check();
    }
  });
  button.addEventListener("click", check);
}
