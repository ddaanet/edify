"""Segment parsing for markdown processing.

Splits markdown documents into processable and protected segments (code blocks,
YAML prologs, etc.) to allow targeted fixes without corrupting protected
content.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Callable, Iterator
from dataclasses import dataclass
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
    lines: list[str], start_idx: int, opener: Fence
) -> tuple[list[Segment], int]:
    """Parse fenced code block starting at index.

    Returns:
        (segments, new_index)
    """
    fence_lines, end_idx = find_fenced_block_end(lines, start_idx, opener)

    # Markdown blocks are processable, others are protected
    processable = opener.info == "markdown"

    if not processable or len(fence_lines) <= 2:
        return (
            [
                Segment(
                    processable=processable,
                    language=opener.info,
                    lines=fence_lines,
                    start_line=end_idx - len(fence_lines),
                )
            ],
            end_idx,
        )

    # Recursive parsing for markdown blocks
    inner_content = fence_lines[1:-1]
    inner_start_line = (end_idx - len(fence_lines)) + 1

    inner_segments = parse_segments(inner_content)
    for seg in inner_segments:
        seg.start_line += inner_start_line

    return (
        [
            Segment(
                processable=True,
                language=opener.info,
                lines=[fence_lines[0]],
                start_line=end_idx - len(fence_lines),
            ),
            *inner_segments,
            Segment(
                processable=True,
                language=opener.info,
                lines=[fence_lines[-1]],
                start_line=end_idx - 1,
            ),
        ],
        end_idx,
    )


def _collect_plain_text(
    lines: list[str], start_idx: int, openers: FenceOpeners
) -> tuple[list[str], int]:
    """Collect plain text until next fence or YAML prolog.

    Returns:
        (text_lines, new_index)
    """
    text_lines: list[str] = []
    i = start_idx
    while i < len(lines):
        stripped = lines[i].strip()
        if text_lines and openers.at(i):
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


def parse_segments(lines: list[str]) -> list[Segment]:
    """Parse document into segments (processable vs protected)."""
    if not lines:
        return []

    segments: list[Segment] = []
    openers = FenceOpeners(lines)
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
        fence = openers.at(i)
        if fence:
            new_segments, next_idx = _parse_fenced_block(lines, i, fence)
            segments.extend(new_segments)
            i = next_idx
            continue

        # Collect plain text
        text_lines, next_idx = _collect_plain_text(lines, i, openers)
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


def parse_fence(line: str) -> Fence | None:
    """Read a fence line (backtick or tilde), seen through any `>` prefixes.

    CommonMark 0.31.2 §4.5: at most three spaces of indentation, counted after
    the block-quote marker and the one space that belongs to it. A tab in the
    indentation is not counted as up to three spaces: it disqualifies the line.
    """
    fence = _read_fence(line)
    return fence if fence and not fence.indent else None


class FenceOpeners:
    """Tell which lines of a document open a fenced block.

    The fixer does not track list-item content columns, so it cannot tell a
    fence nested in a list item from an indented code line. A fence line
    indented up to three spaces opens a block as CommonMark says. One indented
    deeper, or by a tab, opens a block only when a closing fence with the very
    same indentation follows, before the opener's block quote ends and before
    any fence line indented up to three spaces, `>` markers included (a
    `    > ```` line is the block's content, not a barrier): an unpaired indented
    `~~~~~~^^^` traceback line stays text, and so does a stray indented fence
    whose only match lies inside a later block, while a fence pair in a nested
    list item stays protected.

    Each line is read once, and the closer search is a lookup, so a document
    of many unpaired indented fence lines is not rescanned for each of them.
    """

    def __init__(self, lines: list[str]) -> None:
        """Read every line of lines once and index the indented closers."""
        self._fences = [_read_fence(line) for line in lines]
        self._quote_ends = _next_index_below([quote_depth(line) for line in lines])
        self._next_shallow = [len(lines)] * len(lines)
        for i in reversed(range(len(lines) - 1)):
            after = self._fences[i + 1]
            barrier = (
                after is not None
                and not after.indent
                and _SHALLOW_INDENT.fullmatch(_leading(lines[i + 1])) is not None
            )
            self._next_shallow[i] = i + 1 if barrier else self._next_shallow[i + 1]
        # Bare indented fences by (quote depth, indent, char), in line order
        found: dict[tuple[int, str, str], list[int]] = {}
        lengths: dict[tuple[int, str, str], list[int]] = {}
        for i, fence in enumerate(self._fences):
            if fence and fence.indent and fence.info is None:
                key = (fence.quote_depth, fence.indent, fence.char)
                found.setdefault(key, []).append(i)
                lengths.setdefault(key, []).append(fence.length)
        self._closers = {
            key: (found[key], lengths[key], _next_index_above(lengths[key]))
            for key in found
        }

    def at(self, i: int) -> Fence | None:
        """Read line i as the opener of a fenced block, if it opens one."""
        opener = self._fences[i]
        if not opener or not opener.indent:
            return opener
        key = (opener.quote_depth, opener.indent, opener.char)
        found, lengths, longer = self._closers.get(key, ([], [], []))
        p = bisect_right(found, i)
        # Closers between p and longer[p] are no longer than p's: skip them all
        bound = min(self._quote_ends[i], self._next_shallow[i])
        while p < len(found) and found[p] < bound and lengths[p] < opener.length:
            p = longer[p]
        return opener if p < len(found) and found[p] < bound else None


def _leading(line: str) -> str:
    """Return the spaces and tabs a line starts with, before any `>` marker."""
    return line[: len(line) - len(line.lstrip(" \t"))]


def _next_index_below(values: list[int]) -> list[int]:
    """For each index, the first later index holding a smaller value, else len."""
    result = [len(values)] * len(values)
    stack: list[int] = []
    for i in reversed(range(len(values))):
        while stack and values[stack[-1]] >= values[i]:
            stack.pop()
        if stack:
            result[i] = stack[-1]
        stack.append(i)
    return result


def _next_index_above(values: list[int]) -> list[int]:
    """For each index, the first later index holding a larger value, else len."""
    return _next_index_below([-value for value in values])


def _read_fence(line: str) -> Fence | None:
    """Read a fence line at any indentation; ``indent`` is set past three spaces."""
    depth, content = strip_quote(line)
    if depth and content.startswith(" "):
        content = content[1:]
    match = _FENCE.match(content)
    if not match:
        return None
    indent, marker, info = match.groups()
    if _SHALLOW_INDENT.fullmatch(indent):
        indent = ""
    return Fence(depth, marker[0], len(marker), info.strip() or None, indent)


def iter_fence_state(lines: list[str]) -> Iterator[tuple[str, bool]]:
    """Yield each line with whether it opens, closes or lies inside a fenced block."""
    openers = FenceOpeners(lines)
    i = 0
    while i < len(lines):
        opener = openers.at(i)
        if not opener:
            yield lines[i], False
            i += 1
            continue
        block, i = find_fenced_block_end(lines, i, opener)
        for line in block:
            yield line, True


def find_fenced_block_end(
    lines: list[str], start_idx: int, opener: Fence
) -> tuple[list[str], int]:
    """Collect a fenced block from its opener through its closing fence.

    The block closes on a fence that ``closes`` the opener; any other fence
    line, one carrying an info string or another indentation included, is
    content. A block opened
    inside a block quote ends where the quote does, closed or not.

    Returns:
        (block_lines, end_index)
    """
    fence_lines = [lines[start_idx]]
    i = start_idx + 1
    while i < len(lines):
        line = lines[i]
        if quote_depth(line) < opener.quote_depth:
            break
        fence_lines.append(line)
        i += 1
        fence = _read_fence(line)
        if fence and fence.closes(opener):
            break
    return fence_lines, i


def quote_depth(line: str) -> int:
    """Count the block-quote markers that prefix a line."""
    return strip_quote(line)[0]


def strip_quote(line: str) -> tuple[int, str]:
    """Split a line into its block-quote depth and the content after the markers."""
    content = _QUOTE_PREFIX.sub("", line, count=1)
    return line[: len(line) - len(content)].count(">"), content


_QUOTE_PREFIX: Final = re.compile(r"^(?:[ \t]*>)*")
_FENCE: Final = re.compile(r"([ \t]*)(`{3,}|~{3,})(.*)$")
_SHALLOW_INDENT: Final = re.compile(r" {0,3}")


class Fence(NamedTuple):
    """A fence line: block-quote depth, marker character and length, info.

    ``indent`` is empty for the up to three spaces CommonMark allows, else the
    deeper indentation verbatim (see ``FenceOpeners``).
    """

    quote_depth: int
    char: str
    length: int
    info: str | None
    indent: str = ""

    def closes(self, opener: Fence) -> bool:
        """Tell whether this fence closes the block the opener opened.

        CommonMark 0.31.2 §4.5: a closing fence is bare, of the opener's
        character and at least the opener's length; here it must also sit at
        the opener's block-quote depth and indentation.
        """
        return (
            self.info is None
            and self.quote_depth == opener.quote_depth
            and self.indent == opener.indent
            and self.char == opener.char
            and self.length >= opener.length
        )
