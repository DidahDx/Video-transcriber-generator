const STORAGE_KEY = "transcriber.currentTranscript";
let current;

export function currentTranscript() {
  if (current !== undefined) return current;
  try {
    const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY));
    current = typeof saved?.id === "string" ? saved : null;
  } catch {
    current = null;
  }
  return current;
}

export function rememberTranscript(id, position) {
  current = {id, position};
  try { sessionStorage.setItem(STORAGE_KEY, JSON.stringify(current)); }
  catch { /* In-memory state is available if storage is blocked. */ }
}

export function forgetTranscript() {
  current = null;
  try { sessionStorage.removeItem(STORAGE_KEY); }
  catch { /* Storage may be blocked. */ }
}
