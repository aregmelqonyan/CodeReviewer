# Multi-Agent Code Review System

**Domain:** Software Quality Assurance  
**Goal:** Automatically review a code snippet or file for bugs, security vulnerabilities, and style issues through specialized AI agents, then score the quality of the review itself.

---

## Why Multi-Agent?

A single chatbot asked to "review this code" produces generic, unfocused output. This system decomposes the task into four agents with distinct expertise:

| Role | Single chatbot | Multi-agent |
|------|---------------|-------------|
| Bug finding | Generic scan | Specialist with bug-specific prompts |
| Security | Shallow mention | Deep vulnerability taxonomy (OWASP) |
| Style | Mixed in | Focused on maintainability & smells |
| Quality control | None | Critic that scores the review itself |

Each agent's output feeds into the next, creating a pipeline where context accumulates.

---

## Agents

| # | Agent | Role |
|---|-------|------|
| 1 | **BugDetectionAgent** | Finds logic errors, null dereferences, off-by-one bugs, resource leaks, and runtime issues |
| 2 | **SecurityAnalysisAgent** | Finds SQL injection, XSS, hardcoded credentials, insecure crypto, path traversal, and other OWASP vulnerabilities |
| 3 | **StyleQualityAgent** | Checks naming conventions, complexity, duplication, documentation, dead code, and type hints |
| 4 | **CriticAgent** | Evaluates the review quality on two dimensions — **Faithfulness** (are findings real?) and **Completeness** (are issues missed?) — each scored 1–5 |

---

## Workflow

```
User Input (paste or file path)
        │
        ▼
[Tool] read_code_file  ← only if file path given
        │
        ▼
Agent 1: BugDetectionAgent
   └─ output: list of bug findings + summary
        │
        ▼ (bug findings passed as context)
Agent 2: SecurityAnalysisAgent
   └─ output: list of security findings + risk level
        │
        ▼ (bug + security findings passed as context)
Agent 3: StyleQualityAgent
   └─ output: list of style findings + quality grade
        │
        ▼ (all findings passed)
Agent 4: CriticAgent
   └─ output: Faithfulness score, Completeness score,
              weak claims, verdict, recommendation
        │
        ▼
Final Structured Report (terminal)
        │
        ▼
runs/<timestamp>.json  ← full trace saved
```

---

## Output Structure

Every run prints to the terminal and saves to `runs/<timestamp>.json`:

```
📄 User Input
🔍 Agent 1 — Bug Detection Agent
🔒 Agent 2 — Security Analysis Agent
✏️  Agent 3 — Style & Quality Agent
⚖️  Agent 4 — Critic / Checker Agent
📊 Final Structured Answer (counts + scores)
```

### Critic Dimensions

| Dimension | Scale | Meaning |
|-----------|-------|---------|
| **Faithfulness** | 1–5 | Are all reported findings actually present in the code? |
| **Completeness** | 1–5 | Does the review cover all important issues? |

---

## Setup

**Python version:** 3.12+

```bash
# 1. Clone / enter the project directory
cd CodeReviewer

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
cp .env.example .env          # or edit .env directly
# Set OPENAI_API_KEY=your_key_here
```

---

## Running

```bash
source .venv/bin/activate
python main.py
```

The program will ask you to either:
- **[1] Paste code** — type or paste code, finish with a line containing only `---`
- **[2] Provide a file path** — enter an absolute or relative path to any source file

---

## Input / Output Description

**Input:** Any source code snippet (Python, JavaScript, Java, etc.) or a file path.

**Output:**
- Color-coded terminal table with findings per agent
- A structured JSON trace in `runs/<timestamp>.json` containing:
  - `user_input` — source, length, preview
  - `pipeline_tool_calls` — file read tool calls (if any)
  - `agents` — each agent's system prompt, user message, tool calls, and findings
  - `final_answer` — counts, critic scores, verdict, recommendation

---

## Example Runs

Three example traces are included in `runs/`:

| File | Description |
|------|-------------|
| `runs/20260529_030256.json` | Python with SQL injection + bugs |
| `runs/20260529_030343.json` | Python with style/complexity issues |
| `runs/20260529_030407.json` | Non-code input (graceful handling) |

---

## Tools Used

- **`read_code_file`** — reads source code from a local file path when the user provides a file instead of pasting code. Logged in the run trace as a pipeline tool call.

---

## Limitations

- **Language detection** is heuristic — the system cannot guarantee it recognises every language correctly.
- **Context window** — very large files (>100 KB) are rejected. Large but valid files may produce truncated analysis.
- **Hallucinations** — LLMs can occasionally report issues that don't exist; the Critic agent's Faithfulness score is designed to catch this, but is itself an LLM.
- **No execution** — the system performs static analysis only; runtime-only bugs (e.g., race conditions depending on timing) may be missed.
- **Single-language per file** — mixed-language files (e.g., HTML with embedded JS) may produce incomplete security analysis.
- **API rate limits** — four sequential API calls per run; heavy concurrent use will hit rate limits.

---

## Possible Improvements

- Add a fifth **Refactoring Agent** that produces a corrected version of the code.
- Add **web search** so the Security Agent can look up CVEs for detected dependency versions.
- Support **multi-file projects** (upload a ZIP or point to a directory).
- Add a **web UI** (FastAPI + simple HTML) for easier use during presentations.
- Implement **parallel** agent execution (Agents 1–3 run simultaneously, then Critic runs after).
- Add **language auto-detection** to tailor prompts per language.
