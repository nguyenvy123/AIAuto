import json, re, time
from pathlib import Path
from backend.shared.config import settings

def _extract_json(text: str) -> str:
    """Strip markdown code fences and extract JSON content."""
    text = text.strip()
    # Remove ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text

_PROMPT_PATH = Path(__file__).parent / "prompts" / "system_prompt.txt"

def _load_system_prompt() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8")

def _make_client(api_key: str):
    """Dùng proxy local nếu có, fallback về Anthropic trực tiếp."""
    if settings.openai_proxy_url and settings.openai_proxy_key:
        from openai import OpenAI
        return ("openai", OpenAI(base_url=settings.openai_proxy_url, api_key=settings.openai_proxy_key))
    import anthropic
    return ("anthropic", anthropic.Anthropic(api_key=api_key))

def generate_test_cases(parsed_doc: dict, api_key: str, max_retries: int = 3) -> list[dict]:
    from backend.generator.prompt_builder import build_user_message
    client_type, client = _make_client(api_key)
    system_prompt = _load_system_prompt()
    user_message = build_user_message(parsed_doc)

    last_error = None
    for attempt in range(max_retries):
        try:
            if client_type == "openai":
                response = client.chat.completions.create(
                    model=settings.openai_proxy_model or "claude-sonnet-4-6",
                    max_tokens=8192,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                )
                raw = _extract_json(response.choices[0].message.content or "")
            else:
                response = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=8192,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_message}],
                )
                raw = _extract_json(response.content[0].text)
            return json.loads(raw)
        except json.JSONDecodeError as e:
            last_error = f"Invalid JSON from Claude: {e}"
        except Exception as e:
            last_error = f"API error: {e}"

        if attempt < max_retries - 1:
            time.sleep(2 ** attempt)

    raise RuntimeError(f"Failed after {max_retries} attempts: {last_error}")
