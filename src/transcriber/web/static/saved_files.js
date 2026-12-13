export function setupSavedFiles() {
  for (const id of ["bundle", "saved-json"]) {
    const input = document.getElementById(id);
    const status = document.getElementById(id + "-selection");
    const update = () => {
      const files = Array.from(input.files, file => file.name);
      status.textContent = files.length ? "Selected: " + files.join(", ") : "";
    };
    input.addEventListener("change", update);
    input.form.addEventListener("reset", () => queueMicrotask(update));
    update();
  }
}
