Three PR bodies and what giggle-stack's PR body hook does with each.

### Case 1

~~~~text
## Why

Text.

## Summary

Text.

## Evidence

Text.

## Risk

Easy to undo? No. The script rewrites history.
~~~~

Passes: the Risk section contains "easy to undo".

What the hook reads as the Risk section:

~~~~text
Easy to undo? No. The script rewrites history.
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

~~~
Easy to undo.
~~~

Only docs change.
~~~~

Blocked: the Risk section never says easy to undo, hard to undo or can't undo.

What the hook reads as the Risk section:

~~~~text
Only docs change.
~~~~

### Case 3

~~~~text
## Why

Text.

## Summary

Text.

## Evidence

Text.

#### Risk

Easy to undo. Revert it.
~~~~

Blocked: no ## heading for Risk. Only level-2 headings outside code fences count.

What the hook reads as the Risk section:

~~~~text
(no Risk section found)
~~~~
