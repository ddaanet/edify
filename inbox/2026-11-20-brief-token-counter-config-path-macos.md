## Brief: token counter config path moved on macOS

2026-11-20. Found by the gitlore session's triage of the 2026-11-17
tier-shrink reports. Nothing in this repository was edited.

### Observed

`bin/edify-count-tokens` (`read_config_key`, lines 80-84) reads the API key
from `$XDG_CONFIG_HOME/edify/config.toml`, else `~/.config/edify/config.toml`.
`README.md` line 47, `skills/token-counting/SKILL.md` line 32,
`docs/design.md` line 64 and `tests/test_count_tokens_script.py` lines 116 and
287 name the same path.

The retired CLI (`src/edify/user_config.py` at `553c2026^`) took its path from
`platformdirs.user_config_dir("edify")`. On macOS that is
`~/Library/Application Support/edify/config.toml`; on Linux it is
`~/.config/edify`. A macOS user who stored a key at the old path gets no key
from the new script, and the error does not mention the old location. The
old module's docstring and `exceptions.py` line 21 already said
`~/.config/edify/config.toml`, so the documented path never changed; the
read path did.

### Evidence checked

- `git show 553c2026^:src/edify/user_config.py` lines 3, 10, 14-15.
- Current script, README, skill and design lines above.
- No fallback, migration line or note on this in `TODO.md`, `inbox/` or
  `plans/`.
- The gitlore report calls `~/.config/edify/config.toml` the settled
  decision (commit `81444b31`) and leaves open what happens to a key at the
  old macOS path.

### Open

Does my human partner want any handling of a key at the old macOS path?

1. None: `~/.config` is the only path; the README stays as is.
2. One line in the README or skill saying a macOS key moves from
   `~/Library/Application Support/edify/` to `~/.config/edify/`.
3. A read fallback to the old path on macOS, which adds a branch and a
   second documented location.

No change is made until that decision.
