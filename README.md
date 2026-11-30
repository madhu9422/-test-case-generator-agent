# AI Test Case Generator Agent
Xpert Champs AI Engineering Internship project. Converts a plain-English requirement
into reviewable test cases using a local LLM.

## Setup (Python 3.10+)
1. Install Ollama from https://ollama.com, then run `ollama pull qwen2.5-coder:7b`
2. In this folder: `python -m venv .venv`
3. Activate: Windows `.venv\Scripts\activate`, macOS/Linux `source .venv/bin/activate`
4. `pip install -r requirements.txt`
5. `streamlit run app.py`

Tests: `python -m unittest discover tests`

## Viva notes
- **Local LLM:** Ollama runs the model on your machine; LangChain `ChatOllama` connects to it
  in JSON mode with low temperature (0.2) for consistent output. No paid API.
- **Prompt design (`prompts.py`):** two prompts, one to analyse and one to generate, each with
  a fixed JSON shape, allowed values and a rule against inventing requirements.
- **Agent action selection (`agent.py`):** after analysis the agent either asks for
  clarification or generates cases for the scenario categories the model selected.
  It is a controlled workflow, not a free-form tool-calling agent.
- **Validation (`test_case_generator.py`):** Python checks JSON, required fields, category,
  priority and exact duplicates, and assigns IDs. Invalid output is retried twice.
- **Database:** `requirements(req_id, text, created)` and `test_cases(req_id, id, scenario,
  category, preconditions, steps, test_data, expected_result, priority)`; one-to-many.

## Manual test checklist
| Check | Expected |
|---|---|
| Empty requirement | Asks for a requirement |
| Registration and login requirements | Relevant cases, including negative ones |
| Unclear requirement | Clarification or stated assumptions |
| Stop Ollama, then generate | Helpful error, no crash |
| Edit and delete rows, Save | Changes kept |
| Restart app, open History | Records still there |
| Download CSV | Matches the table |

## Limitations
- Output quality depends on the model; a human must review every case.
- Only exact duplicates are removed, not similar wording.
- Generation can be slow on machines without a GPU.
- Unsaved edits are lost when you generate again or open another record.
- Single local user; no login.
