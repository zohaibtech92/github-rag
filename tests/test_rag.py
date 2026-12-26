from src import rag

CHUNKS = [
    {"repo": "demo", "file": "README.md", "section": 'Intro > "Quoted"', "content": "Repository: demo\n\nIt uses Docker.", "score": 0.9},
    {"repo": "other", "file": "README.md", "section": "Setup", "content": "Repository: other\n\nRun make.", "score": 0.7},
]


def fake_generate(reply: str):
    """Stands in for the model so tests need no key and no network."""
    calls = []

    def generate(system: str, user: str) -> str:
        calls.append((system, user))
        return reply

    generate.calls = calls
    return generate


def test_build_prompt_numbers_every_excerpt_and_escapes_quotes():
    prompt = rag.build_prompt("What does demo use?", CHUNKS)
    assert 'id="1"' in prompt and 'id="2"' in prompt
    assert "It uses Docker." in prompt and "Run make." in prompt
    assert prompt.endswith("Question: What does demo use?")
    assert 'source="demo > Intro > \'Quoted\'"' in prompt


def test_parse_citations_separates_valid_and_invalid():
    valid, invalid = rag.parse_citations("Uses Docker [1][2] and more [2], also [7].", n_chunks=2)
    assert valid == [1, 2]
    assert invalid == [7]


def test_answer_with_citations(monkeypatch):
    monkeypatch.setattr(rag, "search", lambda question, k: CHUNKS)
    generate = fake_generate("The demo project uses Docker [1].")
    answer = rag.ask("What does demo use?", generate_fn=generate)
    assert answer.found is True
    assert answer.cited == [1]
    assert answer.invalid_citations == []
    system, user = generate.calls[0]
    assert "ONLY information" in system
    assert "It uses Docker." in user


def test_not_found_is_detected(monkeypatch):
    monkeypatch.setattr(rag, "search", lambda question, k: CHUNKS)
    answer = rag.ask("What is the capital of France?", generate_fn=fake_generate("NOT_FOUND"))
    assert answer.found is False
    assert answer.cited == []


def test_invented_citation_is_flagged(monkeypatch):
    monkeypatch.setattr(rag, "search", lambda question, k: CHUNKS)
    answer = rag.ask("Anything", generate_fn=fake_generate("It uses Docker [9]."))
    assert answer.found is True
    assert answer.cited == []
    assert answer.invalid_citations == [9]
