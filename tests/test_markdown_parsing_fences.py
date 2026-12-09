"""Fence recognition follows CommonMark 0.31.2 §4.5 fenced code blocks."""

import importlib

import pytest

from tests.markdown_script import md

fences = importlib.import_module("edify_markdown.fences")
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
    assert _block_ends(lines) == {0: 3}


def _block_ends(lines: list[str]) -> dict[int, int]:
    """Map the first line of each fenced block to the index after its last."""
    blocks = fences.find_fenced_blocks(lines)
    return {start: block.end for start, block in blocks.items()}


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
    assert bool(_block_ends([line])) == is_fence


def test_closing_fence_indentation_limit() -> None:
    """A bare fence indented four spaces is content, not the closer."""
    lines = ["~~~\n", "    ~~~\n", "~~~\n"]
    assert _block_ends(lines) == {0: 3}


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


@pytest.mark.parametrize(
    "unit",
    [
        ["    ~~~~~~^^^\n", "text\n"],
        # The item ends before the block's closer, which is then looked for
        ["- ```\n", "text\n"],
        ["- ```\n", "- b\n", "  ```\n"],
        # The fences between cannot close the block
        ["- ````\n", "text\n", "- ```\n", "text\n", "- ~~~\n", "text\n"],
        # The closer reads as in an item, which the next block's closer is also in
        ["1. a\n", "   ```yaml\n", "- b\n", "   ```\n", "   ```sh\n", "   ```\n"],
        ["\t```yaml\n", "- b\n", "\t```\n", "\t```sh\n", "\t```\n"],
        # The nesting repair finds no closer for the first block of each unit
        ["```markdown\n", "```python\n", "```\n", "\n"],
    ],
)
def test_unpaired_fences_are_read_a_linear_number_of_times(
    monkeypatch: pytest.MonkeyPatch, unit: list[str]
) -> None:
    """Each unpaired fence line does not rescan the rest of the file."""
    calls = 0
    expand = fences._expand

    def counting(line: str) -> object:
        nonlocal calls
        calls += 1
        return expand(line)

    monkeypatch.setattr(fences, "_expand", counting)
    lines = unit * 1000
    process_lines(lines)
    assert len(lines) <= calls < 20 * len(lines)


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
        # Four columns past an item's content, the closer must be in that item
        (["-     ~~~\n", "      ~~~\n"], False),
    ],
)
def test_indented_fence_opens_only_when_closed(
    lines: list[str], *, opens: bool
) -> None:
    """An indented fence opens a block only when a bare closer pairs with it."""
    assert (0 in _block_ends(lines)) == opens


@pytest.mark.parametrize(
    ("lines", "ends"),
    [
        (["- a\n", "      ~~~\n", "      ~~~\n"], {1: 3}),
        (["- a\n", "      ~~~\n", "b\n", "      ~~~\n"], {}),
        (["- a\n", "      ~~~\n", "- b\n", "      ~~~\n"], {}),
    ],
)
def test_fence_indented_four_in_a_list_item_pairs_within_it(
    lines: list[str], ends: dict[int, int]
) -> None:
    """Four columns past an item's content, a pair is a block in that item only."""
    assert _block_ends(lines) == ends


@pytest.mark.parametrize(
    ("lines", "ends"),
    [
        # A pair inside an indented pair is its content
        (["    ~~~\n", "    ```\n", "    ```\n", "    ~~~\n"], {0: 4}),
        # A thematic break opens no list item, so the fence is at column four
        (["* * *\n", "    ~~~\n"], {}),
    ],
)
def test_indented_fence_outside_a_list(lines: list[str], ends: dict[int, int]) -> None:
    """Outside any list item, only the outermost indented pair is a block."""
    assert _block_ends(lines) == ends


def test_indented_fence_does_not_pair_inside_a_later_block() -> None:
    """A stray indented fence pairs with nothing: indented code, left as it is.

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
        *lines[:13],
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


@pytest.mark.parametrize(
    "text",
    [
        # The unclosed fence of the first item ends with that item
        "- a\n\n    ```\n\n- b\n\n    ```\n    ✅ one\n    ✅ two\n    ```\n",
        "1. a\n\n    ```\n\n2. b\n\n    > ```python\n    > ✅ one\n    > ```\n\n"
        "    ```\n    ✅ one\n    ✅ two\n    ```\n",
        # A quoted line inside a quoted block's item is the block's content
        "> 1. Example:\n>\n>     ~~~\n>     > ```\n>     echo ` x `\n>     ~~~\n",
    ],
)
def test_fence_belongs_to_its_list_item(text: str) -> None:
    """A fence is read from its item's content column and ends with the item."""
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


def test_fence_on_list_marker_line_opens_a_block() -> None:
    """`- ```bash` opens a block in the item, closed at the content column."""
    lines = ["- ```bash\n", "  echo ` x `\n", "  ```\n", "\n", "Text ` y ` z.\n"]
    assert process_lines(lines) == [*lines[:4], 'Text `" y "` z.\n']


def test_nested_markdown_block_in_a_list_item_is_read_from_its_column() -> None:
    """A ```markdown block's fence lines stay, and its content is fixed in place."""
    lines = [
        "- a\n",
        "  - b\n",
        "\n",
        "    ```markdown\n",
        "    ` y `\n",
        "    ~~~\n",
        "    ` z `\n",
        "     ~~~\n",
        "    ```\n",
    ]
    assert process_lines(lines) == [*lines[:4], '    `" y "`\n', *lines[5:]]


def test_inline_code_after_a_list_marker_opens_no_block() -> None:
    """A backtick run whose line holds more backticks is code in the item's text."""
    lines = ["- ```x``` is code\n", "  Text ` y ` z.\n"]
    assert process_lines(lines) == [lines[0], '  Text `" y "` z.\n']


def test_last_line_of_an_unclosed_markdown_block_is_content() -> None:
    """The last line is fixed with the lines before it, not as a closing fence."""
    lines = ["```markdown\n", "**File:** a\n", "**Model:** b\n"]
    assert process_lines(lines) == [
        lines[0],
        "- **File:** a\n",
        "- **Model:** b\n",
    ]


def test_block_after_a_fence_in_a_list_item_reads_from_the_item() -> None:
    """The nesting repair skips a bare block nested in a list item whole."""
    lines = [
        "- a\n",
        "  - b\n",
        "\n",
        "    ~~~\n",
        "    ```python\n",
        "    ```text\n",
        "    ```\n",
        "    ```\n",
        "    ~~~\n",
    ]
    assert process_lines(lines) == lines


@pytest.mark.parametrize(
    "block",
    [
        # A heredoc, its body and terminator at column 0
        "1. Run:\n\n   ```bash\n   cat <<EOF\n✅ one\n✅ two\nEOF\n"
        "   echo ` x `\n   ```\n",
        "1. Run:\n\n   ```bash\n   cat <<EOF\nhello\nEOF\n   ```\n",
        "1. Run:\n\n   ```bash\n   cat <<EOF\n- ` x `\n- b\nEOF\n   ```\n",
        "1. a\n   - b:\n\n     ```bash\n     cat <<EOF\n✅ one\n✅ two\nEOF\n"
        "     ```\n",
        # A list marker right before the closer, which then reads as in that item
        "1. File:\n\n   ```yaml\n- ` x `\n- b\n   ```\n",
        # A traceback's carets are no fence that opens a block
        "- ```\nTraceback:\n    ` x `\n    ~~~^^^\n✅ one\n✅ two\n  ```\n",
        "> - a\n>\n>   ```\n> ` x `\n>   ```\n",
        # A shorter fence, or one of the other character, cannot close the block
        "1. Write:\n\n   ````bash\n   cat > R.md <<'EOF'\n# T\n\n```bash\nmake\n```\n"
        "\n` x `\nEOF\n   ````\n",
        "10. Fails:\n\n    ```\nTraceback:\n    foo(` x `)\n    ~~~^^^\nErr\n    ```\n",
        # A fence pair indented by a tab, or by four spaces, outside any list
        "\t```yaml\n- ✅ x\n\t```\n",
        "    ```yaml\n    a:\n\n- ` x `\n    ```\n",
        "\t```yaml\n- ✅ x\n\t```\n\n` ``` `\n\n\t```yaml\n- ✅ y\n\t```\n",
        "\t```yaml\n- ` x `\n\t```\n\n\t```sh\n\tls\n\t```\n",
    ],
)
def test_block_with_under_indented_content_runs_to_its_closer(block: str) -> None:
    """Content left of the block's item is code, and the text after it is fixed."""
    lines = block.splitlines(keepends=True)
    text = ["\n", "Text ` y ` z.\n"]
    assert process_lines([*lines, *text]) == [*lines, "\n", 'Text `" y "` z.\n']


def test_under_indented_list_does_not_take_the_next_block_as_its_own() -> None:
    """The text between two blocks of one step is fixed, and neither block is."""
    block = ["1. File:\n", "\n", "   ```yaml\n", "- ` x `\n", "   ```\n", "\n"]
    after = ["\n", "   ```sh\n", "   echo ` z `\n", "   ```\n"]
    fixed = process_lines([*block, "   Then ` y `:\n", *after])
    assert fixed == [*block, '   Then `" y "`:\n', *after]


@pytest.mark.parametrize(
    ("lines", "ends"),
    [
        # The next fence opens a block: it has an info string
        (["- a\n", "  ```\n", "b\n", "  ```sh\n", "  ```\n"], {1: 2, 3: 5}),
        (
            ["1. a\n", "   - ```\n", "b\n", "     ```sh\n", "c\n", "     ```\n"],
            {1: 2, 3: 6},
        ),
        # or it is indented otherwise
        (["- a\n", "  ```\n", "b\n", "```\n", "x\n", "```\n"], {1: 2, 3: 6}),
        # or a closer follows it in its own list item
        (["    ```\n", "- b\n", "    ```\n", "    x\n", "    ```\n"], {2: 5}),
        # The block quote around the item ends
        (["> - ```\n", "b\n", ">   ```\n"], {0: 1, 2: 3}),
        # The fence is shorter than the opener, or of the other character
        (["- ````\n", "b\n", "  ```\n"], {0: 1, 2: 3}),
        (["- ~~~\n", "b\n", "  ```\n"], {0: 1, 2: 3}),
        # The item around an indented fence has ended
        (["- a\n", "      ~~~\n", "10.   b\n", "      ~~~\n"], {3: 4}),
        # An indented pair is closed already
        (["    ~~~\n", "    ~~~\n", "- ```\n", "  x\n"], {0: 2, 2: 4}),
    ],
)
def test_later_fence_does_not_close_an_unclosed_block(
    lines: list[str], ends: dict[int, int]
) -> None:
    """A fence that opens a block of its own does not close an earlier one."""
    assert _block_ends(lines) == ends


def test_next_step_block_does_not_hide_an_under_indented_closer() -> None:
    """A fence outside any new item closes, though a later bare one follows it."""
    lines = ["- ```\n", "b\n", "  ```\n", "- c\n", "  ```\n", "  x\n", "  ```\n"]
    assert _block_ends(lines) == {0: 3, 4: 7}


def test_deep_fence_block_outlives_its_item_after_a_blank_line() -> None:
    """A deep fence after a blank line is code: under-indented lines are its content.

    The content line ends the item, so the closer sits outside it, behind the
    opener's very prefix.
    """
    lines = ["- Config:\n", "\n", "      ```yaml\n", "key: ` x `\n", "      ```\n"]
    assert _block_ends(lines) == {2: 5}
    assert process_lines(lines) == lines


def test_quoted_fence_in_indented_code_stays_unchanged() -> None:
    """A `>` fence pair indented four spaces is indented code, kept literal."""
    text = "Example:\n\n    > ```bash\n    > ls ` x `\n    > ```\n"
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


def test_deep_fence_closed_in_its_item_takes_no_later_closer() -> None:
    """Once closed, a deep block in an item leaves a later pair outside it alone."""
    text = (
        "- Item:\n\n      ```\n      x\n      ```\n\nText.\n\n"
        "      ```yaml\n      y: ` z `\n      ```\n"
    )
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


def test_deep_outer_fence_closed_with_an_inner_one_takes_no_later_closer() -> None:
    """A closer ends every deep block it can close: none stays open for a later one."""
    text = (
        "- Item:\n\n      ````\n\n      ```\n      x\n      ````\n\nText.\n\n"
        "      ````\n      y: ` z `\n      ````\n"
    )
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


@pytest.mark.parametrize(
    "text",
    [
        # The inner closer follows a blank line, so it is a line of indented code
        "- Item:\n\n      ```\n      x\n\n      ```\n\nText:\n"
        "      ```yaml\n      y: ` z `\n      ```\n",
        "- Item:\n\n      ```\n      x\n      ```\n\nText:\n"
        "      ```yaml\n      y: ` z `\n      ```\n",
    ],
)
def test_deep_closer_takes_the_pair_in_its_own_container_first(text: str) -> None:
    """A bare deep fence closes an opener beside it before one in an ended item."""
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


def test_deep_closer_closes_an_ended_item_opener_and_one_beside_it() -> None:
    """The outer block wins: an opener beside the closer is the item block's content."""
    text = "- Item:\n\n      ```\nx\n      ```yaml\n      y: ` z `\n      ```\n"
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


def test_closed_deep_opener_draws_no_closer_into_its_item() -> None:
    """A later opener in the item, not after a blank line, pairs within it only."""
    lines = [
        "- Item:\n",
        "\n",
        "      ```\n",
        "      x\n",
        "      ```\n",
        "      ```yaml\n",
        "x\n",
        "      ```\n",
    ]
    assert _block_ends(lines) == {2: 5}


@pytest.mark.parametrize(
    "text",
    [
        "- a\n\n      ```\n\nText.\n",
        "- a\n\n      ```\n      ```yaml\nText.\n",
    ],
)
def test_unpaired_deep_fence_line_after_a_blank_line_stays_unchanged(
    text: str,
) -> None:
    """After a blank line, an unpaired deep fence line is indented code."""
    lines = text.splitlines(keepends=True)
    assert process_lines(lines) == lines


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("+ c\n      ```\n\n\n", "+ c\n      `` ``` ``\n\n\n"),
        # The item's paragraph goes on lazily through Text:, so neither fence
        # line follows a blank line and both are prose
        (
            "- Item:\n        ```\nText:\n        ```\n",
            "- Item:\n        `` ``` ``\nText:\n        `` ``` ``\n",
        ),
    ],
)
def test_unpaired_deep_fence_line_after_text_is_escaped(
    text: str, expected: str
) -> None:
    """After a text line, a deep fence line goes on with the paragraph."""
    lines = text.splitlines(keepends=True)
    assert "".join(process_lines(lines)) == expected
