// One function per backend endpoint. Every error becomes a readable message.

const BASE = import.meta.env.VITE_API_BASE ?? "";

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, options);
  } catch {
    throw new Error("Cannot reach the LinkRAG server. Is the backend running on port 8000?");
  }
  if (response.status === 204) return null;

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(readableError(body) ?? `Request failed (${response.status}).`);
  }
  return body;
}

function readableError(body) {
  if (!body?.detail) return null;
  if (typeof body.detail === "string") return body.detail;
  // FastAPI validation errors are a list of {loc, msg}
  return body.detail.map((d) => d.msg).join("; ");
}

const json = (data) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

export const api = {
  listDocuments: () => request("/api/documents"),
  getDocument: (id) => request(`/api/documents/${id}`),
  deleteDocument: (id) => request(`/api/documents/${id}`, { method: "DELETE" }),
  upload(file) {
    const form = new FormData();
    form.append("file", file);
    return request("/api/documents", { method: "POST", body: form });
  },
  ask: (docId, question, mode, useLlm = true) =>
    request("/api/ask", json({ doc_id: docId, question, mode, use_llm: useLlm })),
  compare: (docId, question) => request("/api/compare", json({ doc_id: docId, question })),
  graph: (id) => request(`/api/documents/${id}/graph`),
  note: (id, noteId) => request(`/api/documents/${id}/notes/${noteId}`),
  usage: () => request("/api/usage"),
  exportUrl: (id) => `${BASE}/api/documents/${id}/okf.zip`,
};
