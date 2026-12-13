Three PR bodies and what giggle-stack's PR body hook does with each.

### Case 1

~~~~text
## Why

Text.

## Summary

Text.

## Evidence

Text.

### Risk

Easy to undo. Revert it.
~~~~

Passes: the first line of the Risk section starts with "easy to undo".

What the hook reads as the Risk section:

~~~~text
Easy to undo. Revert it.
~~~~

### Case 2

~~~~text
## Why

Text.

## Summary

Text.

## Evidence

Text.

## Risk

Only docs change. Easy to undo.
~~~~

Blocked: the first line of the Risk section must start with easy to undo, hard to undo or can't undo.

What the hook reads as the Risk section:

~~~~text
Only docs change. Easy to undo.
~~~~

### Case 3

~~~~text
## Why

Text.

## Summary

Text.

## Evidence

Text.

## Risk

Hard to undo? Not really, revert it.
~~~~

Passes: the first line of the Risk section starts with "hard to undo".

What the hook reads as the Risk section:

~~~~text
Hard to undo? Not really, revert it.
~~~~
