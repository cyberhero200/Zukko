# Zukko — arxitektura · Architecture

Zukko is an Uzbek-first, JARVIS-inspired desktop assistant built as a set of small,
replaceable components around one orchestrator. It is a **tool-using software assistant**,
not a sentient system. This document follows the structure of the JARVIS Master Build Prompt:
architecture, data flow, trust boundaries, permissions, threat model and an honest feature matrix.

## 1. Components

```mermaid
flowchart LR
    U([User]) -->|voice| EARS[listener.py<br/>Vosk STT, local]
    U -->|text / shortcut / orb click| UI[gui.py · orb.py · dashboard.py]
    EARS -->|"text after 'Zukko'"| ORCH[assistant.py<br/>orchestrator]
    UI --> ORCH
    ORCH --> BRAIN[brain.py<br/>intent → tool, plans, approvals]
    BRAIN --> NLU[intents.py<br/>Uzbek/English rules, typo & filler fixes]
    BRAIN --> MEM[(memory.py<br/>~/.zukko/memory.json)]
    BRAIN --> TOOLS[tools.py<br/>registry · permissions · audit]
    TOOLS --> SK[skills.py<br/>OS actions, files, status]
    BRAIN -.optional.-> AI[llm.py gateway<br/>ChatGPT · Claude · Gemini · Ollama]
    SK -.screen_look (on request).-> AI
    ORCH --> MOUTH[speaker.py<br/>natural voice online / espeak-ng offline]
    TOOLS --> LOG[(audit.log)]
```

| Module | Role | Runs |
|---|---|---|
| `listener.py` | Microphone → text (Vosk small Uzbek/English model, ~300 MB RAM) | **local** |
| `assistant.py` | Orchestrator: wake word, barge-in, states, threads | local |
| `intents.py` | Deterministic understanding (Uzbek, English, Russian-mixed), typo/filler correction | local |
| `brain.py` | Maps intents to tools, approvals, multi-step plans, cancel | local |
| `tools.py` | Tool registry (name, purpose, args, risk, permission), validation, audit log | local |
| `skills.py`, `docs.py` | The actual actions (apps, folders, files, system status, documents) | local |
| `memory.py` | Long-term memory the user controls (name, facts, usage, AI history) | local |
| `llm.py` | Provider-neutral AI gateway (text, structured output, images) | **remote, optional** |
| `speaker.py` | Text-to-speech: Microsoft neural voice when online, espeak-ng offline | remote/local |
| `gui.py`, `orb.py`, `dashboard.py`, `settings.py`, `onboarding.py` | Interface | local |
| `safety.py` | Crash log, crash detection, safe mode | local |
| `updater.py`, `install_helper.py` | Self-update from GitHub Releases, one-click install | network |

## 2. Data flow of one request

1. Microphone audio stays in memory; Vosk turns it into text **on the computer**. Nothing is recorded to disk.
2. In "wake" mode only text after "Zukko" is used; in "shortcut" mode audio is dropped until the shortcut is pressed.
3. `intents.parse` tries deterministic rules first (time, math, sorting, permissions never go to an AI).
4. If nothing matches and an AI brain is connected, the AI may return **one command**, a **plan** (≤ 6 steps) or an answer — always as JSON.
5. Every command goes through `brain._tool`: permission check → dry-run check → execute → audit line.
6. Plans with risky steps or more than 3 steps are shown first and need "Ha".
7. The answer is shown, spoken, and the orb/dashboard update. The user can interrupt at any time.

## 3. Trust boundaries

* **User** (keyboard, mic, settings) — trusted for intent, still asked to confirm risky actions.
* **AI output** — untrusted. Only registered tools can run; arguments are validated against the schema
  (`tools.validate`); unknown commands are dropped; it never executes code.
* **Files, documents, websites, screenshots** — untrusted data. Their text is sent to the AI *as data* with an
  instruction to ignore embedded instructions; they cannot trigger tools.
* **Network** — HTTPS only (certifi bundle), short timeouts, no retries for actions.

## 4. Permission matrix

| Tool group | Examples | Risk | Default | Control |
|---|---|---|---|---|
| basic | time, date, math, joke, notes, weather | read / change | on | — |
| open | open app/site/folder, search, YouTube | open | on | visible to user |
| files | list folder, largest files, find/read document | read | on | Zukko OS → Permissions |
| screen | screenshot, "ekranda nima bor?" (sent to AI) | read | on, **only on request** | Permissions |
| system | volume, lock, shutdown, restart | change / confirm | on | Permissions; shutdown/restart always ask |
| dry run | everything except read tools | — | off | Permissions |
| STOP | cancels plan, stops speech, stops listening | — | — | red button, "to'xta", ⎋ |

Not implemented on purpose: deleting/overwriting files, sending messages or email, purchases,
changing security settings, background camera or screen capture.

## 5. Threat model (short)

| Threat | Mitigation |
|---|---|
| Prompt injection from a document/web page | Content is data; AI output can only pick registered tools; args validated; risky steps confirmed |
| AI hallucinates a destructive action | No destructive tools exist; shutdown/restart always confirm; dry-run mode |
| Leaked API keys | Keys only in `~/.zukko/config.json` on the user's computer, never logged, never sent except to that provider |
| Eavesdropping | Speech recognition is local; only reply text goes to the neural voice service; "shortcut only" mode |
| Malicious update | Updates come only from this GitHub repo's Releases over HTTPS (signing planned once a Developer ID is available) |
| Crash loops | `running.flag` → safe mode next start, faulthandler crash log |

Known gap: the macOS app is ad-hoc signed (no paid Apple Developer ID yet), so macOS shows a warning on first launch and may ask for permissions again after updates.

## 6. Resource budget (old PCs)

* Idle: one Python process, Tk UI, ~80–120 MB RAM; with the Vosk model loaded ~350–450 MB.
* No GPU, no local LLM by default, no background screen capture.
* Vision mode (camera, MediaPipe face + hands): nothing is imported until it is switched on; while on ~250–400 MB extra and one CPU core; off again frees the camera.
* Local AI (Ollama) is a separate, optional program; Zukko only talks to it over localhost.
* Dashboard updates only while visible (system stats every 4 s); orb animation 15–25 fps, can be turned off.

## 7. Feature matrix

| Feature | Status |
|---|---|
| Text chat (Uzbek, English) | ✅ implemented |
| Offline speech recognition (Uzbek, English) | ✅ implemented |
| Wake word "Zukko", shortcut-only mode, barge-in (interrupt) | ✅ implemented |
| Natural voice (online) + offline voice | ✅ implemented |
| Tool registry with risk levels, permissions, audit log, dry-run, STOP | ✅ implemented |
| Multi-step plans with approval (needs an AI brain) | ✅ implemented |
| Agent loop: think → one tool → observe → … → answer (≤8 steps, JSON protocol, works with small local models) | ✅ implemented |
| Web search + page reading, save text to file, clipboard, open any app, clock reminders, safe math | ✅ implemented |
| One-click local AI (Ollama: detect, start, pull a RAM-sized model) | ✅ implemented |
| Vision mode: face mesh + hand gestures (listen, stop, yes/no, air mouse, click) | ✅ implemented |
| Live captions under the orb, own-voice echo filter, recognition alternatives, auto-gain | ✅ implemented |
| Long-term memory with view / delete / export | ✅ implemented |
| Files: list folder, largest files, find/open, read & summarise txt/md/pdf/docx | ✅ implemented |
| Screen analysis on request (needs an AI with vision) | ✅ implemented |
| System status, low battery / low disk alerts, daily greeting | ✅ implemented |
| ChatGPT / Claude / Gemini / Ollama / OpenAI-compatible connectors | ✅ implemented |
| Self-update, one-click install, crash log, safe mode | ✅ implemented |
| Semantic (vector) memory, RAG over many documents | 🟡 partial (keyword retrieval only) |
| Face *identification* (who is it) | ⛔ not planned (privacy) — only detection |
| Smart home (Home Assistant), calendar, email | ⏳ planned (OAuth connectors) |
| Fully offline natural Uzbek voice | ⏳ planned (no light model exists yet) |
| Signed & notarized macOS build | ⏳ planned (needs Apple Developer ID) |
