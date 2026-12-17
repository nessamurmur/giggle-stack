"""Candidate transfer questions, answered by running the scenario's code."""
import importlib.util, json, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c", here / "code/check_pr_body.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
H = "## Why\n\nText.\n\n## Summary\n\nText.\n\n## Evidence\n\nText.\n\n"
F = "```"
bodies = {
    "h3-risk": H + "### Risk\n\nEasy to undo. Revert the commit.\n",
    "h4-risk": H + "#### Risk\n\nEasy to undo. Revert the commit.\n",
    "shouting": H + "## RISK\n\nEASY TO UNDO. Revert the commit.\n",
    "fenced-phrase": H + "## Risk\n\n%s\nEasy to undo.\n%s\n" % (F, F),
    "fenced-first": H + "## Risk\n\n%s\nnpm run revert\n%s\n\nEasy to undo.\n" % (F, F),
    "comment-first": H + "## Risk\n\n<!-- reviewers: see below -->\nEasy to undo. Revert it.\n",
    "comment-phrase": H + "## Risk\n\n<!-- Easy to undo. -->\nIt only touches docs.\n",
    "not-easy": H + "## Risk\n\nIt is not easy to undo, because the migration drops a column.\n",
    "synonym": H + "## Risk\n\nCan be undone easily by reverting.\n",
    "h3-inside-risk": H + "## Risk\n\n### Rollback\n\nEasy to undo. Revert the commit.\n",
    "next-section": H + "## Risk\n\nOnly docs change.\n\n## Notes\n\nEasy to undo.\n",
    "curly": H + "## Risk\n\nCan’t undo. It deletes rows.\n",
    "fenced-heading": "%s\n## Risk\n%s\n\nEasy to undo.\n" % (F, F) + H,
    "question-mark": H + "## Risk\n\nCan't undo? It can, by reverting.\n",
    "second-sentence": H + "## Risk\n\nRevert the commit. Easy to undo.\n",
    "bullet": H + "## Risk\n\n- Easy to undo. Revert the commit.\n",
    "bold": H + "## Risk\n\n**Easy to undo.** Revert the commit.\n",
    "risk-first": "## Risk\n\nHard to undo. It rewrites history.\n\n" + H,
    "h1-break": H + "## Risk\n\n# Appendix\n\nEasy to undo.\n",
    "h3-risk-after-h2": H + "## Risks\n\n### Risk\n\nHard to undo.\n",
}
out = [{"id": k, "input": "~~~~text\n" + b + "~~~~", "answer": "passes" if c.check(b) is None else "blocked"} for k, b in bodies.items()]
json.dump(out, sys.stdout, indent=1)
