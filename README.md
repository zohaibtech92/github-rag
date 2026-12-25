# GitHub Projects RAG

A question-answering assistant over my own public GitHub projects, with a small evaluation set,
and later a tool-calling agent.

## Progress
- Step 1: Project setup and a script that downloads the README of every public repository
- Step 2: Heading-aware chunking of the READMEs (about 1,200 characters, code blocks kept whole), embeddings with `BAAI/bge-small-en-v1.5` via fastembed, storage and cosine search in PostgreSQL with pgvector

## Data
Public repositories of `zohaibtech92` (no token is used, so private repositories are never reachable).
Documents are downloaded into `data/` by `python -m src.fetch_repos`; that folder is not committed.
