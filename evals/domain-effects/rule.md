# Model the decision and its effects

Use this when a business decision changes state and causes something outside the program to happen.

Name the rule in the words a user would use. Find the part of the domain that can enforce it. Give that decision the facts it needs, including time or identity when they matter.

Make it possible to replay the decision without the outside world. Show what the decision changes, which effects it requests and when it refuses to act. Use the language's simplest way to express that difference. A returned value can be enough.

Keep the code that performs the effect at the boundary. Show what another attempt does after success or failure when retries are possible. Check both the decision and what the outside system actually receives.

Leave simple transformations alone. Add a type or an interface only if it rules out a real mistake or makes a real effect controllable.
