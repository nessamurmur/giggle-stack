# Your reader session: does guessing first help you?

Reader agents can't show the value of committing to a guess, because a model gains nothing from it. This session tests that with you, about 30 minutes now and 5 minutes a few days later.

You'll learn two modules you haven't read: the rate limiter and the config loader from the ablation scenarios. One comes as a widget that hides each outcome until you guess. The other comes as a widget from the same skill without that rule. A coin flip decides which module gets which widget, and which comes first. Don't open the modules' code or the scenario folders until the delayed questions are done.

With one reader this is a diagnosis, not a statistic. It tells us where a widget lost you and whether guessing changed what you noticed.

## For each module (about 15 minutes)

1. **Before, 1 minute.** Answer the warm-up question in `session.md` and rate how well you think you understand this kind of module, from 1 to 5.
2. **Explore, 8 minutes at most.** Open the widget and think aloud, either into a voice memo or as quick typed notes. Notice:
   - your first action;
   - a control you missed or misread;
   - any "I know how these work" moment;
   - anything you trusted that turned out wrong.
3. **After, 4 minutes.** Close the widget. Answer the four transfer questions and the one troubleshooting question in `session.md`. Then write one sentence on why the module behaves as it does, and rate your understanding again.

## A few days later (5 minutes)

Answer the two delayed questions for each module from memory.

## Scoring

`node score.mjs session.md` scores your answers against the module's real output and prints, for each module and each widget:
- transfer accuracy;
- prediction accuracy before and after;
- the change in your self-rating.

Your think-aloud notes are the main result. They say why a widget did or didn't work.
