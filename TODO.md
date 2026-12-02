## Remaining

- When a real file is damaged by the fixer misjudging a fence's container: track
  list-item content columns in `lib/edify_markdown/parsing.py` (CommonMark §5.2)
  in place of the deep-fence pairing rule in `FenceOpeners`. Known cases: a
  stray 4-space ```` ``` ```` in a list pairs with a later fence, whose block's
  closer gets escaped, and `>     > ```` inside a quoted `~~~` block ends that
  block's closer search.
