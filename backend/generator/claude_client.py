import json, time, anthropic
from pathlib import Path

_PROMPT_PATH = Path(__file__).parent / "prompts" / "system_prompt.txt"

def _load_system_prompt() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8")

def generate_test_cases(parsed_doc: dict, api_key: str, max_retries: int = 3) -> list[dict]:
    from backend.generator.prompt_builder import build_user_message
    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = _load_system_prompt()
    user_message = build_user_message(parsed_doc)

    last_error = None
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=8192,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            raw = response.content[0].text.strip()
            return json.loads(raw)
        except json.JSONDecodeError as e:
            last_error = f"Invalid JSON from Claude: {e}"
        except anthropic.APIError as e:
            last_error = f"Claude API error: {e}"

        if attempt < max_retries - 1:
            time.sleep(2 ** attempt)

    raise RuntimeError(f"Failed after {max_retries} attempts: {last_error}")
