import {attachWaveformPlayer} from "./waveform_player.js";

let objectUrl;
let stopDrawing;

export function displayMedia(source, peaks) {
  const container = document.getElementById("player");
  stopDrawing?.();
  stopDrawing = null;
  const previous = container.querySelector("audio, video");
  if (previous) {
    previous.pause();
    previous.removeAttribute("src");
    previous.load();
  }
  container.replaceChildren();
  container.hidden = true;
  if (objectUrl) {
    URL.revokeObjectURL(objectUrl);
    objectUrl = null;
  }
  if (!source) return null;

  const analyzed = typeof source === "string";
  const player = document.createElement(!analyzed && source.type.startsWith("video") ? "video" : "audio");
  const hint = document.createElement("p");
  hint.className = "hint";
  if (analyzed) hint.textContent = "Select a point on the waveform or a transcript timestamp to jump there.";
  hint.hidden = !analyzed;
  player.controls = true;
  player.preload = "metadata";
  player.setAttribute("aria-label", analyzed ? "Analyzed audio" : "Source recording");
  player.addEventListener("error", () => {
    player.hidden = true;
    hint.textContent = "Audio playback is unavailable.";
    hint.hidden = false;
  }, {once: true});
  player.src = analyzed ? source : (objectUrl = URL.createObjectURL(source));
  container.append(player, hint);
  if (analyzed && Array.isArray(peaks) && peaks.length > 0) {
    const waveform = attachWaveformPlayer(player, peaks);
    const {controls} = waveform;
    stopDrawing = waveform.stopDrawing;
    container.prepend(controls);
    player.controls = false;
    player.classList.add("waveform-audio");
    player.addEventListener("error", () => { controls.hidden = true; }, {once: true});
  } else if (analyzed) {
    hint.textContent = "Play the analyzed audio to follow the transcript. Select a timestamp to jump there.";
  }
  container.hidden = false;
  return player;
}
