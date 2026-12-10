---
name: markdown
description: Fix structural defects in agent-written markdown files. Use after producing or editing a .md file that has keyword lists with no bullets, triple backticks or fence markers in running text, or backtick spans with edge spaces. Not for prose style.
---

# Markdown fixer

Agent-produced markdown carries a few recurring structural defects that a
formatter leaves alone. `edify-markdown` rewrites them in place.

It fixes:

- Runs of lines opening with the same kind of prefix (an emoji, a `[TAG]` or a
  `NOTE:`), which become bullets.
- Triple backticks and fence markers inside running text, which are escaped with
  double backticks.
- Inline code with leading or trailing spaces, which is quoted so the space
  shows: `` `"a "` ``.
- Backtick-fenced blocks with an info string (`python`, `bash`, `markdown`, ...)
  that contain inner fences, which get outer fences longer than the inner ones.
- `**Label:**` runs, numbered-list spacing, lettered sub-items and dunder names
  in headings.

## Run it

`edify-markdown` is on PATH. Pass the file paths on stdin, one per line:

```bash
printf '%s\n' path/one.md path/two.md | edify-markdown
```

It prints the path of each file it rewrote and nothing for a file already clean.
A path that is not a `.md` file or does not exist is reported on stderr, the
other paths are still processed, and the exit status is 1. The script rewrites
files in place and can mangle valid markdown, so check `git diff` of each
rewritten file and re-read it before building on its old text.
