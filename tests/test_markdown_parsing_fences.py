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


def test_unpaired_indented_fences_are_read_a_linear_number_of_times(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each unpaired indented fence line does not rescan the rest of the file."""
    calls = 0
    read_fence = parsing._read_fence

    def counting(line: str) -> object:
        nonlocal calls
        calls += 1
        return read_fence(line)

    monkeypatch.setattr(parsing, "_read_fence", counting)
    lines = ["    ~~~~~~^^^\n", "text\n"] * 1000
    process_lines(lines)
    assert calls < 20 * len(lines)


@pytest.mark.parametrize(
    ("lines", "opens"),
    [
        # A shorter bare fence at the same indentation does not close it
        (["    ~~~~\n", "    ~~~\n", "    ~~~~~\n"], True),
        (["    ~~~~\n", "    ~~~\n"], False),
        # Nor does one of the other character, or at another indentation
        (["    ~~~\n", "    ```\n", "     ~~~\n", "\t~~~\n"], False),
        # A closer past the end of the opener's block quote does not count
        ([">     ~~~\n", "x\n", "\n", ">     ~~~\n"], False),
        ([">     ~~~\n", ">     ~~~\n"], True),
        # Nor does one past a fence line indented up to three spaces
        (["    ~~~\n", "~~~python\n", "    ~~~\n"], False),
        (["    ~~~\n", "> ```\n", "    ~~~\n"], False),
    ],
)
def test_indented_fence_opens_only_when_closed(
    lines: list[str], *, opens: bool
) -> None:
    """An indented fence opens a block only when a bare closer pairs with it."""
    assert (parsing.FenceOpeners(lines).at(0) is not None) == opens


def test_indented_fence_does_not_pair_inside_a_later_block() -> None:
    """A stray indented fence stays text, escaped as a marker in prose.

    The indented fence in the python docstring is that block's content, so
    the block stays protected and the lines after it are fixed.
    """
    lines = [
        "Example:\n",
        "\n",
        "    ```\n",
        "\n",
        "```python\n",
        "def f():\n",
        "    '''\n",
        "    ```\n",
        "    '''\n",
        "✅ one\n",
        "✅ two\n",
        "```\n",
        "\n",
        "✅ a\n",
        "✅ b\n",
    ]
    expected = [
        *lines[:2],
        "    `` ``` ``\n",
        *lines[3:13],
        "- ✅ a\n",
        "- ✅ b\n",
    ]
    assert process_lines(lines) == expected


@pytest.mark.parametrize(
    "text",
    [
        "1. Example:\n\n    ~~~\n    > ```\n    ✅ one\n    ✅ two\n    ~~~\n",
        "1. Example:\n\n    ```\n    > ~~~python\n    ✅ one\n    ✅ two\n    ```\n",
    ],
)
def test_quoted_fence_indented_four_does_not_end_indented_block(text: str) -> None:
    """A `>` fence line indented four spaces is no barrier: it is block content."""
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines
