"""Code block markdown fixes.

Handles nesting of markdown blocks containing inner fence markers.
"""

from __future__ import annotations

from edify_markdown.fences import (
    Container,
    Fence,
    find_block_end,
    find_fenced_blocks,
    left_containers,
    read_line,
)


def fix_markdown_code_blocks(lines: list[str]) -> list[str]:
    """Lengthen the fences of ``` blocks that contain inner ``` fences.

    Claude sometimes generates ```markdown blocks containing code examples
    with their own ``` fences. This makes the outer fences longer than any
    inner one (```` as a rule) to properly nest the content.

    Upgrades any ``` block with an info string (```markdown, ```python, ...)
    whose content holds an inner ``` block. Where the block ends is for
    ``_find_nesting_end`` to say. Runs on raw input, before segment parsing, so
    the repaired block parses as CommonMark. Every other fenced block, bare ```
    or tilde, is copied whole: no fence opens inside it.
    """
    result = []
    containers: tuple[Container, ...] = ()
    unpaired_until = 0
    i = 0

    while i < len(lines):
        line = lines[i]
        containers, fence = read_line(line, containers)
        if not fence or fence.deep:
            result.append(line)
            i += 1
            continue

        # Fences read by a search that found no end are not searched from again
        if i >= unpaired_until and _repairable(fence):
            stop, closed = _find_nesting_end(lines, i, fence)
            if closed:
                result.extend(_nest_block(lines[i:stop], fence))
                i = stop
                continue
            unpaired_until = stop
        end = find_block_end(lines, i, fence).end
        result.extend(lines[i:end])
        i = end

    return result


def _repairable(fence: Fence) -> bool:
    """Tell whether a fence may open a block to lengthen: a ``` one with an info."""
    return bool(fence.info) and fence.char == "`" and not fence.prefix.strip()


def _find_nesting_end(
    lines: list[str], start_idx: int, opener: Fence
) -> tuple[int, bool]:
    """Find where the block opened at start_idx ends, inner blocks included.

    An inner fence with an info string opens an inner block, and a bare one
    closes the innermost block. Outside any inner block, a bare fence opens one
    if ``_opens_inner_block`` says so. A fence that could not close the
    innermost block is content.

    Only a bare fence indented like the outer opener closes the outer block. It
    does so even inside an inner block, if that one's opener is indented
    otherwise. Outside any inner block, a bare fence indented otherwise opens one.

    Returns:
        (index after the closer, True) if the nesting closes; else (index after
        the last line read, False)
    """
    unclosed = [opener]
    for i in range(start_idx + 1, len(lines)):
        containers, fence = read_line(lines[i], opener.containers)
        if left_containers(containers, opener.containers):
            return i, False
        if not fence or not fence.may_close(unclosed[-1]):
            continue
        if fence.info or (
            len(unclosed) == 1
            and (
                fence.prefix != opener.prefix
                or _opens_inner_block(lines, i, fence, opener)
            )
        ):
            unclosed.append(fence)
            continue
        innermost = unclosed.pop()
        if not unclosed or innermost.prefix != fence.prefix == opener.prefix:
            return i + 1, True
    return len(lines), False


def _opens_inner_block(lines: list[str], i: int, bare: Fence, opener: Fence) -> bool:
    """Tell whether the bare fence at i opens a block inside the outer one.

    The fence is indented like the outer opener, so its column tells nothing.
    CommonMark has it close the outer block, and valid input is full of blocks
    followed by text and a bare block. So it opens one only when it does not
    look like a closer, the next fence is bare and as long as this one, its
    likely closer, and either of these holds:

    - The next fence looks like a closer.
    - A blank line or a colon introduces this fence but not the next one.
    """
    if _looks_like_closer(lines, i):
        return False
    for k in range(i + 1, len(lines)):
        containers, fence = read_line(lines[k], opener.containers)
        if left_containers(containers, opener.containers):
            return False
        if fence and fence.may_close(opener):
            return (
                not fence.info
                and fence.length == bare.length
                and (
                    _looks_like_closer(lines, k)
                    or (
                        _is_introduced(lines[i - 1])
                        and not _is_introduced(lines[k - 1])
                    )
                )
            )
    return False


def _is_introduced(before: str) -> bool:
    """Tell whether the line before a fence introduces a block."""
    text = before.strip().rstrip("*_")
    return not text or text.endswith(":")


def _looks_like_closer(lines: list[str], i: int) -> bool:
    """Tell whether the bare fence at i looks like a closer.

    One comes right after content, and before a blank line, a fence or the end.
    """
    after = lines[i + 1].strip() if i + 1 < len(lines) else ""
    return bool(lines[i - 1].strip()) and not after.strip("`")


def _nest_block(block_lines: list[str], opener: Fence) -> list[str]:
    """Lengthen the block's fences if it holds a ``` block.

    They become longer than they were and than any inner fence that could close
    the block, which a quoted one could not. Each keeps its own prefix.
    """
    content = block_lines[1:-1]
    inner = find_fenced_blocks(content, opener.containers).values()
    # An inner block's opener may sit in other containers, and be deep: only its
    # run, not the whole of Fence.may_close, tells it could close the outer block
    if not any(block.closed and block.opener.fits(opener) for block in inner):
        return block_lines
    runs = (len(line) - len(line.lstrip("`")) for line in map(str.strip, block_lines))
    marker = "`" * (max(runs) + 1)
    first, last = block_lines[0], block_lines[-1]
    return [_lengthen(first, marker), *content, _lengthen(last, marker)]


def _lengthen(fence_line: str, marker: str) -> str:
    """Replace a fence line's backtick run with marker, keeping what is around it.

    The prefix holds the line's indentation and container markers.
    """
    start = fence_line.index("`")
    return fence_line[:start] + marker + fence_line[start:].lstrip("`")
