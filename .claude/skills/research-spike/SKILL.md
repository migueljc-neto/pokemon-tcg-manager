---
name: research-spike
description: Investigate an open technical question for this project (Google Cloud auth, Sheets/Drive API behaviour, TCGdex, Python tooling) before any code is written, and record the answer in docs/RESEARCH.md. Use when the user asks to research, explore, investigate or "spike" something, or picks a question from docs/RESEARCH.md.
---

# Research spike

Answer one question well, with sources, without changing app code.

## Steps

1. **Pin the question.** Restate it in one sentence and say what decision it unblocks. If it's vague, ask one clarifying question first.
2. **Check what's already known.** Read `CLAUDE.md`, `docs/DECISIONS.md`, `docs/SPEC.md` and the existing answers in `docs/RESEARCH.md`. Don't redo settled work.
3. **Go to primary sources.** Prefer official docs (developers.google.com, cloud.google.com, support.google.com, tcgdex.dev, the library's own docs or repo) over blogs and forums. Note the page and the date you read it. If sources disagree, say so.
4. **Verify by running it when cheap.** A short throwaway script in `scratch/` (git-ignored) that calls the API or library beats reading about it. Never put credentials in the repo; use environment variables or the keychain.
5. **Write it down** under the question in `docs/RESEARCH.md`:
   - **Answer:** 2–5 lines, plain.
   - **Evidence:** links, plus what you ran and what it returned.
   - **Implication:** what this means for the design, and any new question it raises.
   - **Checked:** date.
6. **Propose, don't decide.** If the answer suggests a decision, propose the line for `docs/DECISIONS.md` and ask the user before adding it.

## Out of scope

- Writing or refactoring app code (that comes after the spike).
- Changing the spec. Flag conflicts with `docs/SPEC.md` instead.
