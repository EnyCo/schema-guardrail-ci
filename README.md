# Multi-Agent Code Quality & Schema Guardrail (CI/CD)

An event-driven devops utility designed to monitor code repositories, validate structural file schemas, and enforce architectural rulebooks across multi-language developer teams.

## Technical Architecture
* **File System Automation:** Built utilizing an asynchronous event-loop watcher (`watchdog`) to intercept localized workspace file changes in real-time.
* **Structured Semantic Analytics:** Implements the `google-genai` SDK combined with strict `Pydantic` object schemas (`response_schema`) to guarantee deterministic JSON evaluation layers.
* **Automated Artifact Generation:** Dynamically compiles byte-encoded diagnostics matrices directly into static Markdown evaluation summaries fit for GitHub Action deployments.

## Local Configuration & Execution
1. Initialize a clean virtual workspace: `python -m venv venv`
2. Activate the environment: `.\venv\Scripts\Activate.ps1`
3. Ingest project requirements: `pip install google-genai watchdog pydantic`
4. Bind credentials: `$env:GEMINI_API_KEY="your_api_key"`
5. Launch engine: `python guardrail.py`
----------------------------------------------------------------------------
6. test with joint_config.json
7. manipulate 