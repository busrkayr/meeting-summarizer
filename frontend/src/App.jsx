import { useState, useCallback } from "react";
import UploadPanel from "./components/UploadPanel";
import SummaryPanel from "./components/SummaryPanel";
import ActionItems from "./components/ActionItems";
import TranscriptView from "./components/TranscriptView";
import MeetingHistory from "./components/MeetingHistory";
import StatusBadge from "./components/StatusBadge";
import { useMeeting } from "./hooks/useMeeting";

// ─── Header ───────────────────────────────────────────────────────────────────

function Header() {
  return (
    <header style={{
      borderBottom: "1px solid var(--border)",
      background: "rgba(10,10,15,0.85)",
      backdropFilter: "blur(12px)",
      position: "sticky",
      top: 0,
      zIndex: 100,
    }}>
      <div className="container" style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        height: 60,
      }}>
        <div className="flex items-center gap-3">
          <div style={{
            width: 32, height: 32,
            borderRadius: 8,
            background: "var(--accent)",
            display: "flex", alignItems: "center",
            justifyContent: "center",
            fontSize: "1rem",
            boxShadow: "var(--glow)",
          }}>🎙️</div>
          <span style={{
            fontWeight: 800,
            fontSize: "1.05rem",
            letterSpacing: "-0.02em",
          }}>
            Meeting<span style={{ color: "var(--accent)" }}>AI</span>
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span style={{
            fontSize: "0.75rem",
            color: "var(--text-3)",
            fontFamily: "var(--font-mono)",
          }}>
            Whisper + LLM
          </span>
          <span className="badge badge-green" style={{ fontSize: "0.7rem" }}>
            v1.0
          </span>
        </div>
      </div>
    </header>
  );
}

// ─── Meeting Detail View ──────────────────────────────────────────────────────

function MeetingDetail({ meetingId, onBack }) {
  const { meeting, loading, error, exportMarkdown } = useMeeting(meetingId);

  if (loading) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="skeleton"
            style={{ height: 120, borderRadius: "var(--radius-lg)" }}
          />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="card">
        <p style={{ color: "var(--red)" }}>❌ {error}</p>
        <button className="btn btn-ghost btn-sm" onClick={onBack} style={{ marginTop: 12 }}>
          ← Geri
        </button>
      </div>
    );
  }

  if (!meeting) return null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {/* Detail Header */}
      <div className="card" style={{ padding: "16px 20px" }}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              className="btn btn-ghost btn-sm"
              onClick={onBack}
              style={{ padding: "6px 12px" }}
            >
              ← Geri
            </button>
            <div>
              <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: 4 }}>
                {meeting.title}
              </h2>
              <div className="flex gap-2 items-center">
                <StatusBadge status={meeting.status} />
                {meeting.meeting_type && (
                  <span style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>
                    {meeting.meeting_type}
                  </span>
                )}
              </div>
            </div>
          </div>

          <button
            className="btn btn-ghost btn-sm"
            onClick={exportMarkdown}
          >
            ⬇️ Markdown
          </button>
        </div>
      </div>

      {/* Key Points */}
      {meeting.key_points?.length > 0 && (
        <div className="card animate-fade-in">
          <div className="flex items-center gap-3" style={{ marginBottom: 14 }}>
            <span style={{ fontSize: "1.2rem" }}>🔑</span>
            <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>Ana Noktalar</h3>
            <span className="badge badge-yellow">{meeting.key_points.length}</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {meeting.key_points.map((kp) => (
              <div key={kp.id} style={{
                display: "flex",
                alignItems: "flex-start",
                gap: 10,
                padding: "10px 14px",
                borderRadius: "var(--radius)",
                background: "var(--bg-3)",
                border: "1px solid var(--border)",
              }}>
                <span style={{
                  width: 22, height: 22,
                  borderRadius: "50%",
                  background: "var(--accent-glow)",
                  color: "var(--accent-2)",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  fontSize: "0.7rem", fontWeight: 700,
                  flexShrink: 0, marginTop: 1,
                }}>
                  {kp.id}
                </span>
                <div style={{ flex: 1 }}>
                  <p style={{ fontSize: "0.88rem" }}>{kp.point}</p>
                  {kp.category && (
                    <span style={{
                      fontSize: "0.72rem",
                      color: "var(--text-3)",
                      marginTop: 4,
                      display: "block",
                    }}>
                      #{kp.category}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Participants */}
      {meeting.participants?.length > 0 && (
        <div className="card animate-fade-in">
          <div className="flex items-center gap-3" style={{ marginBottom: 14 }}>
            <span style={{ fontSize: "1.2rem" }}>👥</span>
            <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>Katılımcılar</h3>
            <span className="badge badge-blue">{meeting.participants.length}</span>
          </div>
          <div style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 8,
          }}>
            {meeting.participants.map((p, i) => (
              <div key={i} style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "8px 14px",
                borderRadius: 999,
                background: "var(--bg-3)",
                border: "1px solid var(--border)",
              }}>
                <div style={{
                  width: 28, height: 28,
                  borderRadius: "50%",
                  background: `hsl(${(i * 67) % 360}, 60%, 40%)`,
                  display: "flex", alignItems: "center",
                  justifyContent: "center",
                  fontSize: "0.75rem", fontWeight: 700,
                  color: "#fff",
                }}>
                  {p.name.charAt(0).toUpperCase()}
                </div>
                <div>
                  <p style={{ fontSize: "0.82rem", fontWeight: 600 }}>{p.name}</p>
                  {p.role && (
                    <p style={{ fontSize: "0.7rem", color: "var(--text-3)" }}>
                      {p.role}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <SummaryPanel meeting={meeting} />

      <ActionItems
        items={meeting.action_items || []}
        decisions={meeting.decisions || []}
      />

      <TranscriptView
        transcript={meeting.transcript}
        language={meeting.transcript_language}
      />
    </div>
  );
}

// ─── App ──────────────────────────────────────────────────────────────────────

export default function App() {
  const [view, setView] = useState("home");       // home | result | detail
  const [activeMeeting, setActiveMeeting] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const handleUploadComplete = useCallback((meeting) => {
    setActiveMeeting(meeting);
    setView("result");
    setRefreshKey((k) => k + 1);
  }, []);

  const handleSelectMeeting = useCallback((id) => {
    setActiveMeeting({ id });
    setView("detail");
  }, []);

  const handleBack = useCallback(() => {
    setView("home");
    setActiveMeeting(null);
  }, []);

  return (
    <div style={{ minHeight: "100vh" }}>
      <Header />

      {/* Hero */}
      {view === "home" && (
        <div style={{
          textAlign: "center",
          padding: "56px 24px 40px",
          position: "relative",
        }}>
          {/* Glow orb */}
          <div style={{
            position: "absolute",
            top: 0, left: "50%",
            transform: "translateX(-50%)",
            width: 400, height: 200,
            background: "radial-gradient(ellipse, var(--accent-glow) 0%, transparent 70%)",
            pointerEvents: "none",
          }} />

          <h1 style={{
            fontSize: "clamp(1.8rem, 4vw, 2.8rem)",
            fontWeight: 800,
            letterSpacing: "-0.03em",
            marginBottom: 14,
            lineHeight: 1.15,
          }}>
            Toplantılarınızı<br />
            <span style={{
              background: "linear-gradient(135deg, var(--accent), var(--accent-2))",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}>
              AI ile Analiz Edin
            </span>
          </h1>
          <p style={{
            color: "var(--text-2)",
            fontSize: "1rem",
            maxWidth: 480,
            margin: "0 auto",
            lineHeight: 1.7,
          }}>
            Ses dosyasını yükleyin — Whisper transkribe etsin,
            LLM özet ve aksiyon maddeleri çıkarsın.
          </p>
        </div>
      )}

      {/* Main Content */}
      <main className="container" style={{ paddingBottom: 64 }}>

        {/* HOME */}
        {view === "home" && (
          <div style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: 24,
            alignItems: "start",
          }}
          className="responsive-grid"
          >
            {/* Upload */}
            <div>
              <UploadPanel onComplete={handleUploadComplete} />
            </div>

            {/* History */}
            <div>
              <MeetingHistory
                key={refreshKey}
                onSelect={handleSelectMeeting}
              />
            </div>
          </div>
        )}

        {/* RESULT — hemen yüklenen toplantı */}
        {view === "result" && activeMeeting && (
          <div>
            <div style={{ marginBottom: 20 }}>
              <button
                className="btn btn-ghost btn-sm"
                onClick={handleBack}
              >
                ← Ana Sayfa
              </button>
            </div>
            <MeetingDetail
              meetingId={activeMeeting.id}
              onBack={handleBack}
            />
          </div>
        )}

        {/* DETAIL — geçmişten seçilen toplantı */}
        {view === "detail" && activeMeeting && (
          <MeetingDetail
            meetingId={activeMeeting.id}
            onBack={handleBack}
          />
        )}
      </main>

      {/* Responsive grid style */}
      <style>{`
        @media (max-width: 768px) {
          .responsive-grid {
            grid-template-columns: 1fr !important;
          }
        }
      `}</style>
    </div>
  );
}