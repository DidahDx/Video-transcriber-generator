const API = "/api";
let token = "";

export const jobPath = id => "/jobs/" + encodeURIComponent(id);
export const audioLink = id => API + jobPath(id) + "/audio";

export async function request(path, method = "GET", payload, signal) {
  const headers = method === "GET" ? {} : {"X-Transcriber-Token": token};
  if (payload) headers["Content-Type"] = "application/json";
  const response = await fetch(API + path, {
    method, headers, signal, body: payload ? JSON.stringify(payload) : undefined,
  });
  if (!response.ok) throw await responseError(response);
  return response.json();
}

async function responseError(response) {
  try { return {...await response.json(), status: response.status}; }
  catch { return {status: response.status, message: "The local server did not respond to the request."}; }
}

export async function loadConfig() {
  const embedded = document.getElementById("page-config")?.textContent;
  const config = embedded && !embedded.startsWith("__")
    ? JSON.parse(embedded)
    : await request("/config");
  token = config.token;
  return config;
}

export function upload(id, role, file, onProgress) {
  const xhr = new XMLHttpRequest();
  const path = jobPath(id) + "/inputs/" + role + "?name=" + encodeURIComponent(file.name);
  const done = new Promise((resolve, reject) => {
    xhr.open("PUT", API + path);
    xhr.setRequestHeader("X-Transcriber-Token", token);
    xhr.upload.onprogress = event => onProgress(event.loaded, event.lengthComputable ? event.total : 0);
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) resolve();
      else {
        try { reject(JSON.parse(xhr.responseText)); }
        catch { reject({message: "The local upload failed."}); }
      }
    };
    xhr.onerror = () => reject({message: "The local upload was interrupted."});
    xhr.onabort = () => reject({cancelled: true});
    xhr.send(file);
  });
  return {done, abort: () => xhr.abort()};
}

export function downloadLink(id, name) {
  return API + jobPath(id) + "/files/" + encodeURIComponent(name);
}
