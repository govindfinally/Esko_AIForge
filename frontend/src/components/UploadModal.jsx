import { useState } from "react";
import { FileSpreadsheet, FileText, Mail, Upload, X } from "lucide-react";

const SAMPLE_EMAIL_PLACEHOLDER = `Hi team, we are moving Berry Crunch from 480 g to 600 g from the next production run...`;

export default function UploadModal({ open, onClose, onSubmit, loading }) {
  const [artworkPdf, setArtworkPdf] = useState(null);
  const [specXlsx, setSpecXlsx] = useState(null);
  const [emailText, setEmailText] = useState("");
  const [error, setError] = useState("");

  if (!open) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!artworkPdf) {
      setError("Please attach a packaging artwork PDF.");
      return;
    }
    if (!emailText.trim()) {
      setError("Please paste the product team's change request email.");
      return;
    }
    setError("");
    onSubmit({ artworkPdf, emailText: emailText.trim(), specXlsx });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div>
            <h2 className="text-base font-semibold text-white">New Artwork Revision Brief</h2>
            <p className="text-xs text-slate-400">
              Upload your carton PDF, paste the change email, and optionally attach an Excel Content Sheet.
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-5">
          {error && (
            <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
              {error}
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            {/* Required PDF */}
            <label className="flex cursor-pointer flex-col gap-1.5 rounded-xl border border-dashed border-slate-700 bg-slate-950/60 p-3.5 transition hover:border-emerald-500/60">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                <FileText className="h-4 w-4 text-emerald-400" />
                Artwork PDF <span className="text-red-400">*</span>
              </span>
              <span className="truncate text-[11px] text-slate-400">
                {artworkPdf ? artworkPdf.name : "Choose carton dieline (.pdf)"}
              </span>
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(e) => setArtworkPdf(e.target.files?.[0] || null)}
              />
            </label>

            {/* Optional XLSX */}
            <label className="flex cursor-pointer flex-col gap-1.5 rounded-xl border border-dashed border-slate-700 bg-slate-950/60 p-3.5 transition hover:border-cyan-500/60">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                <FileSpreadsheet className="h-4 w-4 text-cyan-400" />
                Spec Sheet <span className="text-[10px] font-normal text-slate-400">(Optional)</span>
              </span>
              <span className="truncate text-[11px] text-slate-400">
                {specXlsx ? specXlsx.name : "Content Sheet (.xlsx)"}
              </span>
              <input
                type="file"
                accept=".xlsx,.xls"
                className="hidden"
                onChange={(e) => setSpecXlsx(e.target.files?.[0] || null)}
              />
            </label>
          </div>

          {/* Email */}
          <div>
            <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-slate-200">
              <Mail className="h-4 w-4 text-blue-400" />
              Product Team Change Email <span className="text-red-400">*</span>
            </label>
            <textarea
              rows={5}
              value={emailText}
              onChange={(e) => setEmailText(e.target.value)}
              placeholder={SAMPLE_EMAIL_PLACEHOLDER}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
            >
              <Upload className="h-3.5 w-3.5" />
              Analyze & Build Brief
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
