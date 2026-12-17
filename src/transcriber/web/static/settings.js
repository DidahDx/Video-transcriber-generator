const FORMATS = [
  ["txt", "TXT · readable text"],
  ["json", "JSON · timed data"],
  ["srt", "SRT · video subtitles"],
  ["vtt", "WebVTT · captions"],
];

const outputSettings = [
  ["name", "Run label", "text", "Adds a label to the export names."],
  ["output_dir", "Output subfolder", "text", "Relative to the project’s transcripts folder."],
  ["overwrite", "Replace matching exports", "checkbox"],
  ["error_format", "Error details", ["text", "json"]],
];

const groups = [
  ["Language and model", "Recognition and vocabulary", [
    ["language", "Language code", "text", "Blank detects automatically. Examples: en, sw, fr."],
    ["mixed_language", "Redetect language during audio", "checkbox", "Experimental. Use with automatic language and audio transcription."],
    ["model", "Recognition model", "text", "Choose a Whisper model or enter a compatible Hub ID or approved cache path."],
    ["hotwords", "Recurring vocabulary", "textarea", "Names, local spellings or short phrases to listen for throughout the recording. Separate them with commas."],
    ["initial_prompt", "Vocabulary hints", "textarea", "Names or terms in the spoken language."],
  ]],
  ["Audio and timing", "Original timeline · first track", [
    ["audio_stream", "Audio track index", "number", "Zero is the first track."],
    ["song_silence_guard", "Reduce invented lyrics during pauses", "checkbox", "Song only. May skip quiet vocals. Leave off if lyrics are missing."],
    ["detect_vocals", "Detect vocal sections", "checkbox", "Song only. Requires the offline vocal separator. See the Guide tab for setup."],
    ["reduce_rumble", "Reduce rumble", "checkbox", "Filters low-frequency noise for recognition. Playback stays unfiltered."],
    ["no_vad", "Keep audio outside detected speech", "checkbox", "Try this for singing or speech over music."],
    ["start_seconds", "Start at (seconds)", "number-any"],
    ["end_seconds", "End at (seconds)", "number-any"],
    ["align", "Refine English word timings", "checkbox"],
    ["reference", "Supplied English transcript or lyrics", "file", "Choose a text file to align known wording. Clip limit is five minutes."],
    ["anchors", "Alignment anchors", "file", "Optional JSON using line numbers and original playback seconds."],
  ]],
  ["Export files", "Filenames and destination", outputSettings.slice(0, 3)],
  ["Advanced settings", "Model versions, performance and diagnostics", [
    ["model_dir", "Model cache subfolder", "text", "Relative to the project’s model cache."],
    ["model_revision", "Exact Hub revision", "text", "Optional. Pin the model to a specific version with its 40-character commit ID."],
    ["window_seconds", "Inference window (seconds)", "number", "Choose 10–120 seconds. Smaller windows can lower memory use."],

    ["device", "Device", ["cpu", "cuda", "auto"]],
    ["compute_type", "Compute type", "text", "Controls memory use and precision. Keep the default or use a supported type such as int8 or float32."],
    ["cpu_threads", "CPU threads", "number", "Use zero to let the engine select."],
    ["max_duration", "Maximum duration (seconds)", "number-any", "Reject longer recordings before recognition to limit processing time."],
    ["max_download_mb", "Maximum input size (MiB)", "number-any", "Sets the file size limit. 1,024 MiB equals 1 GiB."],
    ["download_timeout", "Direct-download timeout (seconds)", "number-any"],
    ["allow_private_network", "Allow trusted private-network links", "checkbox", "Available when enabled in the local launcher."],
    ["work_dir", "Temporary workspace subfolder", "text", "Relative to the project’s .cache/web-work folder."],
    ["progress", "Progress details", ["auto", "plain", "json", "none"]],
    ["quiet", "Quiet mode", "checkbox", "Keep warnings and errors visible."],
    outputSettings[3],
  ]],
];

export function configure(config) {
  document.getElementById("gemini-profile").defaultValue = config.default_profile;
  document.getElementById("gemini-note").textContent =
    "Google receives only the selected audio after you approve the estimated cost. " +
    "Up to " + config.gemini.max_minutes + " minutes. Set up a key in Settings → Provider keys.";
  addFormats("transcribe-formats", true);
  addFormats("reexport-formats", true);
  addFormats("verify-formats", false);

  const holder = document.querySelector("#setting-groups");
  for (const [name, hint, controls] of groups) {
    const section = document.createElement("details");
    const summary = document.createElement("summary");
    const note = document.createElement("span");
    note.textContent = hint;
    summary.append(name, note);
    section.append(summary, fields(controls, config, "transcribe"));
    holder.append(section);
  }
  document.querySelector("#reexport-settings").append(fields(outputSettings, config, "reexport"));
  document.querySelector("#verify > .error").before(
    fields([outputSettings[3]], config, "verify"),
  );
  document.querySelector("#media-root").textContent = config.media_root;
  document.querySelector("#version").textContent = "Video Transcriber " + config.version;
}

function addFormats(container, checked) {
  const options = document.createElement("div");
  options.className = "formats";
  for (const [value, text] of FORMATS) {
    const label = document.createElement("label");
    const control = document.createElement("input");
    control.type = "checkbox";
    control.name = "format_choice";
    control.value = value;
    control.defaultChecked = checked;
    label.className = "format-" + value;
    const [name, description] = text.split(" · ");
    const detail = document.createElement("span");
    detail.className = "format-description";
    detail.textContent = " · " + description;
    label.title = description;
    const caption = document.createElement("span");
    caption.append(name, detail);
    label.append(control, caption);
    options.append(label);
  }
  document.getElementById(container).append(options);
}

function fields(definitions, config, scope) {
  const group = document.createElement("div");
  group.className = "fields";
  for (const [name, title, type, hint] of definitions) {
    if (["reduce_rumble", "detect_vocals", "song_silence_guard", "hotwords"].includes(name) && !Object.hasOwn(config.options, name)) continue;
    const field = document.createElement("div");
    const label = document.createElement("label");
    const identifier = scope + "-" + name;
    field.className = "field";
    label.htmlFor = identifier;
    label.textContent = title;
    const control = input(name, type, config);
    control.id = identifier;
    if (control.type === "checkbox") {
      label.className = "check";
      label.prepend(control);
      field.append(label);
    } else {
      field.append(label, control);
    }
    if (name === "model") field.append(modelSuggestions(control, config.model_names || []));
    if (hint) {
      const help = document.createElement("p");
      help.className = "hint";
      help.id = identifier + "-hint";
      help.textContent = hint;
      field.append(help);
      control.setAttribute("aria-describedby", help.id);
    }
    group.append(field);
  }
  return group;
}

function modelSuggestions(control, names) {
  const list = document.createElement("datalist");
  list.id = control.id + "-choices";
  control.setAttribute("list", list.id);
  control.spellcheck = false;
  control.autocapitalize = "none";
  for (const name of names) list.append(new Option(name, name));
  return list;
}

function input(name, type, config) {
  const defaultValue = config.options[name];
  const select = Array.isArray(type);
  const element = document.createElement(select ? "select" : type === "textarea" ? "textarea" : "input");
  element.name = name;
  if (select) {
    for (const value of type) {
      const option = new Option(value, value, value === defaultValue, value === defaultValue);
      element.add(option);
    }
  } else if (type === "textarea") {
    element.rows = 3;
  } else {
    element.type = type === "number-any" ? "number" : type;
    if (type === "number-any") element.step = "any";
    if (element.type === "number") element.min = 0;
    if (name === "window_seconds") {
      element.min = 10;
      element.max = 120;
    }
    if (name === "reference") element.accept = ".txt,text/plain";
    if (name === "anchors") element.accept = ".json,application/json";
    if (name === "allow_private_network") element.disabled = !config.private_network;
    if (defaultValue != null && type !== "checkbox") element.placeholder = String(defaultValue);
  }
  return element;
}

export function selectedFormats(form) {
  return Array.from(form.querySelectorAll('[name="format_choice"]:checked'), control => control.value);
}

export function settingsFor(form) {
  const options = {};
  for (const control of form.querySelectorAll(".fields [name]")) {
    if (control.disabled || control.type === "file") continue;
    if (control.type === "checkbox") options[control.name] = control.checked;
    else if (control.value.trim()) options[control.name] = control.value.trim();
  }
  const formats = selectedFormats(form);
  if (formats.length) options.formats = formats.join(",");
  return options;
}

export function songSettings(config) {
  return Object.hasOwn(config.options, "song") ? {song: true} : {no_vad: true};
}

export function syncSource(form, config) {
  const mode = form.elements.mode.value;
  for (const choice of ["file", "link", "path"]) {
    const source = document.getElementById(choice + "-source");
    source.hidden = mode !== choice;
    for (const input of source.querySelectorAll("input")) input.disabled = choice !== mode;
  }
  let host;
  try { host = new URL(form.querySelector("#url").value).hostname; } catch { /* Waiting for a URL. */ }
  const isYouTube = mode === "link" && config.youtube_hosts.includes(host);
  const choices = form.querySelector("#youtube-method");
  choices.hidden = !isYouTube;
  for (const input of choices.querySelectorAll("input")) input.disabled = !isYouTube;
  const captions = isYouTube && form.elements.youtube_method.value === "captions";
  form.elements.direct_url.disabled = mode !== "link" || captions;
  const hosted = !captions && form.elements.provider.value === "gemini";
  form.querySelector("#recognition-choice").hidden = captions;
  form.querySelector("#gemini-options").hidden = !hosted;
  form.querySelector("#audio-kind").hidden = captions || hosted;
  form.querySelector("#model-manager").hidden = hosted;
  for (const name of [...config.gemini.local_options, "reference", "anchors"]) {
    const control = form.elements[name];
    if (control?.closest?.(".field")) {
      control.disabled = hosted;
      control.closest(".field").hidden = hosted;
    }
  }
  const song = form.elements.audio_kind.value === "song";
  form.querySelector("#song-help").hidden = !song;
  form.querySelector("#speech-hint").hidden = song;
  form.querySelector("#song-legacy-hint").hidden = !song || Object.hasOwn(config.options, "song");
  for (const name of ["start_seconds", "end_seconds", "align", "reference", "anchors",
                      "mixed_language", "model_revision"]) form.elements[name].disabled = captions;
  form.elements.no_vad.disabled = captions || song;
  form.elements.no_vad.closest(".field").hidden = song;
  const automatic = !captions && !hosted && !form.elements.reference.files?.length;
  if (form.elements.hotwords) form.elements.hotwords.disabled = !automatic;
  for (const name of ["detect_vocals", "song_silence_guard"]) {
    if (form.elements[name]) form.elements[name].disabled = !automatic || !song;
  }
  if (form.elements.reduce_rumble) form.elements.reduce_rumble.disabled = captions;
  form.elements.allow_private_network.disabled = !config.private_network || mode !== "link";
  if (hosted) {
    for (const name of ["align", "reference", "anchors", "model_revision", "no_vad", "mixed_language"]) {
      form.elements[name].disabled = true;
      form.elements[name].closest(".field").hidden = true;
    }
  }
  const language = form.elements.language.value.trim() || "Automatic language";
  const formats = selectedFormats(form).map(format => format === "vtt" ? "WebVTT" : format.toUpperCase());
  const name = form.elements.model.value.trim() || config.options.model;
  form.querySelector("#selection").textContent = captions ? "YouTube captions" :
    hosted ? "Gemini Transcribe 1 · " + language :
    !automatic ? "Align supplied text" : [name, song ? "Song" : "Speech", language].join(" · ");
  form.querySelector("#change-model").hidden = !automatic;
  form.querySelector('button[type="submit"]').disabled = formats.length === 0;
}
