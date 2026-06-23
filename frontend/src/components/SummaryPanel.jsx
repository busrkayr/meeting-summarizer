import { summarizeApi } from "../api/client";
import { useState } from "react";

export default function SummaryPanel({ meeting }) {
  const [copying, setCopying] = useState(false);
  const [exporting, setExporting] = useState(false);

  if (!meeting?.summary) return null;

  const handleCopy = async () => {
    setCopying(true);
    await navigator.clipboard.writeText(meeting.summary);
    setTimeout(() => setCopying(false), 1500);
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await summarizeApi.exportMarkdown(meeting.id);
      const blob = new Blob([res.data.markdown], { type: "text/markdown" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${meeting.title || meeting.id}.md`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="card animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between" style={{ marginBottom: 20 }}>
        <div className="flex items-center gap-3">
          <span style={{ fontSize: "1.3rem" }}>📝</span>
          <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>Toplantı Özeti</h3>
          {meeting.meeting_type && (
            <span className="badge badge-purple" style={{ fontSize: "0.72rem" }}>
              {meeting.meeting_type}
            </span>
          )}
        </div>
        <div className="flex gap-2">
          <button className="btn btn-ghost btn-sm" onClick={handleCopy}>
            {copying ? "✅ Kopyalandı" : "📋 Kopyala"}
          </button>
          <button
            className="btn btn-ghost btn-sm"
            onClick={handleExport}
            disabled={exporting}
          >
            {exporting ? "..." : "⬇️ .md"}
          </button>
        </div>
      </div>

      {/* Summary Text */}
      <p style={{
        color: "var(--text-2)",
        lineHeight: 1.8,
        fontSize: "0.92rem",
        background: "var(--bg)",
        padding: "16px",
        borderRadius: "var(--radius)",
        border: "1px solid var(--border)",
      }}>
        {meeting.summary}
      </p>

      {/* Stats Row */}
      <div style={{
        display: "flex",
        gap: 24,
        marginTop: 16,
        paddingTop: 16,
        borderTop: "1px solid var(--border)",
        flexWrap: "wrap",
      }}>
        {[
          { label: "Kelime", value: meeting.word_count?.toLocaleString() || "—" },
          { label: "Süre", value: meeting.audio_duration_seconds
            ? formatDuration(meeting.audio_duration_seconds) : "—" },
          { label: "Dil", value: meeting.transcript_language?.toUpperCase() || "—" },
          { label: "Aksiyon", value: meeting.action_items?.length || 0 },
          { label: "Karar", value: meeting.decisions?.length || 0 },
        ].map(({ label, value }) => (
          <div key={label}>
            <p style={{ fontSize: "0.72rem", color: "var(--text-3)", marginBottom: 2 }}>
              {label}
            </p>
            <p style={{ fontSize: "0.95rem", fontWeight: 700, color: "var(--accent-2)" }}>
              {value}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

function formatDuration(seconds) {
  const s = Math.floor(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (h > 0) return `${h}s ${m}d`;
  if (m > 0) return `${m}d ${sec}sn`;
  return `${sec}sn`;
}