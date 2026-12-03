import { Lock } from "lucide-react";

export default function LockedList({ lockedElements, selectedId, onSelectLock }) {
  return (
    <div className="space-y-2 p-4">
      <div className="mb-3 rounded-xl border border-emerald-500/25 bg-emerald-500/5 px-3.5 py-2.5 text-xs text-emerald-200">
        <strong>Agency Guardrail:</strong> The elements below are unaffected by the product change
        email and must remain <strong>unchanged</strong> in the final artwork. Click any item to
        locate it on the carton.
      </div>

      <div className="grid gap-2 sm:grid-cols-2">
        {lockedElements.map((lock) => {
          const isSelected = selectedId === lock.id;
          return (
            <button
              key={lock.id}
              onClick={() => onSelectLock(lock.id)}
              className={`flex flex-col items-start rounded-xl border p-3 text-left text-xs transition ${
                isSelected
                  ? "border-emerald-400 bg-emerald-500/15"
                  : "border-slate-800 bg-slate-900/70 hover:border-slate-700"
              }`}
            >
              <div className="flex w-full items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-semibold text-white">
                  <Lock className="h-3.5 w-3.5 text-emerald-400" />
                  {lock.element}
                </span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                  {lock.panel}
                </span>
              </div>
              <p className="mt-1.5 text-[11px] text-slate-400">{lock.reason_locked}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
