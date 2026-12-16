const PAGE_SIZE = 200;
const PLAYBACK_EVENTS = ["playing", "timeupdate", "seeking", "ended"];
const elements = id => document.getElementById(id);

let listeners;

export function clearTranscript() {
  listeners?.abort();
  listeners = null;
  elements("search-results").hidden = true;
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
    list.children[selected]?.classList.add("selected-match");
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

  let selected = -1;
  const results = elements("search-results");
  const status = elements("match-status");
  const previous = elements("previous-match");
  const next = elements("next-match");

  function selectMatch(index) {
    list.children[selected]?.classList.remove("selected-match");
    selected = index;
    if (selected >= visible) {
      visible = Math.ceil((selected + 1) / PAGE_SIZE) * PAGE_SIZE;
      draw();
      sync(false);
    }
    const row = list.children[selected];
    if (row) {
      row.classList.add("selected-match");
      if (list.classList.contains("synced")) keepVisible(list, row);
      else row.scrollIntoView({block: "nearest"});
    }
    status.textContent = matches.length ? "Match " + (index + 1) + " of " + matches.length
      : "No matches. Try another word or clear the search.";
    previous.hidden = next.hidden = matches.length < 2;
    previous.disabled = index <= 0;
    next.disabled = index >= matches.length - 1;
  }

  function filterLines() {
    const value = search.value.trim().toLocaleLowerCase();
    matches = value ? data.filter(cue => cue.text.toLocaleLowerCase().includes(value)) : data;
    visible = PAGE_SIZE;
    selected = -1;
    draw();
    results.hidden = !value;
    if (value) selectMatch(0);
    sync(!value);
  }
  search.addEventListener("input", filterLines, {signal});
  previous.addEventListener("click", () => selectMatch(selected - 1), {signal});
  next.addEventListener("click", () => selectMatch(selected + 1), {signal});
  elements("clear-search").addEventListener("click", () => {
    search.value = "";
    filterLines();
    search.focus();
  }, {signal});
  more.onclick = () => {
    visible += PAGE_SIZE;
    draw();
    sync(false);
  };
  for (const event of PLAYBACK_EVENTS) {
    player?.addEventListener(event, () => {
      if (player.isConnected) sync(results.hidden && document.activeElement !== search);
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
