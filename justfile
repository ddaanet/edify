# Dev tooling from uv.lock (`uv sync`).
# Every recipe puts `.venv/bin` on PATH itself, so it does not depend on direnv
# having loaded `.envrc`.

import 'plugin-dev/release.just'
import 'plugin-dev/gates.just'

# Commit gate: toolkit checks, lint, types, tests, manifest
precommit: check-refs check-size check-frontmatter check-modes
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="$PWD/.venv/bin:$PATH"
    ruff check -q
    echo "ruff: lint clean"
    ruff format --check -q
    echo "ruff: formatted"
    mypy
    echo "mypy: types check"
    pytest -q
    jq . .claude-plugin/plugin.json >/dev/null
    echo "jq: plugin.json parses"

# The gate `just release` runs
prerelease: precommit

# Apply ruff fixes and formatting
format:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="$PWD/.venv/bin:$PATH"
    ruff check -q --fix-only
    ruff format -q

# Run the test suite; arguments go to pytest
[positional-arguments]
test *ARGS:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="$PWD/.venv/bin:$PATH"
    pytest "$@"
