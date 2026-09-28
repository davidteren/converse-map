"""Split one file into chunks: Markdown on its headings, anything else into line windows.

A chunk's text is exactly the file's lines from `start_line` to `end_line`, so a
snippet always matches its line range. `situated_text` adds the path and the
symbol or section that search reads (F-7: "with the path and the name in the text").
"""

import re
from dataclasses import dataclass

# NOTE: starting caps, set before any search results existed. Tune them by
# measuring search on real repos, never on the F-21 comparison questions.
MAX_LINES = 120
MAX_CHARS = 6000
WINDOW_LINES = 60

MARKDOWN_SUFFIXES = (".md", ".markdown")

_HEADING = re.compile(r"(#{1,6})(?:[ \t]+(.*))?$")
_CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+[ \t]*$")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")


@dataclass(frozen=True)
class Chunk:
    path: str
    start_line: int  # the first line, counted from 1
    end_line: int  # the last line, included
    kind: str  # class, module, method, code, section, or text
    symbol: str | None  # the qualified name, for code chunks
    heading: str | None  # the heading path, for Markdown chunks
    text: str


def split_lines(text: str) -> list[str]:
    """The file's lines as git and ripgrep count them: split on newline only."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [line[:-1] if line.endswith("\r") else line for line in lines]


def span_text(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[start - 1 : end])


def over_cap(lines: list[str], start: int, end: int) -> bool:
    return end - start + 1 > MAX_LINES or len(span_text(lines, start, end)) > MAX_CHARS


def windows(
    path: str,
    lines: list[str],
    start: int,
    end: int,
    kind: str,
    symbol: str | None = None,
    heading: str | None = None,
) -> list[Chunk]:
    """Lines `start` to `end` in runs that stay within the window size and the caps.

    A window that holds only blank lines is dropped.
    """
    size = min(WINDOW_LINES, MAX_LINES)
    chunks = []
    first = start
    while first <= end:
        last, chars = first, len(lines[first - 1])
        while last < end and last - first + 1 < size and chars + 1 + len(lines[last]) <= MAX_CHARS:
            chars += 1 + len(lines[last])
            last += 1
        if any(line.strip() for line in lines[first - 1 : last]):
            chunks.append(Chunk(path, first, last, kind, symbol, heading, span_text(lines, first, last)))
        first = last + 1
    return chunks


def _heading_title(rest: str | None) -> str:
    return _CLOSING_HASHES.sub("", (rest or "").strip()).strip()


def markdown_chunks(path: str, lines: list[str]) -> list[Chunk]:
    """One chunk per section, where an ATX heading starts a section.

    Headings inside a fenced block do not count, and setext headings are not
    headings. Text before the first heading is one section with an empty heading.
    """
    starts: list[tuple[int, str]] = []
    stack: list[tuple[int, str]] = []
    fence: tuple[str, int] | None = None
    for number, line in enumerate(lines, 1):
        if fence:
            stripped = line.strip()
            if stripped and set(stripped) == {fence[0]} and len(stripped) >= fence[1]:
                fence = None
            continue
        opening = _FENCE.match(line)
        if opening:
            fence = (opening.group(1)[0], len(opening.group(1)))
            continue
        heading = _HEADING.match(line)
        if heading:
            level = len(heading.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, _heading_title(heading.group(2))))
            starts.append((number, " > ".join(title for _, title in stack)))

    sections = []
    first_heading = starts[0][0] if starts else len(lines) + 1
    if first_heading > 1:
        sections.append((1, first_heading - 1, ""))
    for index, (number, heading_path) in enumerate(starts):
        end = starts[index + 1][0] - 1 if index + 1 < len(starts) else len(lines)
        sections.append((number, end, heading_path))

    chunks = []
    for start, end, heading_path in sections:
        if not any(line.strip() for line in lines[start - 1 : end]):
            continue
        if over_cap(lines, start, end):
            chunks.extend(windows(path, lines, start, end, "section", heading=heading_path))
        else:
            chunks.append(Chunk(path, start, end, "section", None, heading_path, span_text(lines, start, end)))
    return chunks


def chunk_file(path: str, text: str) -> list[Chunk]:
    """Split one file by its name: Markdown on headings, anything else into line windows."""
    lines = split_lines(text)
    if path.endswith(MARKDOWN_SUFFIXES):
        return markdown_chunks(path, lines)
    return windows(path, lines, 1, len(lines), "text")


def situated_text(chunk: Chunk) -> str:
    """The text search reads: a path line, a symbol or section line, then the raw lines."""
    header = [f"path: {chunk.path}"]
    if chunk.symbol:
        header.append(f"symbol: {chunk.symbol}")
    if chunk.heading:
        header.append(f"section: {chunk.heading}")
    return "\n".join(header) + "\n\n" + chunk.text
