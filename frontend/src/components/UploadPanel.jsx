import { useState, useRef, useCallback } from "react";
import { useUpload } from "../hooks/useUpload";

const ACCEPT = ".mp3,.mp4,.wav,.m4a,.webm,.ogg,.flac,.mpeg,.mpga";

export default function UploadPanel({ onComplete }) {
  const { upload, status, progress, error, isBusy, reset } = useUpload();
  const [dragOver, setDragOver] = useState(false);
  const [title, setTitle] = useState("");
  const [language, setLanguage] = useState("tr");
  const [file, setFile] = useState(null);
  const inputRef = useRef();

  const handleFile = useCallback((f) => {
    if (!f) return;
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.[^/.]+$/, ""));
  }, [title]);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  }, [handleFile]);

  const handleSubmit = async () => {
    if (!file || isBusy) return;
    try {
      const meeting = await upload(file, { title, language });
      onComplete?.(meeting);
    } catch (_) {}
  };

  const handleReset = () => {
    reset();
    setFile(null);
    setTitle("");
  };

  const statusMessages = {
    uploading:  `Yükleniyor... %${progress}`,
    processing: "İşleniyor (bu birkaç dakika sürebilir)...",
    done:       "Tamamlandı!",
    error:      error || "Bir hata oluştu",
  };

  return (
    <div className="card animate-fade-in" style={{ maxWidth: 580 }}>
      {/* Header */}
      <div className="flex items-center gap-3" style={{ marginBottom: 24 }}>
        <div style={{
          width: 40, height: 40, borderRadius: 10,
          background: "var(--accent-glow)",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: "1.2rem",
        }}>🎙️</div>
        <div>
          <h2 style={{ fontSize: "1.1rem", marginBottom: 2 }}>
            Toplantı Yükle
          </h2>
          <p style={{ fontSize: "0.8rem", color: "var(--text-3)" }}>
            mp3 · wav · m4a · webm · ogg · flac
          </p>
        </div>
      </div>

      {/* Drop Zone */}
      {!file ? (
        <div
          onDrop={handleDrop}
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onClick={() => inputRef.current?.click()}
          style={{
            border: `2px dashed ${dragOver ? "var(--accent)" : "var(--border-2)"}`,
            borderRadius: "var(--radius-lg)",
            padding: "40px 24px",
            textAlign: "center",
            cursor: "pointer",
            transition: "all 0.2s",
            background: dragOver ? "var(--accent-glow)" : "var(--bg)",
            marginBottom: 20,
          }}
        >
          <div style={{ fontSize: "2.5rem", marginBottom: 12 }}>📂</div>
          <p style={{ color: "var(--text-2)", fontSize: "0.95rem", marginBottom: 6 }}>
            Ses dosyasını sürükle bırak
          </p>
          <p style={{ color: "var(--text-3)", fontSize: "0.8rem" }}>
            veya tıkla ve seç · Maks. 100 MB
          </p>
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT}
            style={{ display: "none" }}
            onChange={(e) => handleFile(e.target.files[0])}
          />
        </div>
      ) : (
        <div style={{
          background: "var(--bg-3)",
          border: "1px solid var(--border)",
          borderRadius: "var(--radius)",
          padding: "14px 16px",
          marginBottom: 20,
          display: "flex",
          alignItems: "center",
          gap: 12,
        }}>
          <span style={{ fontSize: "1.4rem" }}>🎵</span>
          <div style={{ flex: 1, minWidth: 0 }}>
            <p style={{
              fontSize: "0.9rem",
              fontWeight: 600,
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}>{file.name}</p>
            <p style={{ fontSize: "0.78rem", color: "var(--text-3)" }}>
              {(file.size / 1024 / 1024).toFixed(1)} MB
            </p>
          </div>
          {!isBusy && (
            <button className="btn btn-ghost btn-sm" onClick={handleReset}>
              ✕
            </button>
          )}
        </div>
      )}

      {/* Options */}
      {file && !isBusy && status !== "done" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 20 }}>
          <div>
            <label style={{
              display: "block",
              fontSize: "0.8rem",
              color: "var(--text-2)",
              marginBottom: 6,
              fontWeight: 600,
            }}>Toplantı Başlığı</label>
            <input
              className="input"
              placeholder="Başlık girin (isteğe bağlı)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div>
            <label style={{
              display: "block",
              fontSize: "0.8rem",
              color: "var(--text-2)",
              marginBottom: 6,
              fontWeight: 600,
            }}>Özet Dili</label>
            <select
              className="input"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              style={{ cursor: "pointer" }}
            >
              <option value="tr">🇹🇷 Türkçe</option>
              <option value="en">🇬🇧 English</option>
            </select>
          </div>
        </div>
      )}

      {/* Progress */}
      {isBusy && (
        <div style={{ marginBottom: 20 }}>
          <div className="flex justify-between" style={{ marginBottom: 8 }}>
            <span style={{ fontSize: "0.82rem", color: "var(--text-2)" }}>
              {statusMessages[status]}
            </span>
            <span style={{ fontSize: "0.82rem", color: "var(--accent)" }}>
              {status === "uploading" ? `${progress}%` : ""}
            </span>
          </div>
          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: status === "uploading" ? `${progress}%` : "100%" }}
            />
          </div>
          {status === "processing" && (
            <p style={{
              fontSize: "0.75rem",
              color: "var(--text-3)",
              marginTop: 8,
              textAlign: "center",
            }}>
              ⚡ Whisper transkripsiyon + LLM özet çalışıyor...
            </p>
          )}
        </div>
      )}

      {/* Error */}
      {status === "error" && (
        <div style={{
          background: "var(--red-dim)",
          border: "1px solid var(--red)",
          borderRadius: "var(--radius)",
          padding: "12px 16px",
          marginBottom: 20,
          fontSize: "0.85rem",
          color: "var(--red)",
        }}>
          ❌ {error}
        </div>
      )}

      {/* Action Button */}
      {file && status !== "done" && (
        <button
          className="btn btn-primary"
          style={{ width: "100%" }}
          onClick={handleSubmit}
          disabled={isBusy}
        >
          {isBusy
            ? <><span className="spinner" style={{ width: 16, height: 16 }} /> İşleniyor...</>
            : "🚀 Analiz Et"
          }
        </button>
      )}

      {status === "done" && (
        <div style={{ textAlign: "center" }}>
          <p style={{ color: "var(--green)", marginBottom: 12, fontWeight: 600 }}>
            ✅ Toplantı başarıyla analiz edildi!
          </p>
          <button className="btn btn-ghost btn-sm" onClick={handleReset}>
            + Yeni Toplantı
          </button>
        </div>
      )}
    </div>
  );
}