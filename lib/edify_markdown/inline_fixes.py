"""Inline markdown fixes for backticks and references.

Handles escaping triple backticks in inline text and wrapping dunder references
in backticks.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable, Iterator
from re import Match
from typing import Final

from edify_markdown.parsing import iter_fence_state, parse_fence, strip_quote


def fix_dunder_references(line: str) -> str:
    """Wrap __name__.py in backticks within headings."""
    if line.startswith("#"):
        # Negative lookbehind/lookahead to avoid double-wrapping
        line = re.sub(r"(?<!`)(__[A-Za-z0-9_]+__(\.py)?)(?!`)", r"`\1`", line)
    return line


def find_inline_code_spans(line: str) -> list[tuple[int, int]]:
    """Find all inline code spans according to CommonMark specification.

    Returns list of (start, end) tuples marking protected regions.

    DESIGN DECISION (2026-01-06):
    Spans delimited by 1-2 backticks are always protected. A span with 3+
    backtick delimiters is protected only when its content holds no backtick
    and no word character follows its closing run (```inline```, not
    ```x```y); otherwise it is IGNORED.

    Rationale:
    - Single/double backtick spans like `code` and ``code`` are legitimate
      inline code that should be preserved
    - Triple+ backtick sequences like ```python are fence markers that should
      be escaped by escape_inline_backticks() to prevent them from being
      interpreted as block delimiters
    - A ```...``` span whose content holds backticks is almost always
      fence markers in markdown about markdown, so it stays escapable; one
      with plain content is valid inline code and passes through unchanged

    CommonMark inline code span rules:
    - A backtick string is a run of one or more backtick characters
    - An opening delimiter is a backtick string not followed by another backtick
    - A closing delimiter is a backtick string not preceded by another backtick
    - A code span begins with opening delimiter and ends with closing delimiter
      of equal length
    - Backtick strings are atomic and cannot be split
    """
    spans = []
    i = 0

    while i < len(line):
        # A backslash-escaped backtick is literal, not a delimiter
        if line[i] == "\\":
            i += 2
            continue
        if line[i] != "`":
            i += 1
            continue

        # Count the opening backtick string
        start_pos = i
        while i < len(line) and line[i] == "`":
            i += 1
        delimiter_len = i - start_pos

        # Search for closing backtick string of EXACT same length
        close_end = _find_closing_delimiter(line, i, delimiter_len)
        if close_end is not None and (
            delimiter_len <= 2 or _is_plain_long_span(line, i, close_end, delimiter_len)
        ):
            spans.append((start_pos, close_end))
            i = close_end
        # Otherwise the opening backticks are literal text, and i is already
        # past them (CommonMark: backtick strings are atomic)

    return spans


def _is_plain_long_span(
    line: str, content_start: int, close_end: int, delimiter_len: int
) -> bool:
    """Tell a 3+ backtick inline span from two fence markers in prose.

    A span has no backtick in its content and no word character right after
    its closing run (```python and ```javascript are two markers).
    """
    content = line[content_start : close_end - delimiter_len]
    return "`" not in content and not line[close_end : close_end + 1].isalnum()


def _find_closing_delimiter(line: str, pos: int, length: int) -> int | None:
    """Return the end of the first backtick run of exactly length from pos."""
    while pos < len(line):
        if line[pos] != "`":
            pos += 1
            continue
        run_start = pos
        while pos < len(line) and line[pos] == "`":
            pos += 1
        if pos - run_start == length:
            return pos
    return None


def _escape_triple_backticks_in_line(line: str) -> str:
    r"""Escape triple backticks in a line (outside protected spans).

    Returns line with triple backticks wrapped in double backticks.

    Handles partial already-escaped patterns at boundaries:
    - `` `{3,}\w* `` - complete already-escaped pattern
    - ^\s*`{3,}\w* `` - tail end of already-escaped pattern after whitespace
    """
    # Pattern matches:
    # 1. `` (`{3,}\w*) `` - complete already-escaped (keep as-is)
    # 2. ^\s*(`{3,}\w*) `` - tail of already-escaped after whitespace (keep as-is)
    # 3. (`{3,})(\w*) - unescaped (wrap it)
    pattern = r"`` (`{3,}\w*) ``|^\s*(`{3,}\w*) ``|(`{3,})(\w*)"

    def replacer(m: Match[str]) -> str:
        if m.group(1) or m.group(2):  # Already escaped (complete or tail)
            return m.group(0)
        # Unescaped - wrap it
        return f"`` {m.group(3)}{m.group(4)} ``"

    return re.sub(pattern, replacer, line)


def escape_inline_backticks(lines: list[str]) -> list[str]:
    """Escape triple backticks when they appear inline in text.

    Wraps ```language and ``` with double backticks (`` ``` ``) to prevent
    them from being interpreted as code fence markers by markdown parsers.

    - Skips fence lines (backtick or tilde, also inside block quotes)
    - Skips content inside code blocks
    - Protects content inside inline code spans (`` `...` `` and ``` ``...`` ```),
      including spans wrapped across lines
    - Idempotent: won't re-escape already escaped backticks
    """
    fence_state = iter_fence_state(lines)
    escaped = map_outside_wrapped(lines, _escape_outside_spans)
    return [
        line if fenced else new
        for (line, fenced), new in zip(fence_state, escaped, strict=True)
    ]


def map_outside_wrapped(lines: list[str], fn: Callable[[str], str]) -> list[str]:
    """Apply fn to each line's text outside spans wrapped across lines.

    fn must return "" for "".
    """
    return [
        "".join(text if wrapped else fn(text) for text, wrapped in pieces)
        for pieces in split_wrapped_spans(lines)
    ]


def _escape_outside_spans(text: str) -> str:
    """Escape triple backticks in text, leaving its inline code spans intact."""
    return map_spans(text, _escape_triple_backticks_in_line, str)


def map_spans(
    text: str, gap_fn: Callable[[str], str], span_fn: Callable[[str], str]
) -> str:
    """Rebuild text, passing each inline code span to span_fn and the rest to gap_fn.

    gap_fn is called on every gap, empty ones included, and must return "" for "".
    """
    parts = []
    pos = 0
    for start, end in find_inline_code_spans(text):
        parts.append(gap_fn(text[pos:start]))
        parts.append(span_fn(text[start:end]))
        pos = end
    parts.append(gap_fn(text[pos:]))
    return "".join(parts)


def split_wrapped_spans(lines: list[str]) -> list[list[tuple[str, bool]]]:
    """Cut each line where a code span wrapped across lines starts or ends.

    Returns, per line, its pieces in order, each flagged True when it lies
    inside a span that crosses a line break. Spans pair within a paragraph,
    which ends at a blank line, a fence, or a line opening another block.
    """
    pieces: list[list[tuple[str, bool]]] = []
    for paragraph in _paragraphs(lines):
        text = "".join(paragraph)
        if "`" not in text:
            pieces.extend([(line, False)] for line in paragraph)
            continue
        wrapped = [
            (start, end)
            for start, end in find_inline_code_spans(text)
            if "\n" in text[start:end]
        ]
        offset = 0
        for line in paragraph:
            end_of_line = offset + len(line)
            inner = {p for span in wrapped for p in span if offset < p < end_of_line}
            cuts = sorted({offset, end_of_line, *inner})
            pieces.append(
                [
                    (text[a:b], any(s <= a < e for s, e in wrapped))
                    for a, b in itertools.pairwise(cuts)
                ]
            )
            offset = end_of_line
    return pieces


def _paragraphs(lines: list[str]) -> Iterator[list[str]]:
    """Group lines into runs a code span may wrap across."""
    group: list[str] = []
    for line in lines:
        if group and _breaks_paragraph(group[-1], line):
            yield group
            group = []
        group.append(line)
    if group:
        yield group


def _breaks_paragraph(previous: str, line: str) -> bool:
    """Tell whether line starts a new run after previous."""
    previous_depth, previous_content = strip_quote(previous)
    depth, content = strip_quote(line)
    if previous_depth != depth:
        return True
    if parse_fence(previous) or parse_fence(line):
        return True
    if not previous_content.strip() or not content.strip():
        return True
    return bool(
        _SINGLE_LINE_BLOCK.match(previous_content) or _BLOCK_START.match(content)
    )


# Heading or table row: a following line cannot continue it
_SINGLE_LINE_BLOCK: Final = re.compile(r"\s*#{1,6}(?:\s|$)|\s*\|")
# List item, heading or table row: each opens a block of its own
_BLOCK_START: Final = re.compile(
    rf"\s*(?:[-*+]|\d+[.)])\s|{_SINGLE_LINE_BLOCK.pattern}"
)
