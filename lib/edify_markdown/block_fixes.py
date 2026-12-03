"""Code block markdown fixes.

Handles nesting of markdown blocks containing inner fence markers.
"""

from __future__ import annotations

from edify_markdown.parsing import (
    Container,
    Fence,
    find_block_end,
    find_fenced_blocks,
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

        end = None
        repairable = fence.info and fence.char == "`" and not fence.prefix.strip()
        # Fences read by a search that found no end are not searched from again
        if repairable and i >= unpaired_until:
            end, searched = _find_nesting_end(lines, i, fence)
            unpaired_until = 0 if end else searched
        if end:
            result.extend(_nest_block(lines[i:end], fence))
        else:
            end = find_block_end(lines, i, fence).end
            result.extend(lines[i:end])
        i = end

    return result


def _find_nesting_end(
    lines: list[str], start_idx: int, opener: Fence
) -> tuple[int | None, int]:
    """Find where the block opened at start_idx ends, inner blocks included.

    An inner fence with an info string opens an inner block, and a bare one
    closes the innermost block. Outside any inner block, a bare fence opens one
    if ``_opens_inner_block`` says so. A fence that could not close the
    innermost block is content.

    Only a bare fence indented like the outer opener closes the outer block. It
    does so even inside an inner block, if that one's opener is indented
    otherwise. Outside any inner block, a bare fence indented otherwise opens one.

    Returns:
        (index after the closer, None if the nesting never closes, index after
        the last line read)
    """
    unclosed = [opener]
    for i in range(start_idx + 1, len(lines)):
        containers, fence = read_line(lines[i], opener.containers)
        if containers[: len(opener.containers)] != opener.containers:
            return None, i
        if not fence or not _may_close(fence, unclosed[-1]):
            continue
        if fence.info or (
            len(unclosed) == 1
            and (fence.prefix != opener.prefix or _opens_inner_block(lines, i, opener))
        ):
            unclosed.append(fence)
            continue
        innermost = unclosed.pop()
        if not unclosed or innermost.prefix != fence.prefix == opener.prefix:
            return i + 1, i + 1
    return None, len(lines)


def _may_close(fence: Fence, opener: Fence) -> bool:
    """Tell whether the fence, if bare, could close the opener's block."""
    return (
        fence.char == opener.char
        and fence.length >= opener.length
        and fence.containers == opener.containers
        and not fence.deep
    )


def _opens_inner_block(lines: list[str], i: int, opener: Fence) -> bool:
    """Tell whether the bare fence at i opens a block inside the outer one.

    The fence is indented like the outer opener, so its column tells nothing.
    CommonMark has it close the outer block, and valid input is full of blocks
    followed by text and a bare block. So it opens one only when it does not
    look like a closer, the next fence is bare, and either of these holds:

    - The next fence looks like a closer.
    - A blank line or a colon introduces this fence but not the next one.
    """
    if _looks_like_closer(lines, i):
        return False
    for k in range(i + 1, len(lines)):
        containers, fence = read_line(lines[k], opener.containers)
        if containers[: len(opener.containers)] != opener.containers:
            return False
        if fence and _may_close(fence, opener):
            return not fence.info and (
                _looks_like_closer(lines, k)
                or (_is_introduced(lines[i - 1]) and not _is_introduced(lines[k - 1]))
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
    the block, which a quoted one could not.
    """
    content = block_lines[1:-1]
    inner = find_fenced_blocks(content, opener.containers).values()
    if not any(
        block.closed
        and block.opener.char == opener.char
        and block.opener.length >= opener.length
        for block in inner
    ):
        return block_lines
    runs = (len(line) - len(line.lstrip("`")) for line in map(str.strip, block_lines))
    marker = "`" * (max(runs) + 1)
    return [f"{marker}{opener.info}\n", *content, f"{marker}\n"]
