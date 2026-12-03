import { useEffect, useRef, useState } from "react";
import { Eye, EyeOff, Lock, Maximize2, ZoomIn, ZoomOut } from "lucide-react";
import { getSessionImageUrl } from "../api/client";

function getRowColor(row) {
  if (row.review_decision === "ACCEPTED") {
    return { stroke: "#10b981", fill: "rgba(16, 185, 129, 0.14)", badge: "bg-emerald-500" };
  }
  if (row.status === "CONFLICT") {
    return { stroke: "#ef4444", fill: "rgba(239, 68, 68, 0.18)", badge: "bg-red-500" };
  }
  if (row.change_type === "CASCADING") {
    return { stroke: "#f59e0b", fill: "rgba(245, 158, 11, 0.16)", badge: "bg-amber-500" };
  }
  return { stroke: "#3b82f6", fill: "rgba(59, 130, 246, 0.16)", badge: "bg-blue-500" };
}

export default function CartonCanvas({
  session,
  selectedId,
  onSelectRow,
  onSelectLock,
}) {
  const containerRef = useRef(null);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState(false);
  const [dragOrigin, setDragOrigin] = useState({ x: 0, y: 0 });
  const [showLocked, setShowLocked] = useState(false);
  const [showAllPins, setShowAllPins] = useState(true);

  const imageUrl = getSessionImageUrl(session.session_id);
  const rowsWithBox = session.rows.filter((r) => r.bbox && r.review_decision !== "REJECTED");
  const locksWithBox = session.locked_elements.filter((l) => l.bbox);

  // Smoothly focus/pan when a row or locked element is clicked in the right pane
  useEffect(() => {
    if (!selectedId || !containerRef.current) return;
    const target =
      session.rows.find((r) => r.id === selectedId) ||
      session.locked_elements.find((l) => l.id === selectedId);
    if (!target?.bbox) return;

    const cx = (target.bbox.x0 + target.bbox.x1) / 2000; // 0..1
    const cy = (target.bbox.y0 + target.bbox.y1) / 2000;
    const targetZoom = Math.max(zoom, 1.75);
    const rect = containerRef.current.getBoundingClientRect();

    setZoom(targetZoom);
    setPan({
      x: (0.5 - cx) * rect.width * (targetZoom * 0.6),
      y: (0.5 - cy) * rect.height * (targetZoom * 0.6),
    });
  }, [selectedId]);

  const resetView = () => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  };

  const handleMouseDown = (e) => {
    if (e.target.closest("[data-bbox-pin]")) return;
    setDragging(true);
    setDragOrigin({ x: e.clientX - pan.x, y: e.clientY - pan.y });
  };

  const handleMouseMove = (e) => {
    if (!dragging) return;
    setPan({ x: e.clientX - dragOrigin.x, y: e.clientY - dragOrigin.y });
  };

  const handleMouseUp = () => setDragging(false);

  return (
    <div className="flex h-full flex-col bg-slate-950">
      {/* Canvas Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 bg-slate-900/70 px-3 py-2 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-blue-500" /> Explicit
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> Cascading
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-red-500" /> Conflict
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Accepted / Locked
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setShowAllPins((v) => !v)}
            className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[11px] font-medium transition ${
              showAllPins
                ? "border-slate-700 bg-slate-800 text-slate-200"
                : "border-slate-800 bg-slate-900 text-slate-400"
            }`}
          >
            {showAllPins ? <Eye className="h-3 w-3" /> : <EyeOff className="h-3 w-3" />}
            Pins
          </button>

          <button
            onClick={() => setShowLocked((v) => !v)}
            className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[11px] font-medium transition ${
              showLocked
                ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-300"
                : "border-slate-700 bg-slate-800 text-slate-300"
            }`}
          >
            <Lock className="h-3 w-3" />
            Do Not Change
          </button>

          <div className="ml-1 flex items-center rounded-md border border-slate-700 bg-slate-800">
            <button
              onClick={() => setZoom((z) => Math.max(0.6, +(z - 0.25).toFixed(2)))}
              className="p-1 text-slate-300 hover:text-white"
              title="Zoom Out"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <span className="px-1.5 text-[11px] font-mono text-slate-300">
              {Math.round(zoom * 100)}%
            </span>
            <button
              onClick={() => setZoom((z) => Math.min(4, +(z + 0.25).toFixed(2)))}
              className="p-1 text-slate-300 hover:text-white"
              title="Zoom In"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={resetView}
              className="border-l border-slate-700 p-1 text-slate-300 hover:text-white"
              title="Reset Fit"
            >
              <Maximize2 className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Interactive Dieline Viewport */}
      <div
        ref={containerRef}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        className={`relative flex-1 overflow-hidden bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:18px_18px] ${
          dragging ? "cursor-grabbing" : "cursor-grab"
        }`}
      >
        <div
          className="flex h-full w-full items-center justify-center p-4 transition-transform duration-150 ease-out"
          style={{
            transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
            transformOrigin: "center center",
          }}
        >
          <div className="relative inline-block max-h-full max-w-full rounded-lg shadow-2xl ring-1 ring-slate-700/80">
            <img
              src={imageUrl}
              alt={session.artwork.artwork_filename}
              draggable={false}
              className="block max-h-[78vh] w-auto select-none rounded-lg bg-white"
            />

            {/* Pixel-aligned SVG overlay matching 0..1000 normalized PDF coordinates */}
            <svg
              viewBox="0 0 1000 1000"
              preserveAspectRatio="none"
              className="pointer-events-none absolute inset-0 h-full w-full"
            >
              {showLocked &&
                locksWithBox.map((lock) => {
                  const isSelected = selectedId === lock.id;
                  const w = Math.max(8, lock.bbox.x1 - lock.bbox.x0);
                  const h = Math.max(8, lock.bbox.y1 - lock.bbox.y0);
                  return (
                    <g
                      key={lock.id}
                      data-bbox-pin="true"
                      className="pointer-events-auto cursor-pointer"
                      onClick={() => onSelectLock(lock.id)}
                    >
                      <rect
                        x={lock.bbox.x0}
                        y={lock.bbox.y0}
                        width={w}
                        height={h}
                        rx="4"
                        fill="rgba(16, 185, 129, 0.10)"
                        stroke="#10b981"
                        strokeDasharray="6 4"
                        strokeWidth={isSelected ? "5" : "2.5"}
                      />
                    </g>
                  );
                })}

              {showAllPins &&
                rowsWithBox.map((row, idx) => {
                  const isSelected = selectedId === row.id;
                  const colors = getRowColor(row);
                  const w = Math.max(10, row.bbox.x1 - row.bbox.x0);
                  const h = Math.max(10, row.bbox.y1 - row.bbox.y0);
                  return (
                    <g
                      key={row.id}
                      data-bbox-pin="true"
                      className="pointer-events-auto cursor-pointer"
                      onClick={() => onSelectRow(row.id)}
                    >
                      <rect
                        x={row.bbox.x0}
                        y={row.bbox.y0}
                        width={w}
                        height={h}
                        rx="4"
                        fill={colors.fill}
                        stroke={colors.stroke}
                        strokeWidth={isSelected ? "6" : "3"}
                      />
                      <circle
                        cx={row.bbox.x0}
                        cy={row.bbox.y0}
                        r={isSelected ? "14" : "11"}
                        fill={colors.stroke}
                        stroke="#0f172a"
                        strokeWidth="2"
                      />
                      <text
                        x={row.bbox.x0}
                        y={row.bbox.y0 + 3.5}
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight="700"
                        fill="#ffffff"
                      >
                        {idx + 1}
                      </text>
                    </g>
                  );
                })}
            </svg>
          </div>
        </div>
      </div>
    </div>
  );
}
