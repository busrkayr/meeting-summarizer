import { useState } from "react";

export default function TranscriptView({ transcript, language }) {
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);

  if (!transcript) return null;

  const preview = transcript.slice(0, 400);
  const isLong = transcript.length > 400;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(transcript);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="card animate-fade-in">
      <div className="flex items-center justify-between" style={{ marginBottom: 16 }}>
        <div className="flex items-center gap-3">
          <span style={{ fontSize: "1.2rem" }}>🎙️</span>
          <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>Transkript</h3>
          {language && (
            <span className="badge badge-blue" style={{ fontSize: "0.72rem" }}>
              {language.toUpperCase()}
            </span>
          )}
        </div>
        <button className="btn btn-ghost btn-sm" onClick={handleCopy}>
          {copied ? "✅ Kopyalandı" : "📋 Kopyala"}
        </button>
      </div>

      <div className="transcript-text" style={{
        maxHeight: expanded ? "none" : "200px",
        overflow: expanded ? "auto" : "hidden",
        position: "relative",
      }}>
        {expanded ? transcript : preview}
        {!expanded && isLong && (
          <div style={{
            position: "absolute",
            bottom: 0, left: 0, right: 0,
            height: 60,
            background: "linear-gradient(transparent, var(--bg))",
          }} />
        )}
      </div>

      {isLong && (
        <button
          className="btn btn-ghost btn-sm"
          onClick={() => setExpanded((p) => !p)}
          style={{ marginTop: 12, width: "100%" }}
        >
          {expanded ? "▲ Daralt" : "▼ Tamamını Göster"}
        </button>
      )}
    </div>
  );
}