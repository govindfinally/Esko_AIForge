import { useState } from "react";
import { AlertCircle, Layers, Lock, Sparkles, Table2, Upload } from "lucide-react";
import {
  analyzeCustomSessionStream,
  answerQuestion,
  loadSampleSessionStream,
  reviewRow,
  sendFollowUpChat,
} from "./api/client";
import TopBar from "./components/TopBar";
import UploadModal from "./components/UploadModal";
import CartonCanvas from "./components/CartonCanvas";
import QuestionsPanel from "./components/QuestionsPanel";
import RevisionTable from "./components/RevisionTable";
import LockedList from "./components/LockedList";
import ChatDrawer from "./components/ChatDrawer";
import PrintBriefView from "./components/PrintBriefView";

export default function App() {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState("");
  const [uploadOpen, setUploadOpen] = useState(false);
  const [activeTab, setActiveTab] = useState("brief"); // "brief" | "locked"
  const [selectedId, setSelectedId] = useState(null);
  const [answeringId, setAnsweringId] = useState(null);
  const [chatOpen, setChatOpen] = useState(false);

  const handleLoadSample = async (fresh = false) => {
    setLoading(true);
    setError("");
    setProgress({ step: 1, total: 4, message: "Starting Berry Crunch sample analysis..." });
    try {
      const data = await loadSampleSessionStream(fresh, (p) => setProgress(p));
      setSession(data);
      setSelectedId(data.rows?.[0]?.id || null);
      setActiveTab("brief");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setProgress(null);
    }
  };

  const handleCustomAnalyze = async (payload) => {
    setUploadOpen(false);
    setLoading(true);
    setError("");
    setProgress({ step: 1, total: 4, message: "Uploading artwork & starting pipeline..." });
    try {
      const data = await analyzeCustomSessionStream(payload, (p) => setProgress(p));
      setSession(data);
      setSelectedId(data.rows?.[0]?.id || null);
      setActiveTab("brief");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setProgress(null);
    }
  };

  const handleAnswerQuestion = async (questionId, answer) => {
    if (!session) return;
    setAnsweringId(questionId);
    setError("");
    try {
      const updated = await answerQuestion(session.session_id, questionId, answer);
      setSession(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setAnsweringId(null);
    }
  };

  const handleReviewRow = async (rowId, payload) => {
    if (!session) return;
    setError("");
    try {
      const updatedRow = await reviewRow(session.session_id, rowId, payload);
      setSession((prev) => {
        if (!prev) return prev;
        const rows = prev.rows.map((r) => (r.id === rowId ? updatedRow : r));
        return {
          ...prev,
          rows,
          summary_stats: {
            ...prev.summary_stats,
            accepted_count: rows.filter((r) => r.review_decision === "ACCEPTED").length,
            edited_count: rows.filter((r) => r.review_decision === "EDITED").length,
            rejected_count: rows.filter((r) => r.review_decision === "REJECTED").length,
          },
        };
      });
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="print-root flex h-screen flex-col overflow-hidden bg-slate-950 text-slate-100">
      <TopBar
        session={session}
        loading={loading}
        onLoadSample={handleLoadSample}
        onOpenUpload={() => setUploadOpen(true)}
        onToggleChat={() => setChatOpen((o) => !o)}
        chatOpen={chatOpen}
      />

      {/* Error Banner */}
      {error && (
        <div className="no-print flex items-center justify-between border-b border-red-500/40 bg-red-500/10 px-4 py-2 text-xs text-red-200">
          <span className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-red-400" />
            {error}
          </span>
          <button onClick={() => setError("")} className="underline">
            Dismiss
          </button>
        </div>
      )}

      {/* Streaming Progress Overlay */}
      {loading && progress && (
        <div className="no-print border-b border-slate-800 bg-slate-900/90 px-4 py-3">
          <div className="mx-auto flex max-w-3xl items-center justify-between gap-4 text-xs">
            <span className="font-medium text-emerald-300">
              Step {progress.step}/{progress.total}: {progress.message}
            </span>
            <div className="h-2 w-48 overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full bg-gradient-to-r from-emerald-500 to-cyan-400 transition-all duration-300"
                style={{ width: `${(progress.step / progress.total) * 100}%` }}
              />
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      {!session ? (
        <main className="no-print flex flex-1 items-center justify-center p-6">
          <div className="max-w-xl rounded-2xl border border-slate-800 bg-slate-900/70 p-8 text-center shadow-2xl">
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30">
              <Layers className="h-6 w-6" />
            </div>
            <h2 className="text-xl font-bold text-white">
              Turn Messy Change Emails into Agency-Ready Revision Briefs
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Upload any packaging carton PDF + product-team email (plus optional Excel Content
              Sheet). EskoForge maps exact bounding boxes, uncovers cascading domino impacts, flags
              conflicts, and generates a human-reviewed Revision Brief.
            </p>
            <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
              <button
                onClick={() => handleLoadSample(false)}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4" />
                Load Berry Crunch Sample
              </button>
              <button
                onClick={() => setUploadOpen(true)}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-5 py-2.5 text-sm font-medium text-slate-100 transition hover:bg-slate-700 disabled:opacity-50"
              >
                <Upload className="h-4 w-4" />
                Upload Custom Artwork
              </button>
            </div>
          </div>
        </main>
      ) : (
        <main className="no-print grid flex-1 grid-cols-1 overflow-hidden lg:grid-cols-12">
          {/* Left Pane: Interactive Carton Dieline */}
          <section className="h-[42vh] border-b border-slate-800 lg:col-span-5 lg:h-full lg:border-b-0 lg:border-r">
            <CartonCanvas
              session={session}
              selectedId={selectedId}
              onSelectRow={(id) => {
                setSelectedId(id);
                setActiveTab("brief");
              }}
              onSelectLock={(id) => {
                setSelectedId(id);
                setActiveTab("locked");
              }}
            />
          </section>

          {/* Right Pane: Questions + Live 6-Col Revision Brief + Do Not Change */}
          <section className="flex h-full flex-col overflow-hidden lg:col-span-7">
            <QuestionsPanel
              questions={session.questions}
              deterministicFindings={session.deterministic_findings}
              hiddenLayers={session.artwork.hidden_layers_filtered}
              onAnswerQuestion={handleAnswerQuestion}
              answeringId={answeringId}
            />

            {/* Tabs */}
            <div className="flex items-center gap-2 border-b border-slate-800 bg-slate-900/40 px-4 pt-2">
              <button
                onClick={() => setActiveTab("brief")}
                className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-xs font-semibold transition ${
                  activeTab === "brief"
                    ? "border-emerald-400 text-white"
                    : "border-transparent text-slate-400 hover:text-slate-200"
                }`}
              >
                <Table2 className="h-3.5 w-3.5" />
                Revision Brief ({session.rows.length})
              </button>
              <button
                onClick={() => setActiveTab("locked")}
                className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-xs font-semibold transition ${
                  activeTab === "locked"
                    ? "border-emerald-400 text-white"
                    : "border-transparent text-slate-400 hover:text-slate-200"
                }`}
              >
                <Lock className="h-3.5 w-3.5" />
                Do Not Change ({session.locked_elements.length})
              </button>
            </div>

            <div className="flex-1 overflow-y-auto">
              {activeTab === "brief" ? (
                <RevisionTable
                  rows={session.rows}
                  selectedId={selectedId}
                  onSelectRow={setSelectedId}
                  onReviewRow={handleReviewRow}
                />
              ) : (
                <LockedList
                  lockedElements={session.locked_elements}
                  selectedId={selectedId}
                  onSelectLock={setSelectedId}
                />
              )}
            </div>
          </section>
        </main>
      )}

      <UploadModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onSubmit={handleCustomAnalyze}
        loading={loading}
      />

      <ChatDrawer
        open={chatOpen}
        onClose={() => setChatOpen(false)}
        onSendMessage={(msg) => sendFollowUpChat(session.session_id, msg, selectedId)}
      />

      <PrintBriefView session={session} />
    </div>
  );
}
