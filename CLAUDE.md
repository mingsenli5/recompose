# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Sections 1-3 are from forrestchang/andrej-karpathy-skills (MIT licence); section 4 is adapted and "About this project" is added.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Turn every task into something that can be checked:
- Logic that could put a wrong number or fact in front of a judge (scoring, routing, checking the AI's replies): write a small test, then make it pass. "Fix the bug" → "Write a test that reproduces it, then make it pass."
- Everything else (pages, buttons, layout): no tests. Check it in the browser once, when the feature is finished, and give me a quick check I can do myself. "Open the page, click X, you should see Y."

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## About this project

**Who you're working with**
- I'm a beginner with some Python, and I'm new to Terminal. Explain in plain words, give exact commands to paste, and say what each one does.
- My Mac is Apple Silicon with Homebrew, Node and uv. Use uv for Python (`uv add`, `uv run`).

**How we build**
- Read BRIEF.md at the start of every session: it's the plan. After each feature works and I've committed, update its status and the Status section. Ask before changing anything else in it.
- One feature at a time. Never end a step with the app broken.
- Hackathon pace: work through a whole feature without stopping after each small step. Stop early only if something breaks or needs my decision.
- When the feature works, give me the exact git commands to save it, with a short message.
- Keep answers short: what changed, how to check it, and the commands. Explain more only when I ask why.
- Ask before a big restructure or adding a new library. For small choices, say what you chose and carry on.
- Keep parts in separate small files, so teammates aren't editing the same file at once.
- Never push to GitHub or run `gh` commands. I do the pushing myself.

**Keys and AI calls**
- API keys never go in the code or the chat. Read them from a `.env` file, and make sure `.env` is in `.gitignore`.
- When calling Claude, use a current model ID (check it isn't retired) and set max_tokens generously, because thinking counts towards it. Check the reply in code before using it.

**Libraries**
- Before writing code with a library, check its current documentation with Context7 if it's available. Libraries change faster than your training data.
- MediaPipe: use the Tasks API (mediapipe 1.x). `mp.solutions` no longer exists.

**No hidden fakes**
- If anything is mocked, hard-coded or faked, label it with a comment in the code and tell me.

**DurHack rules**
- When you add a library or framework, add it to the README's "Built with" list.
- Keep the README's note on how AI was used up to date.

**When something breaks**
- Read the full error, reproduce it, and explain the cause before changing code.
- If two fixes fail, stop and say so, and suggest going back to the last commit.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
