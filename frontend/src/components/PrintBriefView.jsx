export default function PrintBriefView({ session }) {
  if (!session) return null;
  const activeRows = session.rows.filter((r) => r.review_decision !== "REJECTED");

  return (
    <div className="print-only p-6 text-slate-900">
      <h1 className="text-xl font-bold">
        Packaging Artwork Revision Brief — {session.artwork.artwork_filename}
      </h1>
      <p className="mt-1 text-xs text-slate-600">
        Session: {session.session_id} · Generated: {session.created_at} · Active Changes:{" "}
        {activeRows.length}
      </p>

      <h2 className="mt-5 text-sm font-bold uppercase tracking-wider text-slate-700">
        1. Approved &amp; Active Artwork Changes
      </h2>
      <table className="mt-2 w-full border-collapse border border-slate-300 text-left text-[11px]">
        <thead>
          <tr className="bg-slate-100">
            <th className="border border-slate-300 p-1.5">Element</th>
            <th className="border border-slate-300 p-1.5">Current Value</th>
            <th className="border border-slate-300 p-1.5">New Value</th>
            <th className="border border-slate-300 p-1.5">Location</th>
            <th className="border border-slate-300 p-1.5">Reason</th>
            <th className="border border-slate-300 p-1.5">Source</th>
          </tr>
        </thead>
        <tbody>
          {activeRows.map((r) => (
            <tr key={r.id}>
              <td className="border border-slate-300 p-1.5 font-semibold">{r.element}</td>
              <td className="border border-slate-300 p-1.5">{r.current_value}</td>
              <td className="border border-slate-300 p-1.5 font-semibold">{r.new_value}</td>
              <td className="border border-slate-300 p-1.5">{r.location_on_artwork}</td>
              <td className="border border-slate-300 p-1.5">{r.reason_for_change}</td>
              <td className="border border-slate-300 p-1.5">{r.source}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="mt-5 break-inside-avoid">
        <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">
          2. Elements the Designer MUST NOT Change ({session.locked_elements.length})
        </h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-xs">
          {session.locked_elements.map((l) => (
            <li key={l.id} className="break-inside-avoid">
              <strong>{l.element}</strong> ({l.panel}): {l.reason_locked}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
