import { useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, HelpCircle, Send, ShieldAlert } from "lucide-react";

export default function QuestionsPanel({
  questions,
  deterministicFindings = [],
  hiddenLayers = [],
  onAnswerQuestion,
  answeringId,
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [customDrafts, setCustomDrafts] = useState({});

  const openQuestions = questions.filter((q) => q.status === "OPEN");

  if (!questions.length && !deterministicFindings.length && !hiddenLayers.length) {
    return null;
  }

  return (
    <div className="border-b border-slate-800 bg-slate-900/60">
      {/* Header bar */}
      <button
        onClick={() => setCollapsed((c) => !c)}
        className="flex w-full items-center justify-between px-4 py-2.5 text-left transition hover:bg-slate-800/40"
      >
        <div className="flex flex-wrap items-center gap-2">
          {openQuestions.length > 0 ? (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-semibold text-amber-300 ring-1 ring-amber-500/30">
              <AlertTriangle className="h-3.5 w-3.5" />
              {openQuestions.length} Conflict / Missing-Info Question{openQuestions.length > 1 ? "s" : ""}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-500/30">
              <CheckCircle2 className="h-3.5 w-3.5" />
              All Follow-Up Questions Resolved
            </span>
          )}

          {hiddenLayers.length > 0 && (
            <span
              className="inline-flex items-center gap-1 rounded-full bg-cyan-500/10 px-2 py-0.5 text-[11px] text-cyan-300 ring-1 ring-cyan-500/25"
              title={hiddenLayers.join("\n")}
            >
              <ShieldAlert className="h-3 w-3" />
              {hiddenLayers.length} hidden PDF layer filtered
            </span>
          )}
        </div>
        {collapsed ? (
          <ChevronDown className="h-4 w-4 text-slate-400" />
        ) : (
          <ChevronUp className="h-4 w-4 text-slate-400" />
        )}
      </button>

      {!collapsed && (
        <div className="max-h-72 space-y-2.5 overflow-y-auto px-4 pb-3">
          {questions.map((q) => {
            const isOpen = q.status === "OPEN";
            const isConflict = q.question_type === "CONFLICT";
            const isBusy = answeringId === q.id;
            const draft = customDrafts[q.id] || "";

            return (
              <div
                key={q.id}
                className={`rounded-xl border p-3 text-xs transition ${
                  !isOpen
                    ? "border-emerald-500/25 bg-emerald-500/5"
                    : isConflict
                    ? "border-red-500/40 bg-red-500/10"
                    : "border-amber-500/40 bg-amber-500/10"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-start gap-2">
                    {isOpen ? (
                      isConflict ? (
                        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
                      ) : (
                        <HelpCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                      )
                    ) : (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                    )}
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-semibold text-white">{q.title}</span>
                        <span className="rounded bg-slate-950/60 px-1.5 py-0.5 text-[10px] uppercase text-slate-300">
                          {q.question_type}
                        </span>
                        {q.related_row_ids.length > 0 && (
                          <span className="text-[10px] text-slate-400">
                            Updates {q.related_row_ids.join(", ")}
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-slate-300">{q.explanation}</p>
                    </div>
                  </div>
                </div>

                {isOpen ? (
                  <div className="mt-2.5 space-y-2 pl-6">
                    {q.quick_options.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {q.quick_options.map((opt) => (
                          <button
                            key={opt}
                            disabled={isBusy}
                            onClick={() => onAnswerQuestion(q.id, opt)}
                            className="rounded-lg border border-slate-700 bg-slate-900/90 px-2.5 py-1 text-[11px] font-medium text-slate-100 transition hover:border-emerald-500/60 hover:bg-slate-800 disabled:opacity-50"
                          >
                            {isBusy ? "Updating..." : opt}
                          </button>
                        ))}
                      </div>
                    )}

                    <div className="flex gap-1.5">
                      <input
                        type="text"
                        value={draft}
                        disabled={isBusy}
                        onChange={(e) =>
                          setCustomDrafts((prev) => ({ ...prev, [q.id]: e.target.value }))
                        }
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && draft.trim()) {
                            onAnswerQuestion(q.id, draft.trim());
                          }
                        }}
                        placeholder="Or type exact brand-manager decision..."
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950/80 px-2.5 py-1 text-[11px] text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none"
                      />
                      <button
                        disabled={isBusy || !draft.trim()}
                        onClick={() => onAnswerQuestion(q.id, draft.trim())}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-40"
                      >
                        <Send className="h-3 w-3" />
                        Apply
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="mt-1.5 pl-6 text-[11px] text-emerald-300">
                    <strong>Decision applied:</strong> {q.user_answer}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
