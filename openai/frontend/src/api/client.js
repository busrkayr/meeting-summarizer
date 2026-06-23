const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

// Core Fetcher 

async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`;

  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });

  const data = await response.json();

  if (!response.ok) {
    const message =
      data?.detail || data?.error || `HTTP ${response.status}`;
    throw new Error(message);
  }

  return data;
}

// Meetings 

export const meetingsApi = {
  list(limit = 50, offset = 0) {
    return request(`/api/meetings/?limit=${limit}&offset=${offset}`);
  },

  get(meetingId) {
    return request(`/api/meetings/${meetingId}`);
  },

  getStatus(meetingId) {
    return request(`/api/meetings/${meetingId}/status`);
  },

  update(meetingId, payload) {
    return request(`/api/meetings/${meetingId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  delete(meetingId) {
    return request(`/api/meetings/${meetingId}`, { method: "DELETE" });
  },
};

// Transcribe 

export const transcribeApi = {
  upload(file, title = "", language = "tr", onProgress) {
    return new Promise((resolve, reject) => {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("title", title);
      formData.append("language", language);

      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${BASE_URL}/api/transcribe/upload`);

      if (onProgress) {
        xhr.upload.addEventListener("progress", (e) => {
          if (e.lengthComputable) {
            onProgress(Math.round((e.loaded / e.total) * 100));
          }
        });
      }

      xhr.onload = () => {
        try {
          const data = JSON.parse(xhr.responseText);
          if (xhr.status >= 200 && xhr.status < 300) {
            resolve(data);
          } else {
            reject(new Error(data?.detail || `HTTP ${xhr.status}`));
          }
        } catch {
          reject(new Error("Sunucu yanıtı okunamadı"));
        }
      };

      xhr.onerror = () => reject(new Error("Ağ bağlantısı hatası"));
      xhr.ontimeout = () => reject(new Error("İstek zaman aşımına uğradı"));
      xhr.timeout = 30 * 60 * 1000; // 30 dakika

      xhr.send(formData);
    });
  },

  getTranscript(meetingId) {
    return request(`/api/transcribe/${meetingId}/transcript`);
  },
};

// Summarize 

export const summarizeApi = {
  run(meetingId, language = "tr") {
    return request("/api/summarize/run", {
      method: "POST",
      body: JSON.stringify({ meeting_id: meetingId, language }),
    });
  },

  fromText(text, language = "tr") {
    return request("/api/summarize/text", {
      method: "POST",
      body: JSON.stringify({ text, language }),
    });
  },

  getActions(meetingId) {
    return request(`/api/summarize/${meetingId}/actions`);
  },

  exportMarkdown(meetingId) {
    return request(`/api/summarize/${meetingId}/export`);
  },
};

// Health

export const healthApi = {
  check() {
    return request("/health");
  },
  formats() {
    return request("/api/supported-formats");
  },
};