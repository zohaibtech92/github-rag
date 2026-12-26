import sys

from google.genai import errors

from src.rag import ask

GITHUB_USER = "zohaibtech92"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show_chunks = "--show-chunks" in sys.argv
    if not args:
        sys.exit('Usage: python -m src.ask "your question" [--show-chunks]')
    question = args[0]

    try:
        answer = ask(question)
    except errors.ClientError as exc:
        if exc.code in (400, 401, 403):
            sys.exit(f"Gemini rejected the request ({exc.code}). Check GEMINI_API_KEY in your .env file.\n{str(exc)[:300]}")
        if exc.code == 404:
            sys.exit("Model not found. Run: python -m src.list_models   then set GEMINI_MODEL in your .env file.")
        if exc.code == 429:
            sys.exit("Rate limit still exceeded after several retries. Wait a minute and try again (free-tier limits).")
        raise
    except RuntimeError as exc:
        sys.exit(str(exc))

    print(f"Question: {question}\n")
    if answer.found:
        print(f"Answer:\n{answer.text}\n")
        print("Sources:")
        for number in answer.cited:
            chunk = answer.chunks[number - 1]
            print(f"  [{number}] {chunk['repo']} > {chunk['section']}")
            print(f"      https://github.com/{GITHUB_USER}/{chunk['repo']}")
        if not answer.cited:
            print("  (the answer cited no excerpts, treat it with caution)")
        if answer.invalid_citations:
            print(f"\nWarning: the answer cited excerpts that do not exist: {answer.invalid_citations}")
    else:
        print("I could not find this in your public repositories.\n")

    if show_chunks or not answer.found:
        print("\nRetrieved excerpts (best first):")
        for number, chunk in enumerate(answer.chunks, start=1):
            print(f"  [{number}] {chunk['score']:.3f}  {chunk['repo']} > {chunk['section']}")


if __name__ == "__main__":
    main()
