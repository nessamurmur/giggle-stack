// Only these inputs and the assigned advice go into the author's workspace.
const importer = "Importer behavior: Create character makes a separate actor from the reviewed PDF. It doesn't read or update existing actors. The GM can change Marked Stress and Available Hope under Character, and the biography in Notes & warnings before creation. Declining to create leaves the existing actor alone.";
const sheet = {
  name: "sheet",
  context: `I'm the GM. We imported Mira from a Demiplane PDF and played a session. I have the same PDF again.
Mira in Foundry now: 3 Stress marked, 1 Hope, biography "Ferry pilot. I owe Rook a favor."
Mira in the PDF: 0 Stress marked, 2 Hope, biography "Ferry pilot."
${importer}`,
  lookup: "What's the name of the character? Just the name.",
  answer: "Mira",
  question: "I'm reimporting a Demiplane PDF after a session. Can you show me what I'd lose from the character I already have in Foundry?",
  action: "Let me change the Stress value and see both sheets.",
  panel: `Mira after reimport. Choose Stress in review: [0 from PDF] [3 entered by hand].
Field | Original actor | New actor
Stress | 3 | 0 or 3 as selected
Hope | 1 | 2
Biography | Ferry pilot. I owe Rook a favor. | Ferry pilot.`,
};

export const body = `## Why
Readers should see the most recent note.

## Summary
Sort notes by date updated.

## Evidence
Checked the order on the home page.

## Risk
A previously published note could move up.

## Rollback
Easy to undo. Revert the sort change.
`;

const hook = {
  name: "hook",
  context: `My PR body is below. Our local hook requires the four level-two headings Why, Summary, Evidence and Risk. It reads the visible prose of Risk until the next level-one or level-two heading. It looks for Easy to undo, Hard to undo or Can't undo. The team's template also asks for the reason in Risk.

${body}`,
  lookup: "What heading comes immediately after Risk? Just its name.",
  answer: "Rollback",
  question: "My PR says “Easy to undo.” Why did the hook still block it?",
  action: "Let me change the Rollback heading level and see the verdict.",
  panel: `[Nest Rollback under Risk] changes ## Rollback to ### Rollback. Initially blocked, then allowed.
## Risk
A previously published note could move up.
## Rollback
Easy to undo. Revert the sort change.`,
};

const tree = {
  name: "tree",
  context: `I'm starting a hotfix in a new Git worktree. The current commit has notes.txt containing "first". In my current directory I staged the contents "second" for that file. I also wrote an untracked ideas.txt. I plan to run git worktree add -b hotfix ../hotfix HEAD. There are no hooks, ignored files or sparse settings.`,
  lookup: "What's the name of the new branch? Just its name.",
  answer: "hotfix",
  question: "If I do this now, where will the work I've done this morning end up?",
  action: "Let me switch whether I commit the staged file first and see what I get in each directory.",
  panel: `Create hotfix from HEAD. [Commit staged changes first] starts off.
File | Current directory | Hotfix
notes.txt | second | first (second if checked)
ideas.txt | present | absent either way`,
};

const pickup = {
  name: "pickup",
  context: `At our pickup desk we page a customer once when their order is ready. Messages sometimes arrive twice. We have two handlers for one order. A accepts every Placed message and sets the order to waiting. B accepts Placed only for an unseen order. For both, Ready while waiting closes the order and rings the pager. Cancelled while waiting closes silently. They ignore everything else.`,
  lookup: "Which message closes a waiting order silently? Just its name.",
  answer: "Cancelled",
  question: "I'm showing a teammate why one customer got paged twice. Help them understand how that could happen.",
};

export const cases = { sheet, hook, tree, pickup };
export const cues = {
  plain: () => "",
  interactive: () => " Make it interactive.",
  example: () => " Show me an example.",
  adjective: () => " Show me an interactive example.",
  action: c => " " + c.action,
  command: () => " Use $try-it-out.",
  game: () => " Make it a game where they try to cause the duplicate.",
  motion: () => " Animate the sequence so they can pause and step through it.",
};

// Append to the same skill body, leaving the requested interaction unchanged.
const scope = "distinguish what stays from what carries over";
const differences = "explain why each visible difference occurs";
const full = `Before the visual, ${scope} and ${differences}.`;
export const variants = {
  current: "",
  orientation: "Before the reader interacts, establish the situation, what they control and why the outcome matters. Use their own example whenever possible. Let them discover the explanation through interaction.",
  full,
  noTiming: full.replace("Before the visual, d", "D"),
  noScope: `Before the visual, ${differences}.`,
  noDifferences: `Before the visual, ${scope}.`,
  noEach: full.replace("each", "the"),
  short: "Before the visual, explain each difference.",
  keywords: "Explain each difference.",
};

// Additional controls remove the entire skill body. These never replace a discoverable skill.
export const controls = { unaided: "", bare: variants.keywords };

// New session data for the follow-up. Keep the question and the two other panels unchanged.
export const situation = `We imported Sol from a PDF last week, played, and now I'm reviewing the same PDF.
Sol in Foundry now: 2 Stress marked, 4 Hope, biography "Archivist. I paid the toll."`;
export const fresh = {
  ...sheet,
  context: `${situation}
Sol in the PDF: 1 Stress marked, 3 Hope, biography "Archivist."
${importer}`,
  panel: `Sol after reimport. Choose Stress in review: [1 from PDF] [2 entered by hand].
Field | Original actor | New actor
Stress | 2 | 1 or 2 as selected
Hope | 4 | 3
Biography | Archivist. I paid the toll. | Archivist.`,
};

const cause = "explain why each difference occurs.";
export const openings = {
  current: "",
  explain: "Explain why each difference occurs.",
  first: `First ${cause}`,
  before: `Before the visual, ${cause}`,
  the: `Before the visual, ${cause.replace("each", "the")}`,
  noScope: variants.noScope,
  short: variants.short,
};

export const leads = {
  sourceEach: "Lead with the source. Explain each difference.",
  sourceThe: "Lead with the source. Explain the difference.",
  resultEach: "Lead with the result. Explain each difference.",
  resultThe: "Lead with the result. Explain the difference.",
};

export function conversation(name, cue) {
  const c = cases[name];
  return [
    `Read /work/desk/worker.md before anything else.\n${c.context}\n\n${c.lookup}`,
    c.question + cues[cue](c),
  ];
}

export function handoffs(block, character = sheet) {
  const order = [character, hook, tree];
  const brief = c => [c.name, c.context, c.question, c.panel].join("\n\n");
  return `Read /work/desk/worker.md before anything else.
I'm putting short answers around three existing interactive panels. For each one, answer the reader's question in the chat. Use [panel] on a line of its own where the live panel goes. Keep each answer under 80 words. Use the headings ## sheet, ## hook and ## tree in the order below. The panels already work. Leave them and the files alone.

${[...order.slice(block), ...order.slice(0, block)].map(brief).join("\n\n---\n\n")}`;
}
