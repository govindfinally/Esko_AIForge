import {
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Layers,
  MessageSquare,
  Printer,
  RefreshCw,
  Sparkles,
  Upload,
} from "lucide-react";
import { getExportUrl } from "../api/client";

export default function TopBar({
  session,
  loading,
  onLoadSample,
  onOpenUpload,
  onToggleChat,
  chatOpen,
}) {
  const stats = session?.summary_stats || {};
  const total = stats.total_rows || 0;
  const reviewed = (stats.accepted_count || 0) + (stats.edited_count || 0) + (stats.rejected_count || 0);
  const openQs = stats.open_questions || 0;

  return (
    <header className="no-print flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 bg-slate-900/95 px-4 py-2.5 backdrop-blur">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-emerald-500 to-cyan-500 text-slate-950 shadow-sm">
          <Layers className="h-5 w-5" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-sm font-bold tracking-tight text-white">EskoForge</h1>
            <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300 ring-1 ring-emerald-500/30">
              Revision Brief Studio
            </span>
          </div>
          <p className="text-xs text-slate-400">
            {session
              ? `${session.artwork.artwork_filename} · ${session.artwork.panels.length} panels mapped`
              : "AI Artwork Change Request → Agency Revision Brief"}
          </p>
        </div>
      </div>

      {/* Live Progress & Actions */}
      <div className="flex flex-wrap items-center gap-2">
        {session && (
          <div className="mr-2 hidden items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-1.5 text-xs md:flex">
            <span className="flex items-center gap-1.5 text-slate-300">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <strong>{reviewed}</strong>/{total} reviewed
            </span>
            <span className="h-3.5 w-px bg-slate-800" />
            <span className={openQs > 0 ? "font-medium text-amber-300" : "text-emerald-300"}>
              {openQs > 0 ? `${openQs} open question${openQs > 1 ? "s" : ""}` : "All Q&As resolved"}
            </span>
          </div>
        )}

        <button
          onClick={() => onLoadSample(false)}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
          title="Load Esko Berry Crunch 480g Sample"
        >
          <Sparkles className="h-3.5 w-3.5" />
          Load Sample
        </button>

        {session?.session_id === "sample-berry-crunch" && (
          <button
            onClick={() => onLoadSample(true)}
            disabled={loading}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-50"
            title="Force fresh live Gemini run (bypass cache)"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Re-run Live
          </button>
        )}

        <button
          onClick={onOpenUpload}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs font-medium text-slate-100 transition hover:bg-slate-700 disabled:opacity-50"
        >
          <Upload className="h-3.5 w-3.5" />
          New Brief
        </button>

        {session && (
          <>
            <button
              onClick={onToggleChat}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                chatOpen
                  ? "border-cyan-500/60 bg-cyan-500/15 text-cyan-200"
                  : "border-slate-700 bg-slate-800/80 text-slate-200 hover:bg-slate-700"
              }`}
            >
              <MessageSquare className="h-3.5 w-3.5" />
              Ask AI
            </button>

            <div className="flex items-center overflow-hidden rounded-lg border border-slate-700 bg-slate-800/80">
              <button
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-slate-100 transition hover:bg-slate-700"
                title="Print / Save Agency PDF"
              >
                <Printer className="h-3.5 w-3.5" />
                PDF
              </button>
              <span className="h-4 w-px bg-slate-700" />
              <a
                href={getExportUrl(session.session_id, "markdown")}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
                title="Download Markdown Brief"
              >
                <Download className="h-3.5 w-3.5" />
                MD
              </a>
              <span className="h-4 w-px bg-slate-700" />
              <a
                href={getExportUrl(session.session_id, "csv")}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
                title="Download CSV Table"
              >
                <FileSpreadsheet className="h-3.5 w-3.5" />
                CSV
              </a>
            </div>
          </>
        )}
      </div>
    </header>
  );
}
