function cleanedLink(input, config) {
  const value = input.value.trim();
  if (value.includes("\\") || /\s/.test(value)) return value;
  let url;
  try { url = new URL(value); }
  catch { return value; }
  const provider = config.platform_providers?.[url.hostname];
  const allowed = config.platform_query_keys?.[provider];
  if (!allowed || url.username || url.password || !["http:", "https:"].includes(url.protocol)) return value;
  const keys = new Set(url.searchParams.keys());
  if (!url.hash && [...keys].every(key => allowed.includes(key))) return value;
  for (const key of keys) {
    if (!allowed.includes(key)) url.searchParams.delete(key);
  }
  url.hash = "";
  return url.href;
}

export function setupLinkCleanup(form, config) {
  const input = form.querySelector("#url");
  const button = form.querySelector("#clean-link");
  const direct = form.elements.direct_url;
  function update() {
    button.hidden = direct.checked || cleanedLink(input, config) === input.value.trim();
  }
  function clean() {
    if (!direct.checked) input.value = cleanedLink(input, config);
    update();
  }
  input.addEventListener("input", update);
  direct.addEventListener("change", update);
  form.addEventListener("reset", () => queueMicrotask(update));
  button.addEventListener("click", () => {
    clean();
    input.focus();
  });
  form.addEventListener("submit", clean, {capture: true});
}
