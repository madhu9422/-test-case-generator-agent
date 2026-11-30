"""Agent: analyse the requirement, choose an action, generate, validate."""
from prompts import ANALYZE, GENERATE
from test_case_generator import CATEGORIES, parse_json, validate_cases


class AgentError(Exception):
    pass


def ollama_llm(model):
    from langchain_ollama import ChatOllama
    chat = ChatOllama(model=model, temperature=0.2, format="json",
                      num_ctx=8192, client_kwargs={"timeout": 300})
    return lambda system, user: chat.invoke([("system", system), ("human", user)]).content


def _ask(llm, system, user, check, retries=2):
    """Call the model and retry when its output fails the check."""
    error = ""
    for _ in range(retries + 1):
        try:
            reply = llm(system, user)
        except Exception as exc:
            raise AgentError("Could not use the local model. Check that Ollama is running "
                             f"and the model is pulled. Details: {exc}") from exc
        try:
            return check(parse_json(reply))
        except ValueError as exc:
            error = str(exc)
    raise AgentError(f"The model returned invalid output {retries + 1} times: {error} "
                     "Try again or reword the requirement.")


def _as_list(value):
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [str(v) for v in value] if isinstance(value, list) else []


def _check_analysis(data):
    if not isinstance(data.get("is_clear"), bool):
        raise ValueError("Analysis is missing is_clear.")
    for key in ("conditions", "assumptions"):
        data[key] = _as_list(data.get(key))
    chosen = [c.capitalize() for c in _as_list(data.get("categories"))]
    data["categories"] = [c for c in CATEGORIES if c in chosen] or CATEGORIES
    return data


def run_agent(requirement, llm, progress=lambda message: None):
    requirement = (requirement or "").strip()
    if not requirement:
        raise AgentError("Enter a requirement first.")
    if len(requirement.split()) < 3:
        raise AgentError("Describe the feature in a little more detail, for example: "
                         "'Users can log in with email and password.'")

    progress("Analysing the requirement")
    analysis = _ask(llm, ANALYZE, requirement, _check_analysis)

    # Action selection: ask for clarification, or generate test cases.
    if not analysis["is_clear"]:
        question = analysis.get("clarification") or "Which feature should be tested?"
        return {"action": "clarify", "message": question}

    progress("Generating test cases for: " + ", ".join(analysis["categories"]))

    def check(data):
        cases, problems = validate_cases(data.get("test_cases"))
        if not cases:
            raise ValueError(" ".join(problems) or "No test cases returned.")
        missing = set(analysis["categories"]) - {c["category"] for c in cases}
        if missing:
            raise ValueError("No valid cases for: " + ", ".join(sorted(missing)) + ".")
        return cases, problems

    user = f"Requirement:\n{requirement}\n\nAnalysis:\n{analysis}"
    cases, problems = _ask(llm, GENERATE, user, check)
    return {"action": "generate", "analysis": analysis, "cases": cases, "warnings": problems}
