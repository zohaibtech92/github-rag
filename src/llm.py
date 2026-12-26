import os
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

DEFAULT_MODEL = "gemini-3.6-flash"   # override with GEMINI_MODEL in .env; list options with: python -m src.list_models
MAX_OUTPUT_TOKENS = 4096             # thinking tokens count toward this limit, so keep it generous
MAX_ATTEMPTS = 5
RETRY_CODES = {429, 500, 503}        # rate limit and temporary server problems


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)


def get_client():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. Add it to your .env file.")
    return genai.Client(api_key=key)


def generate(system: str, user: str, client=None) -> str:
    """Send one request to Gemini and return the reply text. Retries rate limits with waiting."""
    client = client or get_client()
    config = types.GenerateContentConfig(system_instruction=system, max_output_tokens=MAX_OUTPUT_TOKENS)

    delay = 5
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.models.generate_content(model=model_name(), contents=user, config=config)
        except (errors.ClientError, errors.ServerError) as exc:
            if exc.code in RETRY_CODES and attempt < MAX_ATTEMPTS:
                print(f"Gemini returned {exc.code}; waiting {delay}s before retry {attempt}/{MAX_ATTEMPTS - 1}...",
                      file=sys.stderr)
                time.sleep(delay)
                delay *= 2
                continue
            raise
        text = response.text
        if not text:
            reason = response.candidates[0].finish_reason if response.candidates else "no candidates"
            raise RuntimeError(f"Gemini returned no text (reason: {reason}).")
        return text.strip()
