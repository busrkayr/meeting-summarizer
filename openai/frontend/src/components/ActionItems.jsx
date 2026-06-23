import { useState } from "react";

const PRIORITY_CONFIG = {
  high:   { label: "Yüksek", cls: "badge-red",    icon: "🔴" },
  medium: { label: "Orta",   cls: "badge-yellow", icon: "🟡" },
  low:    { label: "Düşük",  cls: "badge-green",  icon: "🟢" },
};

export default function ActionItems({ items = [], decisions = [] }) {
  const [checked, setChecked] = useState({});
  const [filter, setFilter] = useState("all");

  if (!items.length && !decisions.length) return null;

  const toggleCheck = (id) =>
    setChecked((prev) => ({ ...prev, [id]: !prev[id] }));

  const filtered = filter === "all"
    ? items
    : items.filter((i) => i.priority === filter);

  const completedCount = Object.values(checked).filter(Boolean).length;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {/* Action Items */}
      {items.length > 0 && (
        <div className="card animate-fade-in">
          {/* Header */}
          <div className="flex items-center justify-between" style={{ marginBottom: 16 }}>
            <div className="flex items-center gap-3">
              <span style={{ fontSize: "1.2rem" }}>✅</span>
              <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>
                Aksiyon Maddeleri
              </h3>
              <span className="badge badge-purple">
                {completedCount}/{items.length}
              </span>
            </div>

            {/* Filter */}
            <div className="flex gap-2">
              {["all", "high", "medium", "low"].map((f) => (
                <button
                  key={f}
                  className={`btn btn-sm ${filter === f ? "btn-primary" : "btn-ghost"}`}
                  onClick={() => setFilter(f)}
                  style={{ padding: "4px 10px", fontSize: "0.75rem" }}
                >
                  {f === "all" ? "Tümü" : PRIORITY_CONFIG[f].label}
                </button>
              ))}
            </div>
          </div>

          {/* Progress */}
          {items.length > 0 && (
            <div style={{ marginBottom: 16 }}>
              <div className="progress-track">
                <div
                  className="progress-fill"
                  style={{
                    width: `${(completedCount / items.length) * 100}%`,
                    background: "linear-gradient(90deg, var(--green), #10b981)",
                  }}
                />
              </div>
            </div>
          )}

          {/* Items */}
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {filtered.map((item) => {
              const done = checked[item.id];
              const pConf = PRIORITY_CONFIG[item.priority] || PRIORITY_CONFIG.medium;

              return (
                <div
                  key={item.id}
                  onClick={() => toggleCheck(item.id)}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: 12,
                    padding: "12px 14px",
                    borderRadius: "var(--radius)",
                    background: done ? "var(--green-dim)" : "var(--bg-3)",
                    border: `1px solid ${done ? "var(--green)" : "var(--border)"}`,
                    cursor: "pointer",
                    transition: "all 0.18s",
                    opacity: done ? 0.7 : 1,
                  }}
                >
                  {/* Checkbox */}
                  <div style={{
                    width: 18, height: 18,
                    borderRadius: 5,
                    border: `2px solid ${done ? "var(--green)" : "var(--border-2)"}`,
                    background: done ? "var(--green)" : "transparent",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    flexShrink: 0,
                    marginTop: 2,
                    transition: "all 0.18s",
                  }}>
                    {done && <span style={{ fontSize: "0.6rem", color: "#000" }}>✓</span>}
                  </div>

                  {/* Content */}
                  <div style={{ flex: 1 }}>
                    <p style={{
                      fontSize: "0.88rem",
                      textDecoration: done ? "line-through" : "none",
                      color: done ? "var(--text-3)" : "var(--text)",
                      marginBottom: 5,
                    }}>
                      {item.task}
                    </p>
                    <div className="flex gap-2" style={{ flexWrap: "wrap" }}>
                      <span className={`badge ${pConf.cls}`} style={{ fontSize: "0.7rem" }}>
                        {pConf.icon} {pConf.label}
                      </span>
                      {item.assignee && (
                        <span className="badge badge-blue" style={{ fontSize: "0.7rem" }}>
                          👤 {item.assignee}
                        </span>
                      )}
                      {item.due_date && (
                        <span className="badge badge-purple" style={{ fontSize: "0.7rem" }}>
                          📅 {item.due_date}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Decisions */}
      {decisions.length > 0 && (
        <div className="card animate-fade-in">
          <div className="flex items-center gap-3" style={{ marginBottom: 16 }}>
            <span style={{ fontSize: "1.2rem" }}>🏛️</span>
            <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>Alınan Kararlar</h3>
            <span className="badge badge-blue">{decisions.length}</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {decisions.map((d) => (
              <div key={d.id} style={{
                padding: "12px 14px",
                borderRadius: "var(--radius)",
                background: "var(--bg-3)",
                border: "1px solid var(--border)",
                borderLeft: "3px solid var(--accent)",
              }}>
                <p style={{ fontSize: "0.88rem", marginBottom: d.made_by ? 6 : 0 }}>
                  {d.decision}
                </p>
                {d.made_by && (
                  <p style={{ fontSize: "0.75rem", color: "var(--text-3)" }}>
                    — {d.made_by}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}