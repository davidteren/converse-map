"""Split one file into chunks: Ruby on its syntax tree, Markdown on its headings,
and anything else into line windows.

A chunk's text is exactly the file's lines from `start_line` to `end_line`, so a
snippet always matches its line range. `situated_text` adds the path and the
symbol or section that search reads (F-7: "with the path and the name in the text").
"""

import os
import re
from dataclasses import dataclass
from functools import cache
from importlib.metadata import version

import tree_sitter_ruby
from tree_sitter import Language, Node, Parser

# NOTE: starting caps, set before any search results existed. Tune them by
# measuring search on real repos, never on the F-21 comparison questions.
# The index never re-chunks a file whose content did not change, so it stores
# `fingerprint()` and asks for a rebuild when the caps or RULES differ. Bump RULES
# when a chunk rule changes.
MAX_LINES = 120
MAX_CHARS = 6000
WINDOW_LINES = 60

MARKDOWN_SUFFIXES = (".md", ".markdown")
RUBY_SUFFIXES = (".rb", ".rake", ".gemspec", ".ru")
RUBY_NAMES = frozenset({"gemfile", "rakefile"})  # file types ignore letter case

# A bare visibility line (`private` on its own) belongs to no chunk.
VISIBILITY_LINES = frozenset({b"private", b"protected", b"public"})

# A file-level magic comment, such as `# frozen_string_literal: true`, belongs to no chunk.
_MAGIC = re.compile(
    rb"#\s*(?:-\*-\s*)?(?:frozen_string_literal|encoding|coding|typed|warn_indent|shareable_constant_value)"
    # One value, so "# Encoding: we convert ..." is prose. One `\s*` at the end, so a long run
    # of spaces cannot make the match slow.
    rb"\s*:\s*[\w.-]+(?:\s*-\*-)?\s*$",
    re.IGNORECASE,
)
_HEADING = re.compile(r"(#{1,6})(?:[ \t]+(.*))?$")
_CLOSING_HASHES = re.compile(r"(?:^|[ \t])#+$")  # on stripped text; `[ \t]+` here was quadratic
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")


# Bump RULES when a chunk rule changes, and when `situated_text`, `keyword_text`, or
# `embed.DOCUMENT_PREFIX` changes: each changes what an index holds, so each needs a rebuild.
RULES = 2


def installed_parser() -> str:
    """The parser versions installed on disk now."""
    return f"tree-sitter {version('tree-sitter')}, tree-sitter-ruby {version('tree-sitter-ruby')}"


# Read once, at import: a long-running server keeps the parser it loaded, even when an
# upgrade changes the installed version on disk. The server asks for a restart then.
PARSER = installed_parser()


def fingerprint() -> str:
    """The chunk rules, the parser, and the caps an index is built with."""
    return f"rules {RULES}, {PARSER}, lines {MAX_LINES}, chars {MAX_CHARS}, window {WINDOW_LINES}"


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
    """The file's lines as git and ripgrep count them: split on newline only.

    A byte-order mark at the start is dropped, so it cannot hide a first heading.
    """
    lines = text.removeprefix("\ufeff").split("\n")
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


def span_chunks(
    path: str,
    lines: list[str],
    start: int,
    end: int,
    kind: str,
    symbol: str | None = None,
    heading: str | None = None,
) -> list[Chunk]:
    """Lines `start` to `end` as one chunk, or as line windows when they are over the caps."""
    if over_cap(lines, start, end):
        return windows(path, lines, start, end, kind, symbol, heading)
    return [Chunk(path, start, end, kind, symbol, heading, span_text(lines, start, end))]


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
        chunks.extend(span_chunks(path, lines, start, end, "section", heading=heading_path))
    return chunks


@cache
def _ruby_parser() -> Parser:
    return Parser(Language(tree_sitter_ruby.language()))


def _start(node: Node) -> int:
    return node.start_point[0] + 1


def _end(node: Node) -> int:
    row, column = node.end_point
    # A node that ends at column 0 ended on the newline of the line before.
    return row if column == 0 and row > node.start_point[0] else row + 1


def _name(node: Node) -> str:
    return node.child_by_field_name("name").text.decode("utf-8", "replace")


def _statements(node: Node, body: Node | None) -> list[Node]:
    """The statements of a class, module, singleton, or block, in order.

    tree-sitter hangs a comment that comes before the first statement, such as the
    doc comment of the first method, on `node` and not on `body`.
    """
    before = body.start_byte if body is not None else node.end_byte
    hung = [child for child in node.named_children if child.type == "comment" and child.start_byte < before]
    return hung + (body.named_children if body is not None else [])


class _Group:
    """Consecutive statements that will become one `code` chunk."""

    def __init__(self) -> None:
        self.start: int | None = None
        self.end: int | None = None

    def add(self, start: int, end: int) -> None:
        self.start = start if self.start is None else self.start
        self.end = end if self.end is None else max(self.end, end)


class _RubyChunker:
    """Chunks for one Ruby file, by the rules in the EP-03 plan.

    A method is a chunk when it sits directly in a class, module, `class << self`,
    or file body, or in a branch of an `if` or `unless` there: those are not blocks.
    A class or module gets a head chunk for its leading statements.
    Everything else groups into `code` chunks within the caps, and a statement
    over the caps is split along its block, or into line windows.
    """

    def __init__(self, path: str, lines: list[str]) -> None:
        self.path = path
        self.lines = lines
        self.chunks: list[Chunk] = []
        self.last = 0  # the last line an emitted chunk holds; chunks come out in line order

    def emit(self, start: int, end: int, kind: str, symbol: str | None) -> None:
        if kind == "code":
            # A comment after `end`, as in `def y; end # :nodoc:`, starts on a line the
            # method already holds. Start after it, so no line is in two chunks.
            start = max(start, self.last + 1)
            if start > end:
                return
        self.chunks.extend(span_chunks(self.path, self.lines, start, end, kind, symbol=symbol))
        self.last = max(self.last, end)

    def flush(self, group: _Group, owner: str | None) -> None:
        if group.start is not None:
            self.emit(group.start, group.end, "code", owner)
            group.start = group.end = None

    def add(self, group: _Group, node: Node, owner: str | None) -> None:
        start, end = _start(node), _end(node)
        if group.start is not None and (start <= group.end or not over_cap(self.lines, group.start, end)):
            group.add(start, end)  # it fits, or it shares a line with the group
            return
        self.flush(group, owner)
        if over_cap(self.lines, start, end):
            self.oversized(node, owner)
        else:
            group.add(start, end)

    def oversized(self, node: Node, owner: str | None) -> None:
        """One statement over the caps: group its block's children, or use line windows."""
        block = node.child_by_field_name("block") if node.type == "call" else None
        body = block.child_by_field_name("body") if block is not None else None
        if body is not None and body.named_children:
            group = _Group()
            group.add(_start(node), _start(block))  # the call's own lines, through `do`
            for child in _statements(block, body):
                self.add(group, child, owner)
            self.flush(group, owner)
        else:
            self.emit(_start(node), _end(node), "code", owner)

    def definition(self, node: Node) -> Node | None:
        """The method a statement defines, when the statement is a method chunk.

        A call with no block around one method, such as `private def x` or `memoize def x`,
        puts no block between the method and its class, so the method is still a chunk.
        """
        # NOTE: a `def` inside a class-level `if`/`unless` is not returned here; `body` descends
        # into the conditional instead (see `holds_method`). The single-line form, as in
        # `if x; def y; end; end`, and the modifier form, `def y; end if x`, stay in a code chunk.
        if node.type in ("method", "singleton_method"):
            return node
        if node.type == "call" and node.child_by_field_name("block") is None:
            arguments = node.child_by_field_name("arguments")
            inner = arguments.named_children if arguments is not None else []
            if len(inner) == 1 and inner[0].type in ("method", "singleton_method"):
                return inner[0]
        return None

    def branches(self, node: Node) -> list[tuple[int, int, list[Node]]]:
        """Each branch of an `if` or `unless`: its header line span and its statements.

        `elsif` and `else` are branches too, so all of them are treated the same.
        """
        result = []
        branch: Node | None = node
        while branch is not None:
            if branch.type == "else":
                result.append((_start(branch), _start(branch), list(branch.named_children)))
                break
            condition = branch.child_by_field_name("condition")
            consequence = branch.child_by_field_name("consequence")
            statements = _statements(branch, consequence)
            if consequence is None:  # comments of an empty branch hang on the branch node
                alternative = branch.child_by_field_name("alternative")
                before = alternative.start_byte if alternative is not None else branch.end_byte
                statements = [s for s in statements if s.start_byte < before]
            result.append((_start(branch), _end(condition), statements))
            branch = branch.child_by_field_name("alternative")
        return result

    def holds_method(self, node: Node) -> bool:
        """True when an `if` or `unless` holds a method chunk in any branch, at any depth.

        A method that shares its branch's header line, as in `if x; def y; end; end`, does
        not count: that whole conditional stays one statement, as before.
        """
        if node.type not in ("if", "unless") or _end(node) == _start(node):
            return False
        found = False
        for _, header_end, statements in self.branches(node):
            for statement in statements:
                if self.definition(statement) is not None:
                    if _start(statement) <= header_end:
                        return False
                    found = True
                elif statement.type in ("if", "unless") and self.holds_method(statement):
                    found = True
        return found

    def conditional(self, node: Node, start: int, owner: str | None, singleton: bool) -> None:
        """An `if` or `unless` that holds a method: a code chunk per header line, then each body.

        The closing `end` belongs to no chunk.
        """
        for index, (header_start, header_end, statements) in enumerate(self.branches(node)):
            self.emit(start if index == 0 else header_start, header_end, "code", owner)
            self.body(statements, owner, singleton)

    def own_line(self, comment: Node) -> bool:
        """True when nothing but spaces comes before the comment on its line."""
        return not self.lines[comment.start_point[0]][: comment.start_point[1]].strip()

    def leading(self, comments: list[Node], node: Node) -> list[Node]:
        """The run of whole-line comments directly above `node`, with no blank line."""
        run: list[Node] = []
        below = _start(node)
        for comment in reversed(comments):
            if _end(comment) != below - 1 or not self.own_line(comment):
                break
            run.append(comment)
            below = _start(comment)
        return run[::-1]

    def method_symbol(self, method: Node, owner: str | None, singleton: bool) -> str:
        name = _name(method)
        if method.type == "singleton_method":
            target = method.child_by_field_name("object").text.decode("utf-8", "replace")
            # `def self.x`, and `def Invoice.x` inside Invoice, belong to the owner.
            if target == "self" or (owner and target == owner.rsplit("::", 1)[-1]):
                target = owner
            return f"{target}.{name}" if target else name
        return f"{owner}{'.' if singleton else '#'}{name}" if owner else name

    def body(self, statements: list[Node], owner: str | None, singleton: bool) -> None:
        """The statements of a file, class, module, or `class << self` body."""
        group = _Group()
        comments: list[Node] = []
        header = owner is None  # magic comments live in the file's first comment block
        for node in statements:
            if node.type == "comment":
                if header and _MAGIC.match(node.text):
                    continue
                comments.append(node)
                continue
            header = False
            method = self.definition(node)
            is_namespace = node.type in ("class", "module")
            is_conditional = method is None and self.holds_method(node)
            if (method is not None or is_namespace or is_conditional) and (group.start is None or _start(node) > group.end):
                attached = self.leading(comments, node)
                for comment in comments[: len(comments) - len(attached)]:
                    self.add(group, comment, owner)
                comments = []
                self.flush(group, owner)
                start = _start(attached[0]) if attached else _start(node)
                if method is not None:
                    self.emit(start, _end(node), "method", self.method_symbol(method, owner, singleton))
                elif is_conditional:
                    self.conditional(node, start, owner, singleton)
                else:
                    self.namespace(node, start, owner)
                continue
            for comment in comments:
                self.add(group, comment, owner)
            comments = []
            if node.type == "singleton_class":
                self.flush(group, owner)
                value = node.child_by_field_name("value").text.decode("utf-8", "replace")
                inner = owner if value == "self" else value  # `class << B` holds methods of B
                self.body(_statements(node, node.child_by_field_name("body")), inner, singleton=True)
            elif node.type == "identifier" and node.text in VISIBILITY_LINES:
                continue  # a bare `private` line belongs to no chunk
            else:
                self.add(group, node, owner)
        for comment in comments:
            self.add(group, comment, owner)
        self.flush(group, owner)

    def namespace(self, node: Node, start: int, owner: str | None) -> None:
        """A class or module: a head chunk for its leading statements, then its body."""
        name = _name(node)
        # `class ::Invoice` names a top-level class, whatever encloses it.
        prefix = [owner] if owner and not name.startswith("::") else []
        qualified = "::".join(prefix + name.removeprefix("::").split("::"))
        statements = _statements(node, node.child_by_field_name("body"))

        stop = next(
            (
                index
                for index, statement in enumerate(statements)
                if statement.type in ("class", "module", "singleton_class")
                or self.definition(statement)
                or self.holds_method(statement)
            ),
            len(statements),
        )
        if stop < len(statements):
            comments_above = [s for s in statements[:stop] if s.type == "comment"]
            stop -= len(self.leading(comments_above, statements[stop]))

        if not statements or _end(node) == _start(node):
            # An empty or one-line class, such as `class PaymentError < StandardError; end`,
            # is a complete definition: one head chunk for all of it.
            self.emit(start, _end(node), node.type, qualified)
            return

        header = [node.child_by_field_name(field) for field in ("name", "superclass")]
        head_end = max(_end(child) for child in header if child is not None)
        taken = 0
        for statement in statements[:stop]:
            if over_cap(self.lines, start, _end(statement)):
                break
            head_end = max(head_end, _end(statement))
            taken += 1
        if taken < len(statements):
            # The next statement owns its first line, even one it shares with the head, as in
            # `class Foo; def y`, so no line lands in two chunks.
            head_end = min(head_end, _start(statements[taken]) - 1)
        # A head that is only the opening line, such as a bare `module Billing` or one with a
        # trailing comment, is no chunk. One with a statement on it, as in `class Foo; attr_reader :x`, is.
        on_head = any(s.type != "comment" and _end(s) <= head_end for s in statements[:taken])
        if on_head or head_end > _start(node) or start < _start(node):
            self.emit(start, head_end, node.type, qualified)
        self.body(statements[taken:], qualified, singleton=False)

    def run(self, root: Node) -> list[Chunk]:
        self.body(root.named_children, None, singleton=False)
        return self.chunks


def ruby_chunks(path: str, lines: list[str]) -> list[Chunk]:
    """Split Ruby on its syntax tree. A file the parser cannot handle uses line windows."""
    try:
        tree = _ruby_parser().parse("\n".join(lines).encode("utf-8"))
        chunks = _RubyChunker(path, lines).run(tree.root_node)
    except Exception:  # noqa: BLE001, a bad file must not stop the index run
        chunks = []
    if not chunks:
        # NOTE: tree-sitter tolerates broken code, so this fallback is rare. It keeps
        # a file searchable when the parser raises or finds no statement at all.
        chunks = windows(path, lines, 1, len(lines), "text")
    return chunks


def chunk_file(path: str, text: str) -> list[Chunk]:
    """Split one file by its name: Ruby, Markdown, or line windows for anything else."""
    lines = split_lines(text)
    name = os.path.basename(path).lower()
    if name in RUBY_NAMES or name.endswith(RUBY_SUFFIXES):
        return ruby_chunks(path, lines)
    if name.endswith(MARKDOWN_SUFFIXES):
        return markdown_chunks(path, lines)
    return windows(path, lines, 1, len(lines), "text")


def _header(chunk: Chunk) -> list[str]:
    header = [f"path: {chunk.path}"]
    if chunk.symbol:
        header.append(f"symbol: {chunk.symbol}")
    if chunk.heading:
        header.append(f"section: {chunk.heading}")
    return header


def situated_text(chunk: Chunk) -> str:
    """The text the embedding model reads: a path line, a symbol or section line, then the raw lines."""
    return "\n".join(_header(chunk)) + "\n\n" + chunk.text


WORD = re.compile(r"[^\W_]+")  # a run of letters and digits; the keyword query uses the same rule
_CASE_CHANGE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def _words(name: str) -> list[str]:
    """`Billing::InvoiceTotal#compute_total` as billing, invoice, total, compute, total."""
    return [word.lower() for run in WORD.findall(name) for word in _CASE_CHANGE.split(run) if word]


def keyword_text(chunk: Chunk) -> str:
    """The text keyword search reads: the situated text, plus the header's names as plain words.

    FTS5 keeps `InvoiceTotal` as one token, so "invoice total" finds it only through the words
    line. Only the header is split; names inside the body stay whole.
    """
    names = (os.path.splitext(chunk.path)[0], chunk.symbol or "", chunk.heading or "", chunk.kind)
    words = " ".join(word for name in names for word in _words(name))
    return "\n".join([*_header(chunk), f"words: {words}"]) + "\n\n" + chunk.text
