import { useState } from "react";
import { Check, Edit3, Save, X, XCircle } from "lucide-react";

export default function RevisionTable({
  rows,
  selectedId,
  onSelectRow,
  onReviewRow,
}) {
  const [editingRowId, setEditingRowId] = useState(null);
  const [draft, setDraft] = useState({});

  const startEdit = (row) => {
    setEditingRowId(row.id);
    setDraft({
      new_value: row.new_value,
      location_on_artwork: row.location_on_artwork,
      reason_for_change: row.reason_for_change,
    });
  };

  const saveEdit = async (row) => {
    await onReviewRow(row.id, {
      review_decision: "EDITED",
      ...draft,
    });
    setEditingRowId(null);
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-xs">
        <thead className="sticky top-0 z-10 border-b border-slate-800 bg-slate-900 text-[11px] uppercase tracking-wider text-slate-400">
          <tr>
            <th className="px-3 py-2.5">#</th>
            <th className="px-3 py-2.5">Element</th>
            <th className="px-3 py-2.5">Current value on artwork</th>
            <th className="px-3 py-2.5">New value</th>
            <th className="px-3 py-2.5">Location on artwork</th>
            <th className="px-3 py-2.5">Reason for change</th>
            <th className="px-3 py-2.5">Source</th>
            <th className="px-3 py-2.5 text-right">Review</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/70">
          {rows.map((row, idx) => {
            const isSelected = selectedId === row.id;
            const isEditing = editingRowId === row.id;
            const isRejected = row.review_decision === "REJECTED";

            return (
              <tr
                key={row.id}
                onClick={() => onSelectRow(row.id)}
                className={`cursor-pointer align-top transition ${
                  isSelected
                    ? "bg-blue-500/10 ring-1 ring-inset ring-blue-500/40"
                    : "hover:bg-slate-900/70"
                } ${isRejected ? "opacity-45" : ""}`}
              >
                {/* # + Type badge */}
                <td className="px-3 py-3 font-mono text-slate-400">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-slate-800 text-[11px] font-bold text-slate-200">
                    {idx + 1}
                  </span>
                </td>

                {/* 1. Element */}
                <td className="px-3 py-3">
                  <div className="font-semibold text-white">{row.element}</div>
                  <div className="mt-1 flex flex-wrap gap-1">
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                        row.change_type === "EXPLICIT"
                          ? "bg-blue-500/15 text-blue-300"
                          : "bg-amber-500/15 text-amber-300"
                      }`}
                    >
                      {row.change_type}
                    </span>
                    {row.status === "CONFLICT" && (
                      <span className="rounded bg-red-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-red-300">
                        CONFLICT
                      </span>
                    )}
                    {row.status === "NEEDS_INPUT" && (
                      <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
                        NEEDS INPUT
                      </span>
                    )}
                  </div>
                </td>

                {/* 2. Current value */}
                <td className="max-w-[180px] px-3 py-3 text-slate-300">
                  <div className="whitespace-pre-wrap break-words">{row.current_value}</div>
                </td>

                {/* 3. New value */}
                <td
                  className="max-w-[200px] px-3 py-3 font-medium text-emerald-200"
                  onClick={(e) => isEditing && e.stopPropagation()}
                >
                  {isEditing ? (
                    <textarea
                      rows={3}
                      value={draft.new_value}
                      onChange={(e) => setDraft({ ...draft, new_value: e.target.value })}
                      className="w-full rounded border border-slate-700 bg-slate-950 p-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    />
                  ) : (
                    <div className="whitespace-pre-wrap break-words">{row.new_value}</div>
                  )}
                </td>

                {/* 4. Location */}
                <td
                  className="max-w-[150px] px-3 py-3 text-slate-300"
                  onClick={(e) => isEditing && e.stopPropagation()}
                >
                  {isEditing ? (
                    <input
                      type="text"
                      value={draft.location_on_artwork}
                      onChange={(e) =>
                        setDraft({ ...draft, location_on_artwork: e.target.value })
                      }
                      className="w-full rounded border border-slate-700 bg-slate-950 p-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    />
                  ) : (
                    row.location_on_artwork
                  )}
                </td>

                {/* 5. Reason */}
                <td
                  className="max-w-[220px] px-3 py-3 text-slate-300"
                  onClick={(e) => isEditing && e.stopPropagation()}
                >
                  {isEditing ? (
                    <textarea
                      rows={3}
                      value={draft.reason_for_change}
                      onChange={(e) =>
                        setDraft({ ...draft, reason_for_change: e.target.value })
                      }
                      className="w-full rounded border border-slate-700 bg-slate-950 p-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    />
                  ) : (
                    row.reason_for_change
                  )}
                </td>

                {/* 6. Source */}
                <td className="max-w-[190px] px-3 py-3 text-[11px] text-slate-400">
                  {row.source}
                </td>

                {/* Accept / Edit / Reject */}
                <td
                  className="px-3 py-3 text-right"
                  onClick={(e) => e.stopPropagation()}
                >
                  {isEditing ? (
                    <div className="flex justify-end gap-1">
                      <button
                        onClick={() => saveEdit(row)}
                        className="rounded bg-emerald-500 p-1.5 text-slate-950 hover:bg-emerald-400"
                        title="Save edit"
                      >
                        <Save className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => setEditingRowId(null)}
                        className="rounded bg-slate-800 p-1.5 text-slate-300 hover:bg-slate-700"
                        title="Cancel"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ) : (
                    <div className="flex flex-col items-end gap-1.5">
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => onReviewRow(row.id, { review_decision: "ACCEPTED" })}
                          className={`rounded p-1 transition ${
                            row.review_decision === "ACCEPTED"
                              ? "bg-emerald-500 text-slate-950"
                              : "bg-slate-800 text-slate-300 hover:bg-emerald-500/20 hover:text-emerald-300"
                          }`}
                          title="Accept row"
                        >
                          <Check className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => startEdit(row)}
                          className={`rounded p-1 transition ${
                            row.review_decision === "EDITED"
                              ? "bg-blue-500 text-white"
                              : "bg-slate-800 text-slate-300 hover:bg-blue-500/20 hover:text-blue-300"
                          }`}
                          title="Edit row"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => onReviewRow(row.id, { review_decision: "REJECTED" })}
                          className={`rounded p-1 transition ${
                            row.review_decision === "REJECTED"
                              ? "bg-red-500 text-white"
                              : "bg-slate-800 text-slate-300 hover:bg-red-500/20 hover:text-red-300"
                          }`}
                          title="Reject row"
                        >
                          <XCircle className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <span className="text-[10px] font-semibold uppercase text-slate-500">
                        {row.review_decision}
                      </span>
                    </div>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
