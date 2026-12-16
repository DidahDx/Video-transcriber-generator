const STARTUP_TIMEOUT_MS = 10000;
const status = document.getElementById("page-status");
const retry = document.getElementById("retry-page");

function unavailable() {
  status.hidden = false;
  status.textContent = "The controls could not load. Check that the local server is running and try again.";
  retry.hidden = false;
}

const timeout = setTimeout(unavailable, STARTUP_TIMEOUT_MS);
import("./app.js")
  .then(app => app.openPage())
  .catch(unavailable)
  .finally(() => clearTimeout(timeout));
