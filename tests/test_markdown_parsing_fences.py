"""Fence recognition follows CommonMark 0.31.2 §4.5 fenced code blocks."""

import importlib

import pytest

from tests.markdown_script import md

parsing = importlib.import_module("edify_markdown.parsing")
process_lines = md.process_lines


@pytest.mark.parametrize(
    "text",
    [
        # A closing fence is at least as long as the opener, not exactly as long
        "~~~\nx\n~~~~\n\n~~~\n` spaced `\n~~~\n",
        # A fence line carrying an info string is content, not a nested opener
        "~~~\n~~~example\n~~~\n\n~~~\n` spaced `\n~~~\n",
    ],
)
def test_block_after_closed_tilde_block_stays_protected(text: str) -> None:
    """The second block closes where CommonMark closes the first, so stays literal."""
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


def test_info_string_fence_inside_block_does_not_nest() -> None:
    """`~~~python` inside a `~~~text` block is content; the bare `~~~` closes it."""
    lines = ["~~~text\n", "~~~python\n", "~~~\n", "after\n"]
    opener = parsing.parse_fence(lines[0])
    block, end = parsing.find_fenced_block_end(lines, 0, opener)
    assert (block, end) == (lines[:3], 3)


def test_fence_indented_four_spaces_is_not_a_fence() -> None:
    """An indented traceback caret line opens no block, so later fixes still run."""
    lines = [
        "Traceback:\n",
        "\n",
        "    ~~~~~~^^^\n",
        "\n",
        "✅ one\n",
        "✅ two\n",
        "\n",
        "A lone ```python marker.\n",
    ]
    expected = [
        *lines[:4],
        "- ✅ one\n",
        "- ✅ two\n",
        "\n",
        "A lone `` ```python `` marker.\n",
    ]
    assert process_lines(lines) == expected


@pytest.mark.parametrize(
    ("line", "is_fence"),
    [
        ("~~~\n", True),
        ("   ~~~\n", True),
        ("    ~~~\n", False),
        ("\t~~~\n", False),
        # The one space after `>` belongs to the block-quote marker
        (">    ~~~\n", True),
        (">     ~~~\n", False),
        ("> >    ```\n", True),
        ("> >     ```\n", False),
    ],
)
def test_fence_indentation_limit(line: str, *, is_fence: bool) -> None:
    """Up to three spaces of indentation open a fence, after any quote marker."""
    assert (parsing.parse_fence(line) is not None) == is_fence


def test_closing_fence_indentation_limit() -> None:
    """A bare fence indented four spaces is content, not the closer."""
    lines = ["~~~\n", "    ~~~\n", "~~~\n"]
    opener = parsing.parse_fence(lines[0])
    assert parsing.find_fenced_block_end(lines, 0, opener) == (lines, 3)


def test_repaired_markdown_block_keeps_later_text_processable() -> None:
    """A ```markdown block nesting a ```python pair is repaired before parsing.

    Parsed as CommonMark first, the inner closer would end the block and its
    real closer would open a block running over the text after it.
    """
    lines = [
        "```markdown\n",
        "```python\n",
        "x\n",
        "```\n",
        "More\n",
        "```\n",
        "\n",
        "✅ one\n",
        "✅ two\n",
    ]
    expected = [
        "````markdown\n",
        *lines[1:5],
        "````\n",
        "\n",
        "- ✅ one\n",
        "- ✅ two\n",
    ]
    assert process_lines(lines) == expected


@pytest.mark.parametrize(
    "text",
    [
        # A fence inside a nested list item sits four spaces in
        "- a\n  - b\n\n    ```bash\n    echo ✅ done\n    echo ✅ again\n    ```\n",
        # A tab-indented fence pair
        "\t```\n✅ one\n✅ two\n\t```\n",
    ],
)
def test_deep_indented_fence_pair_stays_protected(text: str) -> None:
    """A fence indented four or more, closed at the same indentation, is a block."""
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines
