// Small fetch helpers for the backend.
// We always use RELATIVE urls (/api/...), so the same build works:
//   - locally, through the Vite dev proxy
//   - on EC2, through Nginx

const TOKEN_KEY = "token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

// App.jsx sets this so any 401 sends the user back to the Login screen
let onUnauthorized = () => {};
export function setOnUnauthorized(fn) {
  onUnauthorized = fn;
}

async function request(method, path, body) {
  const headers = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let payload;
  if (body instanceof FormData) {
    payload = body; // the browser sets the multipart Content-Type itself
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  const res = await fetch(`/api${path}`, { method, headers, body: payload });
  const data = await res.json().catch(() => ({}));

  if (res.status === 401 && token) {
    clearToken();
    onUnauthorized();
  }
  if (!res.ok) {
    // FastAPI puts the human-readable error in "detail"
    const detail = typeof data.detail === "string" ? data.detail : null;
    const fallback = res.status === 413 ? "File too large (max 5 MB)" : `Request failed (${res.status})`;
    throw new Error(detail || fallback);
  }
  return data;
}

export const api = {
  register: (name, email, password) => request("POST", "/auth/register", { name, email, password }),
  login: (email, password) => request("POST", "/auth/login", { email, password }),
  me: () => request("GET", "/me"),
  listFiles: () => request("GET", "/files"),
  uploadFile: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("POST", "/files", form);
  },
  deleteFile: (id) => request("DELETE", `/files/${id}`),
};
