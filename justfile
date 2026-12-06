# Apex Radio — developer commands. Run `just` to list them.
# Needs: just, uv (https://docs.astral.sh/uv/). Works on macOS, Linux and Windows with Git Bash.
# The Windows installer itself is only built by GitHub Actions (.github/workflows/installer.yml).

set shell := ["bash", "-euo", "pipefail", "-c"]

version := `cat VERSION | tr -d '[:space:]'`
branch := `git rev-parse --abbrev-ref HEAD`

# List the commands
default:
    @just --list --unsorted

# Create .venv (Python 3.12) with the app and dev dependencies, from uv.lock
install:
    uv sync --locked

# Run the app with a simulated race (no game needed)
demo:
    uv run python app.py --demo

# Lint the code (ruff)
lint:
    uv run ruff check .

# Format the code (ruff)
fmt:
    uv run ruff format .

# Check formatting without changing files
fmt-check:
    uv run ruff format --check .

# Auto-fix what ruff can fix safely, then format
fix:
    uv run ruff check --fix .
    uv run ruff format .

# Run the tests (extra arguments go to pytest, e.g. `just test -k strategy`)
test *args:
    uv run pytest {{ args }}

# Local CI: everything the CI job checks, in the same order
lci: check-version check-requirements lint fmt-check test
    @echo "✓ local CI passed"

# VERSION, pyproject.toml, CHANGELOG.md and installer/release-notes.md agree on the version
check-version:
    #!/usr/bin/env bash
    set -euo pipefail
    v="{{ version }}"
    py=$(grep -m1 '^version = ' pyproject.toml | sed -E 's/^version = "([^"]+)".*/\1/')
    cl=$(grep -m1 '^## ' CHANGELOG.md | sed -E 's/^## +//')
    ok=1
    # version turque : VERSION « 1.5.3-tr », pyproject « 1.5.3 » (« -tr » n'est pas une version Python valide)
    [[ "$py" == "${v%%-tr*}" ]] || { echo "✗ pyproject.toml version is $py, VERSION is $v (run: just bump $v)"; ok=0; }
    [[ "$cl" == "$v" ]] || { echo "✗ first CHANGELOG.md entry is '$cl', VERSION is $v"; ok=0; }
    grep -q "^## .*$v\$" installer/release-notes.md || { echo "✗ installer/release-notes.md has no '## … $v' heading"; ok=0; }
    [[ $ok == 1 ]] && echo "✓ version $v consistent"
    [[ $ok == 1 ]]

# requirements.txt (used by the Windows installer) matches pyproject.toml dependencies
check-requirements:
    #!/usr/bin/env bash
    set -euo pipefail
    uv run --no-sync python - <<'EOF'
    import re, sys, tomllib
    norm = lambda s: re.sub(r"\s+", "", s.split("#")[0]).replace("'", '"')
    deps = {norm(d) for d in tomllib.load(open("pyproject.toml", "rb"))["project"]["dependencies"]}
    reqs = {norm(l) for l in open("requirements.txt", encoding="utf-8") if norm(l)}
    if deps != reqs:
        print("✗ requirements.txt and pyproject.toml differ")
        for d in sorted(deps - reqs): print("   only in pyproject.toml :", d)
        for d in sorted(reqs - deps): print("   only in requirements.txt:", d)
        sys.exit(1)
    print("✓ requirements.txt matches pyproject.toml")
    EOF

# Set a new version in VERSION and pyproject.toml (then add it to CHANGELOG.md and installer/release-notes.md)
bump new_version:
    printf '%s\n' "{{ new_version }}" > VERSION
    sed -i.bak -E 's/^version = "[^"]+"/version = "{{ new_version }}"/' pyproject.toml && rm -f pyproject.toml.bak
    @echo "VERSION → {{ new_version }}. Now add '## {{ new_version }}' to CHANGELOG.md and '## 🆕 {{ new_version }}' to installer/release-notes.md."

# Update dependencies to their latest allowed versions (rewrites uv.lock)
upgrade:
    uv lock --upgrade
    uv sync

# Local build: byte-compile every module, then a source zip of tracked files only (no personal data) in dist/
build: clean
    uv run python -m compileall -q -x '(\.venv|vendor|node_modules)' .
    mkdir -p dist
    git archive --format=zip --prefix=ApexRadio/ -o "dist/ApexRadio-{{ version }}-src.zip" HEAD
    @echo "✓ dist/ApexRadio-{{ version }}-src.zip (from HEAD: commit first to include changes). The Windows installer is built by CI: just release"

# Build the Stream Deck plugin (needs Node.js)
build-streamdeck:
    cd streamdeck && npm ci && npm run build

# Remove build outputs and caches (keeps .venv; see clean-all)
clean:
    rm -rf dist build .pytest_cache .ruff_cache
    find . -name __pycache__ -type d -not -path './.venv/*' -not -path './streamdeck/node_modules/*' -prune -exec rm -rf {} +

# clean + remove .venv and streamdeck/node_modules
clean-all: clean
    rm -rf .venv streamdeck/node_modules

# Start the Windows installer workflow for this branch: main = public release + Discord, other branch = test pre-release
release: lci
    #!/usr/bin/env bash
    set -euo pipefail
    v="{{ version }}"; b="{{ branch }}"
    [[ -z "$(git status --porcelain)" ]] || { echo "✗ uncommitted changes: commit or stash first"; exit 1; }
    git fetch -q origin "$b" || { echo "✗ branch $b is not on origin: git push -u origin $b"; exit 1; }
    [[ "$(git rev-parse HEAD)" == "$(git rev-parse "origin/$b")" ]] || { echo "✗ $b differs from origin/$b: push or pull first"; exit 1; }
    if [[ "$b" == "main" ]]; then
      tag="v$v"; what="PUBLIC release $tag for everyone, update banner, and a post in Discord #annonces-news"
    else
      tag="v$v-test"; what="test pre-release $tag (ignored by the update banner), and a post in Discord #accès-anticipé if new"
    fi
    if gh release view "$tag" >/dev/null 2>&1; then echo "✗ release $tag already exists: just bump <new version>"; exit 1; fi
    echo "This will build on GitHub Actions and publish: $what."
    echo "Reminder: tell Laurent what goes out and what was only tested on one PC (see CLAUDE.md)."
    read -r -p "Type the version ($v) to confirm: " answer
    [[ "$answer" == "$v" ]] || { echo "Cancelled."; exit 1; }
    gh workflow run installer.yml --ref "$b"
    echo "✓ workflow started: gh run watch  (or https://github.com/ApexRadio/apex-radio/actions)"
