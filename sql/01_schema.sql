DROP TABLE IF EXISTS chunks;

CREATE TABLE chunks (
    id           SERIAL PRIMARY KEY,
    repo         TEXT NOT NULL,
    file         TEXT NOT NULL,
    section      TEXT NOT NULL,
    chunk_index  INT  NOT NULL,
    content      TEXT NOT NULL,
    embedding    vector(384) NOT NULL
);
