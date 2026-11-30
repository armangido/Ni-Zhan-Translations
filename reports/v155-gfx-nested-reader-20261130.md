# v155 GFX nested sprite reader — 30 November 2026

The read-only GFX parser can now enumerate tags inside DefineSprite streams,
with sprite IDs identifying their nesting path. Each stream is bounded to its
parent payload, must end with an End tag, and has a configurable depth limit.
Synthetic tests cover nested text, truncated headers and streams, trailing
bytes and the depth limit. The complete offline test suite passed 160 tests.

This is parser support only: it has not been run against the private v155
sample, does not cover all text tag types or compressed movies, and does not
provide a binary writer or establish in-game rendering. The existing batch 701
working-tree checkpoint and its private package remain separate and uncommitted.
