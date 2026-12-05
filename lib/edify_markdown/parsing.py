"""Segment parsing for markdown processing.

Splits markdown documents into processable and protected segments (code blocks,
YAML prologs, etc.) to allow targeted fixes without corrupting protected
content.
"""

from __future__ import annotations

from collections.abc import Callable

from edify_markdown.fences import (
    Container,
    FencedBlock,
    Segment,
    _try_parse_yaml_prolog,
    find_fenced_blocks,
)


def _parse_fenced_block(
    lines: list[str], start_idx: int, block: FencedBlock
) -> list[Segment]:
    """Split a fenced block into segments.

    Only the content of a markdown block is processable, read in the containers
    the block sits in. Its fence lines, and any other block, are protected.
    """
    info = block.opener.info
    if info != "markdown":
        return [_protected(lines, start_idx, block.end, info)]

    inner_start = start_idx + 1
    inner_end = block.end - block.closed
    content = parse_segments(lines[inner_start:inner_end], block.opener.containers)
    for segment in content:
        segment.start_line += inner_start
    head = _protected(lines, start_idx, inner_start, info)
    # An unclosed block has no closing fence line
    tail = [_protected(lines, inner_end, block.end, info)] if block.closed else []
    return [head, *content, *tail]


def _protected(lines: list[str], start: int, end: int, info: str | None) -> Segment:
    """Make the protected segment of lines[start:end], a fenced block's part."""
    return Segment(
        processable=False, language=info, lines=lines[start:end], start_line=start
    )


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
