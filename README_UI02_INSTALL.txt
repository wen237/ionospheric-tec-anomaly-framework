Scientific AI Agent Replay + Human Review GUI - MVP-UI-02
========================================================

Use a checkout of feature/scientific-agent-replay-gui, based on main.
All replay modules, Human Review V2 exports, V1 readers, tests and synthetic
walkthrough fixtures are included. No ZIP patch or prior UI-01 install is needed.

SETUP (Windows PowerShell, from repository root; Python 3.10+)
  # Create the environment only if it does not already exist.
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt pytest
  .\.venv\Scripts\python.exe -B -m pytest tests/agent/test_replay_view.py tests/agent/test_human_review_sidecar.py tests/agent/test_human_review_gui.py -q -rs -p no:cacheprovider
  .\.venv\Scripts\python.exe -m streamlit run apps/scientific_agent_replay.py --server.address 127.0.0.1

FIRST CHECK
Choose Open built-in synthetic walkthrough. The four example JSON files are
explicitly fabricated fixtures, not saved research or real model responses.
Human Review uses English-only labels and independent evidence ratings, with
researcher-controlled disposition and separate supporting/contradictory evidence,
scientific limitations and next steps. Synthetic reviews remain training_only.
Download JSON/Markdown to persist your notes; originals are never overwritten.

BOUNDARIES
No API key, paid model call, real scientific computation or research dataset is
needed. The GUI displays recorded evidence and validation without revalidating
original science or granting scientific approval or execution authorization.
Keep the app local. Do not commit downloaded reviews or private saved runs.
Windows symlink checks skip if the account lacks symlink creation privileges.
Browser layout and downloads still require researcher inspection.

GUIDES AND ACTUAL VERIFICATION RESULTS
  docs/replay_gui.md
  docs/human_review_gui.md
  docs/mvp_ui02_review_refinement.md
The report distinguishes historical full-suite results from Phase 1 checks.
