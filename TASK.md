## Current task

Releasing edify's markdown fixer and plugin-dev sandbox deny work from `dev` as
a patch. The /edify:release cascade is complete through step 5: simplify (Sonnet
and Opus rounds compared), the Fable, Codex astra, plugin-validator and
skill-reviewer reviews, and four medium fix rounds; my human partner chose to
ship with the deep-fence pairing gaps recorded in TODO.md. Preflight passed
apart from the untracked `inbox/` briefs and `brief-gitmoji-commit-prefix.md`,
which the release recipe ignores. First action: run `just release patch` alone,
unsandboxed.