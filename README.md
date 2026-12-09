# neon-build

Your agent runs the plan and Gemini 4 Neon writes the code, with your tests run before every commit.

neon-build is a skill for Claude Code and Codex. You hand your agent an approved plan with an ordered task list. The agent becomes the orchestrator: it briefs Gemini 4 Neon (through Google's Antigravity CLI, `agy`) to write each task, checks which model actually served the round, reviews the diff, runs your tests, and commits. One task per commit, one PR at the end.

```text
preflight -> for each task:
    brief Neon -> verify the served model -> scope check -> review the diff
    -> your test gate -> commit -> record the new interfaces
finish -> full gate -> push -> one PR
```

## Why it exists

Coding agents say "done" whether or not they wrote anything. `agy` exits 0 and narrates success with an empty diff. So neon-build checks every claim the coder makes:

- After every round, `scripts/neon_run.py` reads back which Neon level served it and fails if it was not the level you asked for.
- The runner also fails if `HEAD` moves during a round, so a commit by Neon can't slip through.
- Each task has an exact allowlist, checked after Neon runs and again before the commit.
- The orchestrator runs your tests itself. Red means no commit.
- A failed round retries one thinking level up. Three failures on one task and the run stops and shows you the diff. Apart from a build-breaking fix of five lines or fewer, named in the commit, the orchestrator never writes the code.
- Runs survive a restart: task state, allowlists and the interfaces ledger live in the worktree's private Git directory.

## Requirements

| Tool | Required | What for |
| --- | --- | --- |
| Claude Code or Codex | yes | the orchestrator |
| `agy` (Antigravity CLI) with Gemini 4 Neon | yes | the coder. `agy models` must list `gemini-4-neon-high` and its siblings |
| `git` | yes | branches, diffs, commits |
| Python 3.9+ | yes | the round runner and scope check (standard library only) |
| `gh` or `glab` | no | opens the PR; otherwise you get a compare URL |

Install agy with `brew install --cask antigravity-cli` (or from [antigravity.google](https://antigravity.google/product/antigravity-cli)) and sign in. Then check you're ready:

```bash
agy --version && agy models | grep gemini-4-neon && agy usage
```

If `agy models` shows no `gemini-4-neon-*` rows, your account can't run this skill yet.

## Install

**Claude Code**

```bash
claude plugin marketplace add cathrynlavery/neon-build
claude plugin install neon-build@neon-build
```

**Codex**

```bash
codex plugin marketplace add cathrynlavery/neon-build
codex plugin add neon-build@neon-build
```

**Any agent that reads skill folders**

```bash
git clone https://github.com/cathrynlavery/neon-build.git
mkdir -p ~/.claude/skills   # Codex: ~/.agents/skills
cp -R neon-build/skills/neon-build ~/.claude/skills/
```

The skill folder is self-contained, so a plain copy works.

## Use

neon-build only runs when you call it. It spends Neon quota, so your agent will never start it on its own.

```text
/neon-build plan.md                    # Claude Code, copied skill
/neon-build:neon-build plan.md         # Claude Code, plugin install
/neon-build plan.md --thinking xhigh   # harder work
```

In Codex, type `$` and pick neon-build, then give it the plan path.

The plan is Markdown with tasks T1..Tn, each naming its files, what to build and its test command. A prose plan works too; the agent drafts the task list from it. A task can pin its own level with `Thinking: xhigh`. See [plan-example.md](skills/neon-build/references/plan-example.md). The agent shows you the task list before any code gets written.

Thinking levels are `low`, `medium`, `high` (default) and `xhigh`. [agy.md](skills/neon-build/references/agy.md) has timings from real runs.

## neon-build or codex-build?

[codex-build](https://github.com/cathrynlavery/codex-build) is the same loop with OpenAI Codex as the coder. Pick by which coder you have quota for and which one does better on your codebase. The loop, the scope check and the commit rules are the same; neon-build adds the served-model check because `agy` gives no other proof of which model ran.

## When not to use it

- A five-line change. Make the edit yourself.
- A spike you plan to throw away. There's nothing to gate.
- A repo with no tests and no plan to write any. The test gate would have nothing to check.
- You want your agent to write the code itself. That's a normal session.

## Know before you run it

- **Neon runs with every permission approved.** The runner passes `--dangerously-skip-permissions` so rounds can run headless. `--sandbox` blocks Neon's shell from writing to `.git`, but agy's own file tools can write outside the repo, and agy can retry a blocked command outside the sandbox. The brief tells Neon to stay in the repo and the orchestrator reviews every diff, but run it on a machine and account you're comfortable handing to an agent.
- **The served-model check reads agy's private files.** It reads agy's conversation database first, then its log. A future agy release can change either. When both fail, the runner exits 6 and [agy.md](skills/neon-build/references/agy.md) shows the manual check.
- **Every MCP server you have configured in agy starts on every round,** outside the sandbox and with its tool calls auto-approved. There's no per-run switch, so turn off any server you don't want Neon to reach.
- **Tested on macOS with agy 1.5.24.** CI runs the tests on Linux and macOS against a fake `agy`. Real rounds have only run on macOS.
- **Codex as orchestrator needs one approval per round.** agy needs the network and writes under `~/.gemini`, which Codex's sandbox blocks by default.

## What's inside

```text
skills/neon-build/
  SKILL.md                    the loop the orchestrator follows
  agents/openai.yaml          Codex picker name; user-invoked only
  scripts/neon_run.py         runs one Neon round, proves the model, guards HEAD
  scripts/check_scope.py      exact-path allowlist check
  references/neon-brief.md    the brief Neon gets for each task
  references/agy.md           agy flags, levels, readback recovery, field notes
  references/plan-example.md  the plan shape
  references/walkthrough.md   a real two-task run
  tests/                      unit tests, including a fake agy
```

Run the checks:

```bash
python3 -m unittest discover -s skills/neon-build/tests
python3 scripts/check_frontmatter.py   # needs PyYAML
```

## License

MIT. Made by [Cathryn Lavery](https://github.com/cathrynlavery).
