export default function StatusBadge({ status }) {
  const config = {
    pending:      { label: "Bekliyor",            cls: "badge-blue",   dot: "⏳" },
    transcribing: { label: "Transkribe ediliyor", cls: "badge-yellow", dot: "🎙️" },
    summarizing:  { label: "Özetleniyor",         cls: "badge-purple", dot: "🤖" },
    completed:    { label: "Tamamlandı",           cls: "badge-green",  dot: "✅" },
    failed:       { label: "Hata",                cls: "badge-red",    dot: "❌" },
  };

  const { label, cls, dot } = config[status] || config.pending;

  return (
    <span className={`badge ${cls}`}>
      {dot} {label}
    </span>
  );
}