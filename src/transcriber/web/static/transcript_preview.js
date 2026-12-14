const PAGE_SIZE = 200;
const PLAYBACK_EVENTS = ["playing", "timeupdate", "seeking", "ended"];
const elements = id => document.getElementById(id);

let listeners;

export function clearTranscript() {
  listeners?.abort();
  listeners = null;
  elements("transcript-search").oninput = null;
  elements("more-lines").onclick = null;
  elements("transcript-lines").replaceChildren();
}

export function renderTranscript(data, player) {
  clearTranscript();
  listeners = new AbortController();
  const {signal} = listeners;
  const search = elements("transcript-search");
  const list = elements("transcript-lines");
  const more = elements("more-lines");
  let matches = data;
  let visible = PAGE_SIZE;
  let current;
  search.value = "";
  list.classList.toggle("synced", Boolean(player && !player.hidden && data.length));
  elements("transcript-tools").hidden = data.length === 0;

  function draw() {
    list.replaceChildren(...matches.slice(0, visible).map(cue => transcriptLine(cue, player)));
    more.hidden = visible >= matches.length;
  }
  function sync(follow = true) {
    const seconds = player?.currentTime;
    const index = player && !player.hidden && !player.ended
      ? matches.findLastIndex(cue => Number.isFinite(cue.start) && Number.isFinite(cue.end)
        && cue.start <= seconds && seconds < cue.end)
      : -1;
    if (index >= visible) {
      visible = Math.ceil((index + 1) / PAGE_SIZE) * PAGE_SIZE;
      draw();
    }
    const next = list.children[index];
    if (next === current) return;
    current?.removeAttribute("aria-current");
    current = next;
    if (current) {
      current.setAttribute("aria-current", "true");
      if (follow) keepVisible(list, current);
    }
  }

  search.oninput = () => {
    const value = search.value.trim().toLocaleLowerCase();
    matches = value ? data.filter(cue => cue.text.toLocaleLowerCase().includes(value)) : data;
    visible = PAGE_SIZE;
    draw();
    sync(false);
  };
  more.onclick = () => { visible += PAGE_SIZE; draw(); sync(false); };
  for (const event of PLAYBACK_EVENTS) {
    player?.addEventListener(event, () => {
      if (player.isConnected) sync(document.activeElement !== search);
    }, {signal});
  }
  player?.addEventListener("error", () => {
    if (!player.isConnected) return;
    draw();
    list.classList.remove("synced");
  }, {once: true, signal});
  draw();
}

function keepVisible(list, row) {
  const viewport = list.getBoundingClientRect();
  const item = row.getBoundingClientRect();
  if (item.top < viewport.top || item.bottom > viewport.bottom) {
    list.scrollTop += item.top - viewport.top;
  }
}

function transcriptLine(cue, player) {
  const line = document.createElement("li");
  const visibleTime = clock(cue.start);
  const seekable = player?.isConnected && !player.hidden && Number.isFinite(cue.start);
  const time = document.createElement(seekable ? "button" : "time");
  time.textContent = visibleTime;
  if (seekable) {
    time.type = "button";
    time.className = "seek";
    time.setAttribute("aria-label", "Seek to " + visibleTime);
    time.onclick = () => { player.currentTime = cue.start; };
  }
  const text = document.createElement("span");
  text.dir = "auto";
  text.textContent = cue.text;
  line.append(time, text);
  return line;
}

function clock(seconds) {
  if (!Number.isFinite(seconds)) return "Untimed";
  const t = Math.floor(seconds);
  return [Math.floor(t / 3600), Math.floor(t / 60) % 60, t % 60]
    .map(number => String(number).padStart(2, "0")).join(":");
}
