# Autonomous Debugging Agent

## Overview

A multi-agent AI system built with **LangGraph** that automatically debugs Python code. Given a bug report and the buggy source file, the agent analyzes the code, diagnoses the root cause, generates multiple fix proposals, validates syntax, verifies the fix by execution, and produces a test suite — all autonomously.

**Powered by:** Groq (`llama-3.3-70b-versatile`) | **Orchestration:** LangGraph | **CLI:** Rich + Click

---

## Features

- **Multi-Agent Pipeline** — 7 specialized agents (intake, analyzer, diagnoser, fix generator, syntax validator, verifier, test generator) orchestrated by LangGraph
- **3 Fix Proposals Per Run** — The LLM generates 3 ranked fix proposals; the pipeline tries each one sequentially until one passes
- **Search/Replace Patching** — Fixes are applied via exact search/replace with a 4-strategy fuzzy matching fallback (exact → whitespace-normalized → stripped → line-by-line)
- **AST Syntax Validation** — Every patch is validated with Python's AST parser before execution; invalid patches are auto-formatted and retried (up to 3 retries per proposal)
- **Cascading Error Re-entry** — If a fix resolves the original bug but introduces a new error, the pipeline re-enters automatically (up to 3 re-entries)
- **Pipeline Retry** — If all 3 proposals fail, the entire pipeline retries with fresh LLM proposals (configurable, default 2 retries = up to 9 total fix attempts)
- **Cross-Project Portability** — A wrapper script (`run_agent.py`) lets you run the agent from any directory against any Python project
- **Rich Terminal Output** — Color-coded panels, tables, and syntax-highlighted code in the terminal (Windows-compatible, no Unicode issues)

---

## Quick Start

### Prerequisites

- **Python 3.10+**
- **Groq API key** — free at https://console.groq.com/

### 1. Clone the Repository

```bash
git clone https://github.com/TaimoorGhazi/Python-Debugger.git
cd autonomous-debugging-agent
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
# Windows
copy .env.example .env

# Linux / macOS
cp .env.example .env
```

Open `.env` and add your Groq API key:

```dotenv
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
MAX_ITERATIONS=3
MAX_PIPELINE_RETRIES=2
```

That's it — you're ready to debug.

---

## Usage

### Debugging a Bug in the Agent's Own Directory

```bash
cd autonomous-debugging-agent
python -m cli.main --bug-report-file bug_report.txt
```

### Debugging Another Project

Navigate to the project that has the bug, then point to the agent's `run_agent.py`:

```bash
cd /path/to/your/buggy-project

# Use absolute or relative path to run_agent.py
python /path/to/autonomous-debugging-agent/run_agent.py --bug-report-file bug_report.txt
```

**Windows example (with venv):**

```powershell
cd D:\MyProject
& "D:\autonomous-debugging-agent\.venv\Scripts\python.exe" "D:\autonomous-debugging-agent\run_agent.py" --bug-report-file bug_report.txt
```

### CLI Options

| Flag | Description |
|------|-------------|
| `--bug-report-file PATH` | Path to a `bug_report.txt` file |
| `--bug-report TEXT` | Inline bug report text |
| `--json` | Output raw JSON instead of formatted report |

---

## Writing a Bug Report

Create a `bug_report.txt` in your project directory. Include the error type, file name, line number, full traceback, and a brief description:

```
Bug Report: ZeroDivisionError in calculate_average

Error Type: ZeroDivisionError
File: math_utils.py
Line: 12

Stack Trace:
Traceback (most recent call last):
  File "math_utils.py", line 12, in calculate_average
    return total / count
ZeroDivisionError: division by zero

Description:
The function crashes when the input list is empty because it divides by zero.

Expected Behavior:
Should return 0 or raise a descriptive error for empty lists.
```

---

## Architecture

### Pipeline Flow

```
bug_report.txt + buggy_file.py
        |
        v
  ┌─────────┐
  │  INTAKE  │  Parse bug report → extract error type, file, line, traceback
  └────┬─────┘
       v
  ┌──────────┐
  │ ANALYZE  │  Read source file → extract code context, imports, function
  └────┬─────┘
       v
  ┌───────────┐
  │ DIAGNOSE  │  LLM identifies root cause
  └────┬──────┘
       v
  ┌────────────┐
  │ FIX (x3)   │  LLM generates 3 ranked fix proposals (search/replace patches)
  └────┬───────┘
       v
  ┌──────────────────┐
  │ SELECT PROPOSAL  │  Pick proposal[index] and apply search/replace patch
  └────┬─────────────┘
       v
  ┌───────────────────┐
  │ SYNTAX VALIDATOR  │──── invalid ──→ retry (up to 3x) or next proposal
  └────┬──────────────┘
       v  (valid)
  ┌──────────┐
  │ VERIFY   │  Execute original vs. patched code and compare output
  └────┬─────┘
       |
       ├── success ──────────→ TEST GENERATOR → END (generate test suite)
       ├── error changed ────→ RE-ENTRY (fix the new error, up to 3x)
       ├── failed ───────────→ BUMP PROPOSAL (try next of the 3 proposals)
       └── all exhausted ───→ PIPELINE RETRY (fresh LLM call for new proposals)
                                   |
                                   ├── retries left → back to ANALYZE
                                   └── all retries exhausted → END
```

### Retry & Recovery Summary

| Mechanism | What It Does | Default Limit |
|-----------|-------------|---------------|
| **Syntax Retry** | Re-runs auto-format + AST check on the same proposal | 3 per proposal |
| **Bump Proposal** | Moves to the next of 3 fix proposals | 3 proposals |
| **Re-entry** | Pipeline restarts for a new/cascading error introduced by the fix | 3 re-entries |
| **Pipeline Retry** | Discards all proposals, asks the LLM for completely fresh fixes | 2 retries (= 3 total attempts × 3 proposals = 9 fix attempts) |

### Project Structure

```
autonomous-debugging-agent/
├── agents/
│   ├── intake_agent.py            # Parse bug reports
│   ├── analyzer_agent.py          # Read and analyze source code
│   ├── diagnoser_agent.py         # LLM root-cause diagnosis
│   ├── fix_generator_agent.py     # LLM fix proposal generation (3 proposals)
│   ├── syntax_validator_agent.py  # AST validation + auto-formatting
│   ├── verifier_agent.py          # Execute original vs. patched code
│   └── test_generator_agent.py    # Generate pytest test suite
├── cli/
│   ├── main.py                    # Click CLI entry point
│   └── formatter.py               # Rich terminal output formatting
├── core/
│   ├── graph.py                   # LangGraph workflow + routing logic
│   ├── state.py                   # Pydantic state model (DebugState)
│   ├── config.py                  # Settings loader (reads .env)
│   └── prompts/                   # LLM prompt templates per agent
├── execution/
│   ├── code_executor.py           # Run Python code safely
│   ├── docker_sandbox.py          # Optional Docker sandboxed execution
│   └── test_runner.py             # Run generated tests
├── llm/
│   ├── groq_client.py             # Groq API wrapper
│   └── prompt_utils.py            # Prompt construction helpers
├── parsers/
│   ├── code_extractor.py          # Extract code from LLM markdown output
│   ├── python_parser.py           # Python-specific parsing utilities
│   └── stack_trace_parser.py      # Parse Python tracebacks
├── utils/
│   ├── file_utils.py              # File read/write helpers
│   ├── git_utils.py               # Git integration utilities
│   ├── logger.py                  # Loguru-based logger
│   └── mlflow_tracker.py          # MLflow experiment tracking
├── tests/                         # Unit tests
├── docker/                        # Dockerfile for sandboxed execution
├── run_agent.py                   # Wrapper script for cross-project use
├── requirements.txt               # Python dependencies
├── .env.example                   # Template for environment variables
└── .env                           # Your local config (not committed)
```

---

## Configuration

### Environment Variables (.env)

```dotenv
# Required
GROQ_API_KEY=your_api_key_here

# Optional (defaults shown)
GROQ_MODEL=llama-3.3-70b-versatile
MAX_ITERATIONS=3
MAX_PIPELINE_RETRIES=2
DOCKER_IMAGE=autonomous-debugging-sandbox:latest
MLFLOW_TRACKING_URI=mlruns
```

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Your Groq API key (required) | — |
| `GROQ_MODEL` | LLM model to use | `llama-3.3-70b-versatile` |
| `MAX_ITERATIONS` | Max graph iterations (LangGraph safety limit) | `3` |
| `MAX_PIPELINE_RETRIES` | How many times to retry with fresh proposals when all 3 fail | `2` |
| `DOCKER_IMAGE` | Docker image name for sandboxed execution | `autonomous-debugging-sandbox:latest` |
| `MLFLOW_TRACKING_URI` | MLflow tracking directory | `mlruns` |

---

## Test Bugs

The repository includes **10 ready-made test bugs** you can use to verify the agent works. Each folder contains a buggy Python file and a `bug_report.txt`:

| Folder | Error Type | Bug Description |
|--------|-----------|-----------------|
| `TestBug_AttributeError/` | `AttributeError` | Calling a method on `None` due to missing initialization |
| `TestBug_IndexError/` | `IndexError` | Accessing a list index that is out of range |
| `TestBug_KeyError/` | `KeyError` | Accessing a dictionary key that doesn't exist |
| `TestBug_RecursionError/` | `RecursionError` | Infinite recursion from a missing base case |
| `TestBug_TypeError/` | `TypeError` | Passing wrong argument types to a function |
| `TestBug_ValueError/` | `ValueError` | Invalid value conversion (e.g., `int("abc")`) |
| `TestBug_FileNotFoundError/` | `FileNotFoundError` | Hardcoded file path without existence check |
| `TestBug_NameError/` | `NameError` | Variable used before assignment (conditional branch) |
| `TestBug_StopIteration/` | `StopIteration` | `next()` on an empty generator without a default |
| `SimulatedOtherProject/` | `ZeroDivisionError` | Division by zero in a web scraper |

### Running a Test Bug

```bash
# Navigate to the test bug folder
cd TestBug_TypeError

# Run the agent (adjust the path to match your setup)
python ../autonomous-debugging-agent/run_agent.py --bug-report-file bug_report.txt
```

---

## Troubleshooting

### Rate Limit Error (429)

```
groq.RateLimitError: Error code: 429 - Rate limit reached
```

- Wait for the cooldown timer shown in the error message
- Switch to a smaller model: set `GROQ_MODEL=llama-3.1-8b-instant` in `.env`
- Check your usage at https://console.groq.com/settings/billing

### ModuleNotFoundError

```
ModuleNotFoundError: No module named 'rich'
```

Activate your virtual environment and install dependencies:

```bash
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

### Docker Not Found

Docker is **optional**. The agent runs code directly via `subprocess` when Docker is unavailable. Sandboxed execution requires building the Docker image:

```bash
cd docker
docker build -t autonomous-debugging-sandbox:latest .
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Workflow orchestration | LangGraph |
| LLM provider | Groq (llama-3.3-70b-versatile) |
| State management | Pydantic |
| CLI framework | Click |
| Terminal UI | Rich |
| Logging | Loguru |
| Experiment tracking | MLflow |
| Code execution | subprocess / Docker |
| Syntax validation | Python AST + Ruff |

---

## License

[Add your license here]

---

## Acknowledgments

- **LangGraph** — multi-agent workflow orchestration
- **Groq** — fast LLM inference
- **Rich** — beautiful terminal output
