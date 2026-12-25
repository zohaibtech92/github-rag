import re
from dataclasses import dataclass

MAX_CHARS = 1200   # target upper size of a chunk
MIN_CHARS = 200    # smaller pieces are merged into a neighbour

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Chunk:
    repo: str
    file: str
    section: str
    index: int
    content: str  # the text that is embedded and later shown to the model


def split_sections(markdown: str) -> list:
    """Return [(heading path, body text)]. Lines inside code fences are never treated as headings."""
    sections, stack, body, in_fence = [], [], [], False

    def current_path() -> str:
        return " > ".join(title for _, title in stack) or "Introduction"

    def flush():
        text = "\n".join(body).strip()
        if text:
            sections.append((current_path(), text))
        body.clear()

    for line in markdown.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
        match = None if in_fence else HEADING.match(line)
        if match:
            flush()
            level, title = len(match.group(1)), match.group(2).strip()
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
        else:
            body.append(line)
    flush()
    return sections


def split_blocks(text: str) -> list:
    """Split into paragraphs, tables and code blocks. A blank line inside a code fence does not split."""
    blocks, current, in_fence = [], [], False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
        if not line.strip() and not in_fence:
            if current:
                blocks.append("\n".join(current))
                current = []
        else:
            current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def hard_split(block: str, max_chars: int) -> list:
    """Last resort for one huge block (for example a long code block): cut between lines.

    A fenced code block is closed and reopened in every piece, so no chunk has a dangling fence.
    """
    if len(block) <= max_chars:
        return [block]
    lines = block.splitlines()
    fenced = len(lines) > 2 and FENCE.match(lines[0]) and FENCE.match(lines[-1])
    opener, closer = (lines[0], lines[-1]) if fenced else ("", "")
    if fenced:
        lines = lines[1:-1]
    budget = max_chars - (len(opener) + len(closer) + 2 if fenced else 0)

    parts, current = [], ""
    for line in lines:
        if current and len(current) + 1 + len(line) > budget:
            parts.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        parts.append(current)
    if fenced:
        parts = [f"{opener}\n{part}\n{closer}" for part in parts]
    return parts


def pack(blocks: list, max_chars: int) -> list:
    pieces, current = [], ""
    for block in blocks:
        for part in hard_split(block, max_chars):
            if current and len(current) + 2 + len(part) > max_chars:
                pieces.append(current)
                current = part
            else:
                current = f"{current}\n\n{part}" if current else part
    if current:
        pieces.append(current)
    return pieces


def make_content(repo: str, file: str, section: str, text: str) -> str:
    return f"Repository: {repo}\nFile: {file}\nSection: {section}\n\n{text}"


def chunk_markdown(repo: str, file: str, markdown: str) -> list:
    raw = []
    for section, body in split_sections(markdown):
        for piece in pack(split_blocks(body), MAX_CHARS):
            raw.append((section, piece))

    # Merge tiny pieces into the next one (or the previous one at the end)
    merged, carry = [], None
    for section, piece in raw:
        if carry:
            piece = f"{carry[0]}:\n{carry[1]}\n\n{piece}"
            carry = None
        if len(piece) < MIN_CHARS:
            carry = (section, piece)
        else:
            merged.append((section, piece))
    if carry:
        if merged:
            last_section, last_piece = merged[-1]
            merged[-1] = (last_section, f"{last_piece}\n\n{carry[0]}:\n{carry[1]}")
        else:
            merged.append(carry)

    return [
        Chunk(repo, file, section, 0, make_content(repo, file, section, piece))
        for section, piece in merged
    ]


def info_chunk(repo: dict) -> Chunk:
    """One small chunk per repository built from GitHub metadata (language, topics, description)."""
    lines = [
        f"Name: {repo['name']}",
        f"Description: {repo['description'] or 'none'}",
        f"Main language: {repo['language'] or 'not detected'}",
        f"Topics: {', '.join(repo['topics']) if repo['topics'] else 'none'}",
        f"URL: {repo['url']}",
        f"Last updated: {repo['updated_at'][:10]}",
    ]
    text = "\n".join(lines)
    return Chunk(repo["name"], "repos.json", "Repository info", 0,
                 make_content(repo["name"], "repos.json", "Repository info", text))
