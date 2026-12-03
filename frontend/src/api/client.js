/**
 * Typed REST + resilient SSE client for EskoForge FastAPI backend.
 */

const API_BASE = "/api";

async function parseError(res) {
  let msg = `Request failed (${res.status})`;
  try {
    const data = await res.json();
    msg = data.detail || data.message || data.error || msg;
  } catch {
    // ignore non-json error bodies
  }
  return new Error(msg);
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw await parseError(res);
  return res.json();
}

/**
 * Consume an SSE POST response (`progress`, `heartbeat`, `complete`, `timeout`, `error`).
 */
async function consumeSseResponse(res, onProgress) {
  if (!res.ok) throw await parseError(res);
  if (!res.body) throw new Error("Streaming response body unavailable.");

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalSession = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      if (!frame.trim()) continue;
      let eventType = "message";
      const dataLines = [];

      for (const line of frame.split("\n")) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }

      if (!dataLines.length) continue;
      const payload = JSON.parse(dataLines.join("\n"));

      if (eventType === "progress" && onProgress) {
        onProgress(payload);
      } else if (eventType === "complete") {
        finalSession = payload;
      } else if (eventType === "timeout" || eventType === "error") {
        throw new Error(payload.message || "Streaming analysis interrupted.");
      }
      // `heartbeat` is silently acknowledged to keep the connection alive
    }
  }

  if (!finalSession) {
    throw new Error("Stream ended before returning the completed Revision Brief.");
  }
  return finalSession;
}

export async function loadSampleSessionStream(fresh = false, onProgress) {
  const res = await fetch(`${API_BASE}/sessions/sample/stream?fresh=${fresh}`, {
    method: "POST",
  });
  return consumeSseResponse(res, onProgress);
}

export async function analyzeCustomSessionStream({ artworkPdf, emailText, specXlsx }, onProgress) {
  const form = new FormData();
  form.append("artwork_pdf", artworkPdf);
  form.append("email_text", emailText);
  if (specXlsx) {
    form.append("spec_xlsx", specXlsx);
  }

  const res = await fetch(`${API_BASE}/sessions/analyze/stream`, {
    method: "POST",
    body: form,
  });
  return consumeSseResponse(res, onProgress);
}

export async function answerQuestion(sessionId, questionId, answer) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/questions/${questionId}/answer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answer }),
  });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export async function reviewRow(sessionId, rowId, payload) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/rows/${rowId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export async function sendFollowUpChat(sessionId, message, rowId = null) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, row_id: rowId }),
  });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export function getSessionImageUrl(sessionId) {
  return `${API_BASE}/sessions/${sessionId}/image`;
}

export function getExportUrl(sessionId, format = "markdown") {
  return `${API_BASE}/sessions/${sessionId}/export?format=${format}`;
}
