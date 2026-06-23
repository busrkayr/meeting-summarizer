import { useMeetingList } from "../hooks/useMeeting";
import StatusBadge from "./StatusBadge";

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("tr-TR", {
    day: "2-digit", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function formatDuration(seconds) {
  if (!seconds) return null;
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return m > 0 ? `${m}d ${s}sn` : `${s}sn`;
}

export default function MeetingHistory({ onSelect }) {
  const { meetings, loading, error, refetch, deleteMeeting } = useMeetingList();

  if (loading) {
    return (
      <div className="card">
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {[1, 2, 3].map((i) => (
            <div key={i} className="skeleton" style={{ height: 72, borderRadius: "var(--radius)" }} />
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card">
        <p style={{ color: "var(--red)", fontSize: "0.88rem" }}>
          ❌ {error}
        </p>
        <button className="btn btn-ghost btn-sm" onClick={refetch} style={{ marginTop: 10 }}>
          Tekrar Dene
        </button>
      </div>
    );
  }

  if (!meetings.length) {
    return (
      <div className="card">
        <div className="empty-state">
          <div className="empty-state__icon">🎙️</div>
          <p className="empty-state__title">Henüz toplantı yok</p>
          <p className="empty-state__desc">
            İlk toplantınızı yükleyin ve analiz edin
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="flex items-center justify-between" style={{ marginBottom: 16 }}>
        <div className="flex items-center gap-3">
          <span style={{ fontSize: "1.1rem" }}>📋</span>
          <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>Geçmiş Toplantılar</h3>
          <span className="badge badge-purple">{meetings.length}</span>
        </div>
        <button className="btn btn-ghost btn-sm" onClick={refetch}>
          🔄
        </button>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {meetings.map((m) => (
          <div
            key={m.id}
            onClick={() => onSelect?.(m.id)}
            style={{
              padding: "12px 14px",
              borderRadius: "var(--radius)",
              background: "var(--bg-3)",
              border: "1px solid var(--border)",
              cursor: "pointer",
              transition: "all 0.18s",
              display: "flex",
              alignItems: "center",
              gap: 12,
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.borderColor = "var(--accent)";
              e.currentTarget.style.background = "var(--bg-4)";
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.borderColor = "var(--border)";
              e.currentTarget.style.background = "var(--bg-3)";
            }}
          >
            {/* Icon */}
            <div style={{
              width: 36, height: 36,
              borderRadius: 8,
              background: "var(--accent-glow)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: "1rem", flexShrink: 0,
            }}>
              🎙️
            </div>

            {/* Info */}
            <div style={{ flex: 1, minWidth: 0 }}>
              <p style={{
                fontSize: "0.88rem",
                fontWeight: 600,
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
                marginBottom: 4,
              }}>
                {m.title}
              </p>
              <div className="flex gap-2 items-center" style={{ flexWrap: "wrap" }}>
                <StatusBadge status={m.status} />
                {m.meeting_type && (
                  <span style={{ fontSize: "0.72rem", color: "var(--text-3)" }}>
                    {m.meeting_type}
                  </span>
                )}
                {m.audio_duration_seconds && (
                  <span style={{ fontSize: "0.72rem", color: "var(--text-3)" }}>
                    ⏱ {formatDuration(m.audio_duration_seconds)}
                  </span>
                )}
              </div>
            </div>

            {/* Date + Delete */}
            <div style={{ textAlign: "right", flexShrink: 0 }}>
              <p style={{ fontSize: "0.72rem", color: "var(--text-3)", marginBottom: 6 }}>
                {formatDate(m.created_at)}
              </p>
              <button
                className="btn btn-danger btn-sm"
                style={{ padding: "2px 8px", fontSize: "0.7rem" }}
                onClick={(e) => {
                  e.stopPropagation();
                  if (confirm("Bu toplantıyı silmek istiyor musunuz?")) {
                    deleteMeeting(m.id);
                  }
                }}
              >
                Sil
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}