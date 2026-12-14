import {size} from "./sizes.js";

export function describeEvent(event) {
  if (event.unit === "bytes" && event.completed != null) {
    const total = event.total ? " / " + (event.total_is_estimate ? "~" : "") + size(event.total) : "";
    const rate = event.rate_per_second ? " · " + size(event.rate_per_second) + "/s" : "";
    if (event.transferred_bytes != null) {
      return size(event.completed) + total + " ready · " + size(event.transferred_bytes) + " downloaded" + rate;
    }
    return size(event.completed) + total + rate;
  }
  if (event.unit === "audio_seconds" && event.completed != null) {
    return Math.round(event.completed) + (event.total ? " / " + Math.round(event.total) : "") + " s of audio";
  }
  return "";
}

