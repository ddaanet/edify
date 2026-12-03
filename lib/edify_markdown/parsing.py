"""Segment parsing for markdown processing.

Splits markdown documents into processable and protected segments (code blocks,
YAML prologs, etc.) to allow targeted fixes without corrupting protected
content.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from heapq import heappop, heappush
from typing import Final, NamedTuple


def _try_parse_yaml_prolog(
    lines: list[str], start_idx: int
) -> tuple[Segment | None, int]:
    """Try to parse YAML prolog starting at index.

    Returns:
        (segment or None, new_index)
    """
    prolog_lines = [lines[start_idx]]
    j = start_idx + 1
    has_key_value = False
    found_closing = False

    # Check if next line exists and is not blank (immediate content required)
    if not (j < len(lines) and lines[j].strip()):
        return None, start_idx

    while j < len(lines):
        current_line = lines[j]
        current_stripped = current_line.strip()

        if not current_stripped:
            # Blank line inside - not a valid prolog
            return None, start_idx

        if current_stripped == "---":
            prolog_lines.append(current_line)
            found_closing = True
            j += 1
            break

        if re.match(r"^[a-zA-Z_][\w-]*:", current_stripped):
            has_key_value = True

        prolog_lines.append(current_line)
        j += 1

    if found_closing and has_key_value:
        return (
            Segment(
                processable=False,
                language="yaml-prolog",
                lines=prolog_lines,
                start_line=start_idx,
            ),
            j,
        )
    return None, start_idx


def _parse_fenced_block(
    lines: list[str], start_idx: int, block: FencedBlock
) -> list[Segment]:
    """Split a fenced block into segments.

    Only the content of a markdown block is processable, read in the containers
    the block sits in. Its fence lines, and any other block, are protected.
    """
    info = block.opener.info

    def protected(start: int, end: int) -> Segment:
        return Segment(
            processable=False, language=info, lines=lines[start:end], start_line=start
        )

    if info != "markdown":
        return [protected(start_idx, block.end)]

    inner_start = start_idx + 1
    inner_end = block.end - 1 if block.closed else block.end
    segments = [protected(start_idx, inner_start)]
    for segment in parse_segments(
        lines[inner_start:inner_end], block.opener.containers
    ):
        segment.start_line += inner_start
        segments.append(segment)
    if block.closed:
        segments.append(protected(inner_end, block.end))
    return segments


def _collect_plain_text(
    lines: list[str], start_idx: int, blocks: dict[int, FencedBlock]
) -> tuple[list[str], int]:
    """Collect plain text until next fence or YAML prolog.

    Returns:
        (text_lines, new_index)
    """
    text_lines: list[str] = []
    i = start_idx
    while i < len(lines):
        stripped = lines[i].strip()
        if text_lines and i in blocks:
            break
        if (
            text_lines
            and stripped == "---"
            and i + 1 < len(lines)
            and lines[i + 1].strip()
        ):
            break
        text_lines.append(lines[i])
        i += 1
    return text_lines, i


@dataclass
class Segment:
    """A segment of markdown document (processable or protected)."""

    processable: bool
    language: str | None
    lines: list[str]
    start_line: int


def flatten_segments(segments: list[Segment]) -> list[str]:
    """Flatten segments back into a list of lines."""
    result: list[str] = []
    for segment in segments:
        result.extend(segment.lines)
    return result


def apply_fix_to_segments(
    segments: list[Segment],
    fix_fn: Callable[[list[str]], list[str]],
) -> list[Segment]:
    """Apply a fix function to processable segments only.

    Args:
        segments: List of segments to process
        fix_fn: Function that takes list[str] and returns list[str]

    Returns:
        New list of segments with fix applied to processable ones only

    Note: Protected segments (processable=False) are returned unchanged,
    regardless of their language or content. This includes bare fences,
    code blocks, YAML prologs, and markdown blocks.
    """
    result = []
    for segment in segments:
        if segment.processable:
            fixed_lines = fix_fn(segment.lines)
            result.append(
                Segment(
                    processable=segment.processable,
                    language=segment.language,
                    lines=fixed_lines,
                    start_line=segment.start_line,
                )
            )
        else:
            result.append(segment)
    return result


def parse_segments(
    lines: list[str], containers: tuple[Container, ...] = ()
) -> list[Segment]:
    """Parse document into segments (processable vs protected).

    containers are the ones open around lines, when lines are part of a document.
    """
    if not lines:
        return []

    segments: list[Segment] = []
    blocks = find_fenced_blocks(lines, containers)
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Try to parse YAML prolog
        if stripped == "---":
            prolog_segment, next_idx = _try_parse_yaml_prolog(lines, i)
            if prolog_segment:
                segments.append(prolog_segment)
                i = next_idx
                continue

        # Try to parse fenced block
        block = blocks.get(i)
        if block:
            segments.extend(_parse_fenced_block(lines, i, block))
            i = block.end
            continue

        # Collect plain text
        text_lines, next_idx = _collect_plain_text(lines, i, blocks)
        if text_lines:
            segments.append(
                Segment(
                    processable=True,
                    language=None,
                    lines=text_lines,
                    start_line=i,
                )
            )
        i = next_idx

    return segments


def iter_fence_state(lines: list[str]) -> Iterator[tuple[str, bool]]:
    """Yield each line with whether it opens, closes or lies inside a fenced block."""
    blocks = find_fenced_blocks(lines)
    end = 0
    for i, line in enumerate(lines):
        if i in blocks:
            end = blocks[i].end
        yield line, i < end


def find_fenced_blocks(
    lines: list[str], containers: tuple[Container, ...] = ()
) -> dict[int, FencedBlock]:
    """Find the fenced blocks of a document, by the index of their opening line.

    A fence indented up to three columns in its container opens a block, as
    CommonMark says. One indented deeper is indented code, or text, unless it
    pairs with a closer (see ``_pair_deep_fences``). YAML prologs hold no fence.
    """
    blocks: dict[int, FencedBlock] = {}
    deep: list[tuple[int, Fence]] = []
    i = 0
    while i < len(lines):
        containers, fence = read_line(lines[i], containers)
        end = i + 1
        if lines[i].strip() == "---":
            prolog, prolog_end = _try_parse_yaml_prolog(lines, i)
            end = prolog_end if prolog else end
        elif fence and fence.deep:
            deep.append((i, fence))
        elif fence:
            paired = _close_deep_fence(lines, i, fence, deep)
            blocks.update(paired or _pair_deep_fences(deep))
            if not paired:
                blocks[i] = find_block_end(lines, i, fence)
                end = blocks[i].end
            deep = []
        i = end
    blocks.update(_pair_deep_fences(deep))
    return blocks


def _close_deep_fence(
    lines: list[str], i: int, fence: Fence, deep: list[tuple[int, Fence]]
) -> dict[int, FencedBlock]:
    """Pair the deep fences with the fence at i, if it closes the last of them.

    A list marker in a deep block's content seems to open an item around the
    block's closer. The fence is that closer unless it opens a block of its own.

    Returns:
        The blocks the deep fences make, none if the fence closes no deep one
    """
    if not deep:
        return {}
    outer = deep[-1][1].containers
    if fence.containers[: len(outer)] != outer:
        return {}
    blocks = _pair_deep_fences([*deep, (i, fence._replace(containers=outer))])
    closed_here = any(block.end == i + 1 for block in blocks.values())
    if not closed_here or _opens_block(lines, i, fence):
        return {}
    return blocks


def _pair_deep_fences(deep: list[tuple[int, Fence]]) -> dict[int, FencedBlock]:
    """Pair the deep fences found between two blocks into blocks of their own.

    A deep fence opens a block when a bare one closes it later in the same
    container, behind the very same line prefix. So a fence pair indented by a
    tab stays protected, and an unpaired `~~~~~~^^^` traceback line stays text.
    """
    closers: dict[int, int] = {}
    # Openers still to close, shortest first, by what their closer must share
    pending: dict[tuple[Container | None, str, str], list[tuple[int, int]]] = {}
    for i, fence in deep:
        container = fence.containers[-1] if fence.containers else None
        openers = pending.setdefault((container, fence.prefix, fence.char), [])
        while fence.info is None and openers and openers[0][0] <= fence.length:
            closers[heappop(openers)[1]] = i
        heappush(openers, (fence.length, i))

    blocks: dict[int, FencedBlock] = {}
    end = 0
    for i, fence in deep:
        if i >= end and i in closers:
            end = closers[i] + 1
            blocks[i] = FencedBlock(fence, end, closed=True)
    return blocks


def find_block_end(lines: list[str], start_idx: int, opener: Fence) -> FencedBlock:
    """Find where the block opened at start_idx ends.

    CommonMark 0.31.2 §4.5: on a bare fence of the opener's character and at
    least its length, indented up to three columns in the opener's container;
    else where that container ends. Any other fence line is content.

    Beyond CommonMark, a block cut short by a line indented less than its list
    item, as a heredoc body often is, runs to its closer when one follows.
    """
    block = _find_commonmark_end(lines, start_idx, opener)
    if block.closed:
        return block
    closer = _find_closer_past_item(lines, block)
    return block if closer is None else FencedBlock(opener, closer + 1, closed=True)


def _find_closer_past_item(lines: list[str], block: FencedBlock) -> int | None:
    """Find the closer of a block that its list item's end cut short.

    A fence of the other character, or shorter than the opener, is content. The
    closer is the next other fence, if it is bare and sits in the opener's column,
    unless it opens a block of its own in a list item begun since. Deep fences in
    other columns are passed over, and so are list markers: code holds both. The
    search ends with any block quote around the opener.
    """
    opener = block.opener
    quotes = len(opener.containers)
    while quotes and opener.containers[quotes - 1].width is not None:
        quotes -= 1
    column = re.sub(r"[^ >]", " ", opener.prefix.expandtabs(4))
    containers = opener.containers
    for i in range(block.end, len(lines)):
        containers, fence = read_line(lines[i], containers)
        if containers[:quotes] != opener.containers[:quotes]:
            return None
        if not fence or fence.char != opener.char or fence.length < opener.length:
            continue
        if fence.prefix.expandtabs(4) == column:
            in_new_item = not set(containers) <= set(opener.containers)
            opens = fence.info or (in_new_item and _opens_block(lines, i, fence))
            return None if opens else i
        if not fence.deep:
            return None
    return None


def _opens_block(lines: list[str], i: int, fence: Fence) -> bool:
    """Tell whether the bare fence at i opens a block rather than closes one.

    It opens one if a fence closes it in its container, and no fence of its
    character with an info string lies between: that one opens the block closed.
    """
    block = _find_commonmark_end(lines, i, fence)
    if not block.closed:
        return False
    for line in lines[i + 1 : block.end - 1]:
        _, inner = read_line(line, fence.containers)
        if inner and inner.info and inner.char == fence.char:
            return False
    return True


def _find_commonmark_end(
    lines: list[str], start_idx: int, opener: Fence
) -> FencedBlock:
    """Find the closer in the opener's container, else that container's end."""
    for i in range(start_idx + 1, len(lines)):
        text = _expand(lines[i])
        matched, column = _match_containers(text, opener.containers)
        if matched < len(opener.containers):
            return FencedBlock(opener, i, closed=False)
        marker = text[column:].lstrip(" ")
        if (
            len(text) - column - len(marker) <= _MAX_INDENT
            and len(marker) >= opener.length
            and not marker.strip(opener.char)
        ):
            return FencedBlock(opener, i + 1, closed=True)
    return FencedBlock(opener, len(lines), closed=False)


def read_line(
    line: str, containers: tuple[Container, ...]
) -> tuple[tuple[Container, ...], Fence | None]:
    """Read a line that is not inside a fenced block.

    Args:
        line: The line, a whole one, its container prefixes included
        containers: The block quotes and list items open before it, outermost first

    Returns:
        (containers open after the line, the fence it holds, if any)

    Containers follow CommonMark 0.31.2 §5.1 and §5.2, less what needs paragraph
    state: a lazy continuation line ends its containers, and any list marker
    opens an item, even one that may not interrupt a paragraph.
    """
    text = _expand(line)
    matched, column = _match_containers(text, containers)
    opened = list(containers[:matched])
    while True:
        start = _skip_spaces(text, column)
        if start - column > _MAX_INDENT:
            break
        if text.startswith(">", start):
            opened.append(Container(None))
            column = start + 1 + text.startswith(" ", start + 1)
            continue
        item = _LIST_MARKER.match(text, start)
        if not item or _THEMATIC_BREAK.match(text, start):
            break
        # Content past four spaces is indented code, one space into the item
        content = _skip_spaces(text, item.end())
        if content == len(text) or content - item.end() > _MAX_INDENT + 1:
            content = item.end() + 1
        opened.append(Container(content - column))
        column = content

    fence = _FENCE.match(text, start)
    if not fence:
        return tuple(opened), None
    marker, info = fence.groups()
    # CommonMark bars a backtick from a backtick fence's info string. Applied only
    # after a list marker: elsewhere such a line has always opened a block here
    if marker[0] == "`" and "`" in info and text[:start].strip(" >"):
        return tuple(opened), None
    return tuple(opened), Fence(
        containers=tuple(opened),
        prefix=line[: line.index(marker)],
        char=marker[0],
        length=len(marker),
        info=info.strip() or None,
        deep=start - column > _MAX_INDENT,
    )


def _match_containers(text: str, containers: tuple[Container, ...]) -> tuple[int, int]:
    """Match a line against open containers, outermost first.

    Returns:
        (number of containers the line continues, column their content starts at)
    """
    column = 0
    for matched, container in enumerate(containers):
        start = _skip_spaces(text, column)
        if container.width is None:
            if start - column > _MAX_INDENT or not text.startswith(">", start):
                return matched, column
            column = start + 1 + text.startswith(" ", start + 1)
        elif start == len(text):
            column = start
        elif start - column >= container.width:
            column += container.width
        else:
            return matched, column
    return len(containers), column


def _expand(line: str) -> str:
    """Expand a line's tabs so that an index is a column; drop trailing space."""
    return line.expandtabs(4).rstrip()


def _skip_spaces(text: str, column: int) -> int:
    """Return the column of the first non-space at or after column."""
    while text.startswith(" ", column):
        column += 1
    return column


def strip_quote(line: str) -> tuple[int, str]:
    """Split a line into its block-quote depth and the content after the markers."""
    content = _QUOTE_PREFIX.sub("", line, count=1)
    return line[: len(line) - len(content)].count(">"), content


_QUOTE_PREFIX: Final = re.compile(r"^(?:[ \t]*>)*")
_FENCE: Final = re.compile(r"(`{3,}|~{3,})(.*)")
_LIST_MARKER: Final = re.compile(r"(?:[-+*]|\d{1,9}[.)])(?= |$)")
_THEMATIC_BREAK: Final = re.compile(r"([-*_])(?: *\1){2,} *$")
# Columns a block may be indented by in its container; more is indented code
_MAX_INDENT: Final = 3


@dataclass(frozen=True, eq=False)
class Container:
    """An open block quote or list item, distinct from any other like it.

    ``width`` is the columns a list item's content is indented by in the
    item's own container, None for a block quote.
    """

    width: int | None


class Fence(NamedTuple):
    """A fence line: the containers it sits in, marker character and length, info.

    ``prefix`` is the text before the marker. ``deep`` tells a fence indented
    past the three columns CommonMark allows.
    """

    containers: tuple[Container, ...]
    prefix: str
    char: str
    length: int
    info: str | None
    deep: bool


class FencedBlock(NamedTuple):
    """A fenced block: its opener, the index after it, whether a fence closed it."""

    opener: Fence
    end: int
    closed: bool
