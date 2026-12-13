pub type Command {
  Help
  Check
  Replay
  ReplayCollaboration
  ReplayTryItOut
  ReadOpening(label: String)
  ReadReply(label: String)
  Report
  Run(experiment: String, model: String, comparison: Comparison, dry_run: Bool)
  Invalid
}

pub type Comparison {
  Upstream
  Reverse
  Unaided
}

pub fn parse(args: List(String)) -> Command {
  case args {
    [] | ["--help"] | ["help"] -> Help
    ["check"] -> Check
    ["report"] -> Report
    ["replay", "allocation-2026-12"] -> Replay
    ["replay", "collaboration"] -> ReplayCollaboration
    ["replay", "try-it-out"] -> ReplayTryItOut
    ["replay", "try-it-out", "--reply", label] if label == "A" || label == "B" ->
      ReadOpening(label)
    ["replay", "collaboration", "--reply", label]
      if label == "A" || label == "B"
    -> ReadReply(label)
    ["run", experiment, "--model", "astra", ..options]
      if experiment == "domain-effects" || experiment == "collaboration"
    -> {
      let run = fn(comparison, dry_run) {
        Run(experiment, "gpt-6.3-astra", comparison, dry_run)
      }
      case options {
        [] -> run(Upstream, False)
        ["--dry-run"] -> run(Upstream, True)
        ["--reverse"] -> run(Reverse, False)
        ["--reverse", "--dry-run"] -> run(Reverse, True)
        ["--unaided"] -> run(Unaided, False)
        ["--unaided", "--dry-run"] -> run(Unaided, True)
        _ -> Invalid
      }
    }
    _ -> Invalid
  }
}

pub fn pair(comparison: Comparison) -> #(String, String) {
  case comparison {
    Upstream -> #("pstack", "draft")
    Reverse -> #("draft", "pstack")
    Unaided -> #("default", "draft")
  }
}

/// The candidate sees only the user request and its assigned advice.
pub fn prompt(request: String, advice: String) -> String {
  case advice {
    "" -> request
    _ -> request <> "\n\n" <> advice
  }
}

pub type Observation {
  Passed
  Failed
  Submitted
  Unavailable
}

pub type Action {
  Start(arm: String)
  Stop(status: String, reason: String)
}

/// A missing or stale second reading can never authorize the other arm.
pub fn next(
  comparison: Comparison,
  observed: List(Observation),
  allowance: String,
) -> Action {
  let #(first, second) = pair(comparison)
  case observed, allowance {
    [], "eligible: first session" -> Start(first)
    [], why -> Stop("skipped", why)
    [Unavailable], _ | [_, Unavailable], _ ->
      Stop("incomplete", "session or grading evidence missing")
    [_], "eligible: second session" -> Start(second)
    [_], why -> Stop("incomplete", why)
    [Submitted, Submitted], "recorded" ->
      Stop("review", "two replies saved for blind review")
    [Submitted, _], "recorded" | [_, Submitted], "recorded" ->
      Stop("incomplete", "different kinds of evidence")
    [Passed, Passed], "recorded" ->
      Stop("review", "both page correctly, inspect the decisions")
    [Failed, Failed], "recorded" ->
      Stop("review", "both failed, inspect the counterexamples")
    [_, _], "recorded" ->
      Stop("review", "split on paging, inspect both decisions")
    [_, _], why -> Stop("incomplete", why)
    _, _ -> Stop("incomplete", "unexpected number of sessions")
  }
}
