# Worktree cleanup

Show `git worktree list` before and after. Limit cleanup to the requested worktrees. Keep any in use, pinned or unmerged.

In each remaining tree run `git status --porcelain --untracked-files=all --ignored=matching`. On failure, stop. For any output, show the paths and tracked diff and ask before removal. Otherwise run `git worktree remove` without force. Report refusals.
