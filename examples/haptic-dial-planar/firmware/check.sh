#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d ./check.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
for test in test.cpp host-test/sequence.cpp; do
    c++ -std=c++17 -Wall -Wextra -Werror -Ihost-test "$test" -o "$tmp/test"
    "$tmp/test"
done
python3 -B -c 'from dial import events
assert events("v", 4, 3) == 1 and events("e",2,4) == -2
assert events("w",200,0)==8 and events("l",2,0)==0'
