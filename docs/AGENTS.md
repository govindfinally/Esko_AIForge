# AGENTS.md — Multi-Agent Operating Manual for EskoForge

> **READ THIS FIRST.** Every AI coding agent, research subagent, or collaborator entering `d:\EskoForge` MUST read this file, `CHECKLIST.md`, `UPDATES.md`, and `PROBLEMS.md` before writing code or modifying documentation.

---

## 1. Mission Context

We are building a winning prototype for **Esko AIForge** (Deadline: **Dec 3, 2026, 11:59 PM IST**).
Esko builds mission-critical software for global consumer goods packaging. Notice Esko's core engineering philosophy from the brief:
> *"These decisions are too complex for traditional automation and too critical for unreliable AI. At Esko, we're building an AI-native platform that combines reasoning, knowledge graphs, agentic systems, computer vision, and human expertise..."*

**Golden Design Rule:** Never rely on ungrounded black-box LLM text generation alone. Every AI output in our prototype MUST:
1. Cite **exact evidence** (PDF coordinates/bounding box, panel name, exact extracted text/font/color metadata, email sentence, or Excel cell coordinate).
2. Explicitly separate **High-Confidence / Deterministic Facts** from **Uncertain / Needs Human Review** items.
3. Keep a **Human-in-the-Loop** (`Accept` / `Edit` / `Reject` or Q&A resolution) before finalizing outputs.

---

## 2. Local Environment

- **OS:** Windows (`powershell` shell)
- **Workspace Root:** `d:\EskoForge`
- **Installed Runtimes Verified:**
  - `Python 3.11.0`
  - `Node.js v24.14.1` (`npm 11.11.0`)
  - `git 2.56.0.windows.4`

---

## 3. Repository Structure Convention

Maintain this clean folder layout as the codebase grows:

```text
d:\EskoForge\
├── README.md                 # Project overview, links, rubric, deliverables
├── AGENTS.md                 # This handbook for AI agents
├── CHECKLIST.md              # Master phased checklist (keep statuses updated!)
├── UPDATES.md                # Chronological changelog of milestones & decisions
├── PROBLEMS.md               # Active issues, risks, edge cases & resolutions
├── Esko AIForge.pdf          # Official hackathon brief
├── docs/
│   ├── HACKATHON_ANALYSIS.md # Deep-dive track comparison & attack strategy
│   ├── ARCHITECTURE.md       # System diagram & technical writeup (for submission)
│   └── DEMO_SCRIPT.md        # <2 min video script timed to the second
├── ai_logs/
│   ├── README.md             # Log format instructions
│   └── YYYY-MM-DD_session-XX_<topic>.md
├── data/
│   └── samples/              # Official Esko sample PDF carton & XLSX content sheet
├── backend/                  # Python FastAPI + PyMuPDF + openpyxl + AI pipeline
└── frontend/                 # Interactive Web UI (PDF canvas overlays + review workflow)
```

---

## 4. Mandatory Governance & Bookkeeping Protocol

### Core Workflow Rules (Strictly Enforced)
1. **User is Final Decision Maker:** Agents propose options, trade-offs, HLD, and LLD; the user approves every architectural and product decision.
2. **Design Before Code Gate:** **ZERO application code (`backend/` or `frontend/`) may be written** until Problem Deep-Dive, System Design, HLD (High-Level Design), and LLD (Low-Level Design) are thoroughly discussed and explicitly signed off by the user.
3. **The `-i` Flag Rule (Log Suppression):**
   - If the user's message contains **`-i`**, treat that turn as exploratory/off-the-record: **DO NOT** update `ai_logs/`, `UPDATES.md`, `PROBLEMS.md`, or `CHECKLIST.md` for that prompt.
   - When `-i` is **not** present, log confirmed decisions, architectural milestones, and blockers concisely so `ai_logs/` stays high-signal rather than noisy.

### Standard Bookkeeping Steps (When `-i` is NOT set)
Whenever you complete a meaningful design milestone, lock a decision, hit a blocker, or finish a session:

1. **Check `PROBLEMS.md` before starting:** Don't repeat known failed approaches or overwrite unresolved user decisions.
2. **Update `CHECKLIST.md`:** Check off `[x]` completed items and mark `[-]` items currently in progress.
3. **Append to `UPDATES.md`:** Add a concise dated entry summarizing what changed, which files were touched, and what was decided.
4. **Log issues in `PROBLEMS.md`:** Record any technical bug, PDF parsing quirk, API limit, or packaging domain edge case, along with its status (`OPEN`, `MITIGATED`, `RESOLVED`).
5. **Write Session Log in `ai_logs/`:** Create or update `ai_logs/YYYY-MM-DD_session-XX_<slug>.md` documenting:
   - Goal of session
   - Key findings / confirmed user decisions
   - Files created or modified
   - Exact handoff instructions for the next agent

---

## 5. Packaging Artwork Technical Best Practices

- **Don't just OCR vector PDFs!** Packaging artwork files (like Esko/Adobe Illustrator carton PDFs) usually contain **vector text spans, dieline layers, CMYK/spot color metadata, and exact point sizes** alongside outlined/curved graphics.
  - Always try **PyMuPDF (`fitz`) structured dictionary extraction** first (`page.get_text("dict")`) to capture exact bounding boxes `[x0, y0, x1, y1]`, font names, font sizes (`pt`), and colors.
  - Pair vector extraction with **high-DPI rendered page/crop images + Multimodal VLM (Vision)** to catch outlined text (converted to curves), logos, icons, barcodes, visual hierarchy, and panel layout (Front Principal Display Panel, Nutrition Panel, Side Marketing Panel, Bottom/Barcode Panel).
- **Zero False Alarms > Noisy Warnings:** Esko explicitly warns: *"Showing evidence and avoiding false alarms are important."* Always attach a confidence level and visual crop/highlight to every finding.
