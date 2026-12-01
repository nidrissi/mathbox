#!/usr/bin/env bash
# CI checks the PR merge result, the whole branch push, or the product's release delta.
set -eu

base=$BASE_SHA
if [[ $GITHUB_REF_TYPE == tag ]]; then
  case "$GITHUB_REF_NAME" in
    math-scout-v*) pattern='math-scout-v[0-9]*' ;;
    v*) pattern='v[0-9]*' ;;
    *) echo "Unknown release tag: $GITHUB_REF_NAME" >&2; exit 1 ;;
  esac
  base=$(git describe --tags --abbrev=0 --match "$pattern" --exclude "$GITHUB_REF_NAME" HEAD 2>/dev/null) || base=''
fi
# A new branch or the first release of a product has no previous tree.
if [[ -z $base || $base == 0000000000000000000000000000000000000000 ]]; then
  base=$(git hash-object -w -t tree /dev/null)
fi
git diff --check "$base" HEAD
