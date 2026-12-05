"""Tests for markdown module."""

import pytest

from tests.markdown_script import md

fix_markdown_code_blocks = md.fix_markdown_code_blocks


def test_fix_markdown_code_blocks_nests_when_inner_fence_detected() -> None:
    """Test: Nest ```markdown block containing inner ``` fence."""
    input_lines = [
        "```markdown\n",
        "# Example\n",
        "```python\n",
        "code\n",
        "```\n",
        "```\n",
    ]
    expected = [
        "````markdown\n",
        "# Example\n",
        "```python\n",
        "code\n",
        "```\n",
        "````\n",
    ]
    assert fix_markdown_code_blocks(input_lines) == expected


def test_fix_markdown_code_blocks_no_change_without_inner_fence() -> None:
    """Test: Leave ```markdown block without inner fence unchanged."""
    input_lines = [
        "```markdown\n",
        "# Simple Example\n",
        "No inner fences here\n",
        "```\n",
    ]
    expected = input_lines.copy()
    assert fix_markdown_code_blocks(input_lines) == expected


def test_fix_markdown_code_blocks_passes_through_inner_fence_in_python() -> None:
    """Test: ```python block with inner fence is upgraded to 4 backticks."""
    input_lines = [
        "```python\n",
        "def foo():\n",
        '    """\n',
        "    Example:\n",
        "    ```\n",
        "    code\n",
        "    ```\n",
        '    """\n',
        "```\n",
    ]
    expected = [
        "````python\n",
        "def foo():\n",
        '    """\n',
        "    Example:\n",
        "    ```\n",
        "    code\n",
        "    ```\n",
        '    """\n',
        "````\n",
    ]
    assert fix_markdown_code_blocks(input_lines) == expected


def test_fix_markdown_code_blocks_ignores_inline_backticks() -> None:
    """Test: Don't detect ``` as fence when it appears inline in text."""
    input_lines = [
        "Text about `` ```markdown `` blocks\n",
        "\n",
        "```bash\n",
        "echo hello\n",
        "```\n",
        "\n",
        "More text with `` ```python `` and `` ```javascript `` references\n",
    ]
    # Should not raise an error or modify the content
    assert fix_markdown_code_blocks(input_lines) == input_lines


def test_fix_markdown_code_blocks_ignores_fence_lines_inside_bare_block() -> None:
    """Test: A tilde line inside a bare ``` block opens nothing.

    The ```markdown block after it is still upgraded.
    """
    input_lines = [
        "```\n",
        "~~~~~~^^^\n",
        "```\n",
        "\n",
        "```markdown\n",
        "```python\n",
        "x\n",
        "```\n",
        "```\n",
    ]
    expected = [
        *input_lines[:4],
        "````markdown\n",
        "```python\n",
        "x\n",
        "```\n",
        "````\n",
    ]
    assert fix_markdown_code_blocks(input_lines) == expected


def test_fix_markdown_code_blocks_handles_multiple_blocks() -> None:
    """Test: Handle multiple ```markdown blocks correctly."""
    input_lines = [
        "# Doc\n",
        "\n",
        "```markdown\n",
        "```python\n",
        "code\n",
        "```\n",
        "```\n",
        "\n",
        "Some text\n",
        "\n",
        "```markdown\n",
        "No inner fence\n",
        "```\n",
    ]
    expected = [
        "# Doc\n",
        "\n",
        "````markdown\n",
        "```python\n",
        "code\n",
        "```\n",
        "````\n",
        "\n",
        "Some text\n",
        "\n",
        "```markdown\n",
        "No inner fence\n",
        "```\n",
    ]
    assert fix_markdown_code_blocks(input_lines) == expected


@pytest.mark.parametrize(
    "text",
    [
        "```bash\nls\n```\n\nOutput:\n\n```\nout\n```\n",
        "1. Run:\n\n   ```bash\n   ls\n   ```\n\n"
        "   Output:\n\n   ```\n   out\n   ```\n",
        "1. Run\n   ```bash\n   ls\n   ```\n   Output\n   ```\n   out\n   ```\n2. Go\n",
        "```bash\nls\n```\n\nOutput:\n\n```\nout\n```\n\nThen:\n\n```\nmore\n```\n",
        # No blank line sets the text off from the blocks
        "```python\ndef f():\n```\nOutput:\n```\nout\n```\nDone.\n",
        "```markdown\n# Title\n```\n\nOutput:\n```\nout\n```\n",
        "```markdown\n# Title\n```\nOutput:\n```\nout\n```\n",
        # Content that ends with a colon, before text that does too
        "```markdown\n**Model** (all):\n```\nText.\n\nOutput:\n```\nout\n```\nEnd.\n",
        # A fence shown as code, in another column than the block's own
        "```diff\n a\n ```markdown\n-b\n```\n\n```sh\nls\n```\n\nOutput:\n\n"
        "```\nout\n```\n```\n",
        "```markdown\nName:\n```\n\nOutput\n```\nout\n```\n",
        # The outer fence is long enough already
        "````markdown\n```python\nx\n```\n````\n\n```\nout\n```\n",
    ],
)
def test_fix_markdown_code_blocks_keeps_consecutive_blocks_apart(text: str) -> None:
    """A block that its first bare fence closes does not swallow the next one."""
    lines = text.splitlines(keepends=True)
    assert fix_markdown_code_blocks(lines) == lines


@pytest.mark.parametrize(
    "content",
    [
        # A blank line or a colon introduces the inner block
        "# Title\n\n```\nout\n```\nMore.\n",
        "**Output:**\n```\nout\n```\nMore.\n",
        # The second fence closes a block, so the first one opened it
        "**Output**\n```\nout\n```\n\nMore.\n",
        "Output:\n```\nout\n```\n\nOr:\n```\nerr\n```\n",
        "```python\nx\n```\nMore.\n",
        # A quoted fence closes nothing outside its quote
        "> a\n> ```\n\n```python\nx\n```\nMore.\n",
        # An inner block in a list item is in another column than the outer one
        "## Steps\n1. Install\n   ```\n   npm i\n   ```\n2. Done\n",
        "- a\n  ```\n  x\n  ```\n- b\n",
        "1. Test\n   ```\n   pytest\n   ```\n2. Push\n   ```\n   git push\n   ```\n",
    ],
)
def test_fix_markdown_code_blocks_nests_bare_and_labelled_blocks(content: str) -> None:
    """A fence that opens an inner block leaves the outer block open."""
    rest = "\nText.\n\n```\nafter\n```\n"
    lines = f"```markdown\n{content}```\n{rest}".splitlines(keepends=True)
    expected = f"````markdown\n{content}````\n{rest}".splitlines(keepends=True)
    assert fix_markdown_code_blocks(lines) == expected


def test_fix_markdown_code_blocks_outgrows_a_longer_inner_fence() -> None:
    """The repaired fence is longer than the four backticks of an inner block."""
    content = ["````text\n", "```\n", "````\n"]
    lines = ["```markdown\n", *content, "```\n"]
    expected = ["`````markdown\n", *content, "`````\n"]
    assert fix_markdown_code_blocks(lines) == expected


@pytest.mark.parametrize(("closer", "repaired"), [("```", "````"), ("`````", "``````")])
def test_fix_markdown_code_blocks_never_shortens_the_outer_fences(
    closer: str, repaired: str
) -> None:
    """Around quoted fences, both outer fences end up longer than they were."""
    content = ["> **Note:** run this\n", ">\n", "> ```bash\n", "> x\n", "> ```\n"]
    content += ["\n", "More text.\n"]
    rest = ["\n", "after\n"]
    lines = ["```markdown\n", *content, f"{closer}\n", *rest]
    expected = [f"{repaired}markdown\n", *content, f"{repaired}\n", *rest]
    assert fix_markdown_code_blocks(lines) == expected


def test_fix_markdown_code_blocks_keeps_a_block_showing_an_unpaired_fence() -> None:
    """A block whose nesting never closes ends at its first bare fence."""
    lines = ["```markdown\n", "```python\n", "```\n", "\n", "Text.\n"]
    assert fix_markdown_code_blocks(lines) == lines


def test_fix_markdown_code_blocks_repairs_a_block_after_labelled_ones() -> None:
    """A labelled block after the text is no evidence that a bare fence opens one."""
    valid = "```markdown\nName:\n```\nText.\n```bash\nls\n```\n\n"
    content = "```python\nx\n```\nMore.\n"
    lines = f"{valid}```markdown\n{content}```\n".splitlines(keepends=True)
    expected = f"{valid}````markdown\n{content}````\n".splitlines(keepends=True)
    assert fix_markdown_code_blocks(lines) == expected


def test_fix_markdown_code_blocks_keeps_each_fence_prefix_in_a_list_item() -> None:
    """A repair in a list item lengthens the backtick runs, keeping the item."""
    content = ["   ```python\n", "   x\n", "   ```\n"]
    rest = ["   Continued.\n"]
    lines = ["1. Example\n", "   ```markdown\n", *content, "   ```\n", *rest]
    expected = ["1. Example\n", "   ````markdown\n", *content, "   ````\n", *rest]
    assert fix_markdown_code_blocks(lines) == expected


def test_fix_markdown_code_blocks_keeps_a_longer_bare_block_apart() -> None:
    """A colon ending a block's content does not make the next block nest in it."""
    lines = "```yaml\nfoo:\n```\nResult\n````\nout\n````\nDone.\n".splitlines(
        keepends=True
    )
    assert fix_markdown_code_blocks(lines) == lines
