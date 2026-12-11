#!/usr/bin/env bash
# Fail when the staged change is bigger than MAX_LINES (added + deleted lines).
set -o errexit   # stop at the first command that fails
set -o nounset   # an unset variable is an error
set -o pipefail  # a pipeline fails if any command in it fails

MAX_LINES="${MAX_LINES:-300}"

# numstat prints "<added> <deleted> <path>" per file; binary files show "-", which awk reads as 0.
# uv.lock is generated, so it does not count.
total=$(git diff --cached --numstat -- . ':(exclude)uv.lock' |
  awk '{ sum += $1 + $2 } END { print sum + 0 }')

if (( total > MAX_LINES )); then
  echo "This commit changes ${total} lines; the limit is ${MAX_LINES}."
  echo "Split it with 'git add -p', or skip this check once: SKIP=commit-size git commit"
  exit 1
fi
