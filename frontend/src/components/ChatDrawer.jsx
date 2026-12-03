import { useState } from "react";
import { Bot, Send, X } from "lucide-react";

export default function ChatDrawer({ open, onClose, onSendMessage }) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Ask me anything about this Revision Brief — e.g., why a cascading row was flagged, what hidden PDF layer was filtered, or how to phrase an agency instruction.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  if (!open) return null;

  const handleSend = async () => {
    const q = input.trim();
    if (!q || sending) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setSending(true);
    try {
      const res = await onSendMessage(q);
      setMessages((prev) => [...prev, { role: "assistant", text: res.reply }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Error: ${err.message}` },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="no-print fixed bottom-4 right-4 z-40 flex h-[420px] w-96 max-w-[92vw] flex-col rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-2.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-white">
          <Bot className="h-4 w-4 text-cyan-400" />
          EskoForge Brief Assistant
        </div>
        <button onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white">
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-2.5 overflow-y-auto p-3 text-xs">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`rounded-xl px-3 py-2 leading-relaxed ${
              m.role === "user"
                ? "ml-8 bg-blue-600/25 text-blue-100 ring-1 ring-blue-500/30"
                : "mr-6 bg-slate-800/90 text-slate-200"
            }`}
          >
            {m.text}
          </div>
        ))}
        {sending && <div className="text-[11px] text-slate-400">Thinking...</div>}
      </div>

      <div className="flex gap-1.5 border-t border-slate-800 p-2.5">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSend()}
          placeholder="Ask about any change, conflict, or panel..."
          className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none"
        />
        <button
          onClick={handleSend}
          disabled={sending || !input.trim()}
          className="rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-40"
        >
          <Send className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}
