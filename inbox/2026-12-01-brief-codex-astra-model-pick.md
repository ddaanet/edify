## Brief: the release skill's Codex model pick selects a refused model

2026-12-01. From a cc-statusline session running `/edify:release`. Nothing in
this repo was edited; the fix is this repo's call.

### Finding

- `skills/release/SKILL.md` step 3 picks the adversarial-review model with
  `jq -r '.models[] | .slug // .id' ~/.codex/models_cache.json | grep astra | head -n 1`.
- On 2026-11-30 that returned `gpt-6.2-astra`, and Codex refused it before
  reviewing anything:
  `The 'gpt-6.2-astra' model is not supported when using Codex with a ChatGPT account.`
  (`invalid_request_error`, `model_not_found`, subreason
  `model_not_in_accessible_catalog`). The companion exited 1 and printed
  "Codex did not return valid structured JSON".
- My human partner named `gpt-6-astra` as the right model; with
  `--model gpt-6-astra` the same command ran the review to completion.
- So `models_cache.json` lists astra models the account cannot use, and the
  first grep hit is not a usable one.

### Options for the fix

- Name `gpt-6-astra` in the skill outright.
- Or keep a lookup but filter to models the account can reach, if the cache
  carries that (not checked).

### Stopgap

Until the skill changes, a shared gitlore memory tier carries the fact that
the release review takes `--model gpt-6-astra`.
