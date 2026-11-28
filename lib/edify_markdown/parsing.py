"""Segment parsing for markdown processing.

Splits markdown documents into processable and protected segments (code blocks,
YAML prologs, etc.) to allow targeted fixes without corrupting protected
content.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import NamedTuple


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
    language = opener.info
    fence_lines, end_idx = find_fenced_block_end(lines, start_idx, opener)

    # Markdown blocks are processable, others are protected
    processable = language == "markdown"

    if not processable or len(fence_lines) <= 2:
        return (
            [
                Segment(
                    processable=processable,
                    language=language,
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
                language=language,
                lines=[fence_lines[0]],
                start_line=end_idx - len(fence_lines),
            ),
            *inner_segments,
            Segment(
                processable=True,
                language=language,
                lines=[fence_lines[-1]],
                start_line=end_idx - 1,
            ),
        ],
        end_idx,
    )


def _collect_plain_text(lines: list[str], start_idx: int) -> tuple[list[str], int]:
    """Collect plain text until next fence or YAML prolog.

    Returns:
        (text_lines, new_index)
    """
    text_lines: list[str] = []
    i = start_idx
    while i < len(lines):
        stripped = lines[i].strip()
        if text_lines and parse_fence(lines[i]):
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
        fence = parse_fence(line)
        if fence:
            new_segments, next_idx = _parse_fenced_block(lines, i, fence)
            segments.extend(new_segments)
            i = next_idx
            continue

        # Collect plain text
        text_lines, next_idx = _collect_plain_text(lines, i)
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
    """Read a fence line (backtick or tilde), seen through any `>` prefixes."""
    match = re.match(r"^((?:[ \t]*>)*)[ \t]*(`{3,}|~{3,})(.*)$", line.rstrip("\n"))
    if not match:
        return None
    prefix, marker, info = match.groups()
    return Fence(prefix.count(">"), marker[0], len(marker), info.strip() or None)


def find_fenced_block_end(
    lines: list[str], start_idx: int, opener: Fence
) -> tuple[list[str], int]:
    """Collect a fenced block from its opener, tracking same-marker nesting.

    A fence of the opener's marker with an info string opens a nested block,
    a bare one closes. A block opened inside a block quote ends where the
    quote does, closed or not.

    Returns:
        (block_lines, end_index)
    """
    fence_lines = [lines[start_idx]]
    depth = 1
    i = start_idx + 1
    while i < len(lines):
        line = lines[i]
        if quote_depth(line) < opener.quote_depth:
            break
        fence_lines.append(line)
        i += 1
        fence = parse_fence(line)
        if fence and fence[:3] == opener[:3]:
            depth += 1 if fence.info else -1
            if depth == 0:
                break
    return fence_lines, i


def quote_depth(line: str) -> int:
    """Count the block-quote markers that prefix a line."""
    match = re.match(r"(?:[ \t]*>)*", line)
    return match.group().count(">") if match else 0


class Fence(NamedTuple):
    """A fence line: block-quote depth, marker character and length, info."""

    quote_depth: int
    char: str
    length: int
    info: str | None
