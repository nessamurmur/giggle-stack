"""Transfer questions for the PR hook pilot. Each answer comes from the real hook."""
import importlib.util, json, pathlib, sys
root = pathlib.Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("hook", root / "giggle-stack/hooks/check-pr-body.py")
hook = importlib.util.module_from_spec(spec); spec.loader.exec_module(hook)

def body(risk, before="", after="", heads=("Why", "Summary", "Evidence")):
    top = "".join("## %s\n\nText.\n\n" % h for h in heads)
    return before + top + risk + after

F = "```"
cases = {
    "h3-risk": body("### Risk\n\nEasy to undo. Revert the commit.\n"),
    "shouting": body("## RISK\n\nEASY TO UNDO. Revert the commit.\n"),
    "fenced-phrase": body("## Risk\n\n%s\nEasy to undo.\n%s\n" % (F, F)),
    "comment-phrase": body("## Risk\n\n<!-- Easy to undo. -->\nIt only touches docs.\n"),
    "not-easy": body("## Risk\n\nIt is not easy to undo, because the migration drops a column.\n"),
    "synonym": body("## Risk\n\nCan be undone easily by reverting.\n"),
    "h3-inside-risk": body("## Risk\n\n### Rollback\n\nEasy to undo. Revert the commit.\n"),
    "next-section": body("## Risk\n\nOnly docs change.\n\n## Notes\n\nEasy to undo.\n"),
    "curly": body("## Risk\n\nCan’t undo. It deletes rows.\n"),
    "fenced-heading": body("%s\n## Risk\n%s\n\nEasy to undo.\n" % (F, F)),
}
out = []
for k, b in cases.items():
    missing = hook.missing_headings(b)
    verdict = "blocked" if missing or not hook.risk_answers_undo(b) else "passes"
    out.append({"id": k, "body": b, "answer": verdict, "reason": ("missing " + ", ".join(missing)) if missing else ("undo answered" if verdict == "passes" else "Risk lacks an undo answer")})
json.dump(out, sys.stdout, indent=1)
