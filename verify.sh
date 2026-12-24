#!/bin/sh
# Complete check of this repository: file hashes, commit, every test, no skips.
# usage: ./verify.sh [--expect-commit SHA]   SHA must come from outside this repository.
# Needs git, python3 (3.10+), and: pip install -e ".[mcp,signatures,yaml]" pytest. Exit 0 only if everything ran and passed.
cd "$(dirname "$0")" || exit 2
e=0; bad(){ echo "PROBLEM: $1"; e=1; }
sha256sum --quiet --strict -c SHA256SUMS && echo "file hashes: match" || bad "file hashes"
[ "$(cut -c67- SHA256SUMS | sort)" = "$(git ls-files | grep -vx SHA256SUMS | sort)" ] && echo "file list: complete" || bad "SHA256SUMS does not list exactly the committed files"
[ -z "$(git status --porcelain)" ] && echo "commit: $(git rev-parse HEAD), no local changes" || bad "files differ from the commit"
case "$1" in
 --expect-commit) [ "$(git rev-parse HEAD)" = "$2" ] && echo "commit: the expected one" || bad "commit is not $2";;
 "") echo "UNANCHORED: pass --expect-commit to detect a replaced or older version";;
 *) bad "unknown option $1";;
esac
env -u MCPGATE_ALLOW_SKIPS -u PYTEST_ADDOPTS PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m pytest -q -rs -p no:cacheprovider || bad "tests failed, were skipped or are missing"
[ $e = 0 ] && echo PASS || echo FAIL
exit $e
