import {audioLink, downloadLink, jobPath, request} from "./transport.js";
import {displayMedia} from "./player.js";
import {renderTranscript} from "./transcript_preview.js";

const elements = id => document.getElementById(id);
const labels = {txt: "TXT", json: "JSON", srt: "SRT", vtt: "WebVTT", manifest: "Manifest"};
const methods = {
  "gemini-asr": "Gemini Transcribe 1",
  "audio-asr": "Local audio transcription", "text-aligned": "Supplied text alignment",
  "youtube-captions": "YouTube captions", "youtube-auto-captions": "YouTube automatic captions",
};

function cues(transcript) {
  if (Array.isArray(transcript.alignment?.lines)) return transcript.alignment.lines;
  return transcript.segments;
}

export async function showResult(job, player, isCurrent) {
  const manifest = job.result.verification || job.result.receipt;
  const verification = Boolean(job.result.verification);
  elements("outcome").textContent = verification
    ? "All listed files matched the manifest."
    : describeSpeech(manifest.speech_outcome);
  elements("result-heading").textContent = verification ? "Verified files" : "Downloads";
  elements("result-meta").textContent = methods[manifest.generation_method] || "Complete bundle";
  showFiles(job.id, manifest, verification);
  showWarnings(job.warnings, job.result.subtitle_quality);
  elements("playback-note").hidden = true;
  elements("transcript-tools").hidden = true;
  elements("transcript-lines").replaceChildren();
  elements("more-lines").hidden = true;
  if (job.has_transcript) {
    const transcript = await request(jobPath(job.id) + "/transcript");
    if (!isCurrent()) return null;
    if (job.has_playback) player = displayMedia(audioLink(job.id), job.result.waveform);
    if (!player) showPlaybackNote(job, manifest.generation_method);
    renderTranscript(cues(transcript), player);
    const language = transcript.language;
    const model = transcript.engine?.model;
    const revision = transcript.engine?.model_provenance?.revision;
    elements("result-meta").textContent = [
      elements("result-meta").textContent, language && "Language: " + language,
      model && "Model: " + model, revision && "Revision: " + revision,
      transcript.engine?.vocal_detection && !transcript.engine.vocal_detection.fallback && "Vocal sections detected",
      transcript.audio.enhancement?.preset === "reduce_rumble" && "Rumble reduced for recognition",
    ].filter(Boolean).join(" · ");
  }
  return player;
}

function showPlaybackNote(job, method) {
  const note = elements("playback-note");
  if (job.has_playback === undefined && job.result.waveform?.length) {
    note.textContent = "This older local server cannot open the saved audio. Keep this session open until the result is recovered.";
  } else if (method === "youtube-captions" || method === "youtube-auto-captions") {
    note.textContent = "This result uses YouTube captions. Choose Transcribe audio to get synchronized playback.";
  } else if (job.operation === "transcribe") {
    note.textContent = "No playback audio was retained for this job. The transcript and downloads are available below.";
  } else {
    return;
  }
  note.hidden = false;
}

function describeSpeech(outcome) {
  if (outcome?.status === "no_speech") {
    return outcome.reason === "digital_silence" ? "The selected audio is silent. Exports are ready."
      : "No speech was recognized. Exports are ready.";
  }
  if (outcome?.status === "recognized") return outcome.segment_count + " transcript segments. Exports are ready.";
  return "Exports are ready.";
}

function showFiles(id, manifest, verification) {
  const container = elements("downloads");
  container.replaceChildren();
  const files = [...manifest.files];
  if (!verification) files.push({filename: manifest.output_stem + ".manifest", format: "manifest"});
  for (const file of files) {
    const node = document.createElement(verification ? "p" : "a");
    if (!verification) {
      node.className = "download format-" + file.format;
      node.href = downloadLink(id, file.filename);
      node.download = file.filename;
      node.textContent = labels[file.format] || file.format;
    } else node.textContent = file.filename;
    container.append(node);
  }
}

function showWarnings(warnings, quality) {
  const list = elements("warnings");
  const messages = [...warnings];
  if (quality?.flagged_cue_count) messages.push(quality.flagged_cue_count + " subtitle cues may need review.");
  list.replaceChildren(...messages.map(message => {
    const item = document.createElement("li");
    item.textContent = message;
    return item;
  }));
  list.hidden = messages.length === 0;
}

