import sys

from src.db import get_connection
from src.embedder import embed


def search(question: str, k: int = 5) -> list:
    """Return the k chunks closest to the question as (repo, section, content, score)."""
    vector = embed([question])[0]
    literal = "[" + ",".join(f"{x:.6f}" for x in vector) + "]"
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT repo, section, content, 1 - (embedding <=> %s::vector) AS score
                FROM chunks
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (literal, literal, k),
            )
            return cur.fetchall()
    finally:
        conn.close()


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage: python -m src.search "your question" [number of results]')
    question = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    print(f"Question: {question}\n")
    for rank, (repo, section, content, score) in enumerate(search(question, k), start=1):
        body = content.split("\n\n", 1)[-1].replace("\n", " ")
        print(f"{rank}. [{score:.3f}] {repo} > {section}")
        print(f"   {body[:160]}...\n")


if __name__ == "__main__":
    main()
