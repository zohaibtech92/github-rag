import json
import sys
from pathlib import Path

from psycopg2.extras import execute_values

from src.chunking import chunk_markdown, info_chunk
from src.db import get_connection
from src.embedder import DIMENSIONS, embed

DOCS_DIR = Path("data/docs")
REPOS_FILE = Path("data/repos.json")


def build_chunks() -> list:
    repos = json.loads(REPOS_FILE.read_text(encoding="utf-8"))
    all_chunks = []
    for repo in repos:
        repo_chunks = [info_chunk(repo)]
        if repo.get("readme_file"):
            text = (DOCS_DIR / repo["name"] / repo["readme_file"]).read_text(encoding="utf-8")
            repo_chunks += chunk_markdown(repo["name"], repo["readme_file"], text)
        for position, chunk in enumerate(repo_chunks):
            chunk.index = position
        all_chunks += repo_chunks
    return all_chunks


def print_stats(chunks: list):
    print(f"{'repository':<32} {'chunks':>6} {'shortest':>9} {'longest':>8}")
    print("-" * 59)
    for repo in sorted({c.repo for c in chunks}):
        sizes = [len(c.content) for c in chunks if c.repo == repo]
        print(f"{repo:<32} {len(sizes):>6} {min(sizes):>9} {max(sizes):>8}")
    sizes = [len(c.content) for c in chunks]
    print(f"\nTotal: {len(chunks)} chunks, average {sum(sizes) // len(sizes)} characters, longest {max(sizes)}")


def to_literal(vector: list) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vector) + "]"


def main():
    chunks = build_chunks()
    print_stats(chunks)
    if "--dry-run" in sys.argv:
        print("\nDry run: nothing embedded or stored.")
        return

    print("\nEmbedding (the first run downloads the model, about 130 MB)...")
    vectors = embed([c.content for c in chunks])
    assert len(vectors[0]) == DIMENSIONS, f"Expected {DIMENSIONS} numbers per vector, got {len(vectors[0])}"

    rows = [
        (c.repo, c.file, c.section, c.index, c.content, to_literal(v))
        for c, v in zip(chunks, vectors)
    ]
    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute("TRUNCATE chunks RESTART IDENTITY")
            execute_values(
                cur,
                "INSERT INTO chunks (repo, file, section, chunk_index, content, embedding) VALUES %s",
                rows,
                template="(%s, %s, %s, %s, %s, %s::vector)",
            )
    finally:
        conn.close()
    print(f"Stored {len(rows)} chunks in the database.")


if __name__ == "__main__":
    main()
