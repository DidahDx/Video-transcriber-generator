const SEEK_STEP_SECONDS = 5;
const MIN_BAR_PERCENT = 7;
const PROGRESS_EVENTS = ["loadedmetadata", "durationchange", "timeupdate", "seeking", "seeked", "ended"];

export function attachWaveformPlayer(audio, peaks) {
  const controls = document.getElementById("waveform-player-template").content.firstElementChild.cloneNode(true);
  const seekArea = controls.querySelector(".waveform-seek");
  const slider = controls.querySelector(".waveform-slider");
  const play = controls.querySelector(".waveform-play");
  const mute = controls.querySelector(".waveform-mute");
  const rate = controls.querySelector("select");
  const message = controls.querySelector(".waveform-message");
  const elapsed = controls.querySelector("[data-elapsed]");
  const midpoint = controls.querySelector("[data-midpoint]");
  const total = controls.querySelector("[data-duration]");
  drawWaveform(controls.querySelector(".waveform"), peaks);

  function sync() {
    const duration = audio.duration;
    const ready = Number.isFinite(duration) && duration > 0;
    slider.disabled = !ready;
    play.disabled = !ready;
    if (!ready) return;
    const position = Math.min(audio.currentTime, duration);
    slider.max = duration;
    slider.value = position;
    slider.setAttribute("aria-valuetext", playbackTime(position) + " of " + playbackTime(duration));
    seekArea.style.setProperty("--played", position / duration * 100 + "%");
    elapsed.textContent = playbackTime(position);
    midpoint.textContent = playbackTime(duration / 2);
    total.textContent = playbackTime(duration);
  }

  for (const event of PROGRESS_EVENTS) audio.addEventListener(event, sync);
  for (const event of ["play", "pause", "ended"]) {
    audio.addEventListener(event, () => {
      play.textContent = audio.paused || audio.ended ? "Play audio" : "Pause audio";
    });
  }
  play.onclick = async () => {
    if (!audio.paused) {
      audio.pause();
      return;
    }
    try {
      message.hidden = true;
      if (audio.ended) audio.currentTime = 0;
      await audio.play();
    } catch {
      message.textContent = "Playback could not start. Try playing the audio again.";
      message.hidden = false;
    }
  };
  slider.oninput = () => { audio.currentTime = slider.valueAsNumber; };
  slider.onkeydown = event => seekWithKeyboard(event, audio);
  mute.onclick = () => {
    audio.muted = !audio.muted;
    mute.textContent = audio.muted ? "Unmute" : "Mute";
  };
  rate.onchange = () => { audio.playbackRate = Number(rate.value); };
  sync();
  return controls;
}

function drawWaveform(container, peaks) {
  const strongest = Math.max(...peaks);
  for (const peak of peaks) {
    const bar = document.createElement("i");
    const magnitude = strongest > 0 ? Math.sqrt(peak / strongest) : 0;
    bar.style.setProperty("--peak", Math.max(MIN_BAR_PERCENT, Math.round(magnitude * 100)) + "%");
    container.append(bar);
  }
}

function seekWithKeyboard(event, audio) {
  const backward = event.key === "ArrowLeft" || event.key === "ArrowDown";
  const forward = event.key === "ArrowRight" || event.key === "ArrowUp";
  if (!backward && !forward) return;
  event.preventDefault();
  const step = backward ? -SEEK_STEP_SECONDS : SEEK_STEP_SECONDS;
  audio.currentTime = Math.max(0, Math.min(audio.duration, audio.currentTime + step));
}

function playbackTime(seconds) {
  const elapsed = Math.floor(seconds);
  const hours = Math.floor(elapsed / 3600);
  const minutes = Math.floor(elapsed / 60) % 60;
  const remainder = elapsed % 60;
  const pad = value => String(value).padStart(2, "0");
  return (hours ? hours + ":" : "") + pad(minutes) + ":" + pad(remainder);
}
