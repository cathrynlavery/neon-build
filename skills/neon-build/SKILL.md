---
name: neon-build
description: "Execute an approved plan with Gemini 4 Neon (through the agy CLI) as the coder: one task per commit, tests before every commit, one PR."
disable-model-invocation: true
license: MIT
metadata:
  version: "2.0.0"
---

# neon-build

You are the **orchestrator**. Gemini 4 Neon, run headless through the `agy` CLI,
is the **coder**. You sequence the plan, write each brief, review each diff, run
the tests, commit and open the PR. Neon writes the product code, the tests and
the refactors. The one exception: a build-breaking fix of 5 lines or fewer is
yours to make, named as such in the commit body.

`SKILL_DIR` is the directory that holds this file. Every path below that is not
under `$SKILL_DIR` lives in the target repository.

## Input

`neon-build <plan-file> [--thinking low|medium|high|xhigh]`

The plan is Markdown with an ordered task list (T1..Tn). Each task names its
files, constraints and test command; [plan-example.md](references/plan-example.md)
shows the shape. A plan with prose but no task list: extract one and show it to
the user before any coding.

## Thinking level and escalation

Default `high`; a plan task may pin its own ("Thinking: xhigh"). Pick others
by the table in [agy.md](references/agy.md): `low` is for exact mechanical
edits, `xhigh` for cross-cutting or security-sensitive work.

A round **fails** when the diff is empty, the gate is red after Neon reported
done, or the approach needs a rewrite rather than a line note. After a failed
round, resume the same conversation one level up (xhigh is the ceiling) with
the failure evidence. A **nit**, a finding with an exact fix, goes back at the
same level. After three failed rounds on one task, stop and report the diff
and your diagnosis to the user; the coding stays with Neon.

## The round runner

```bash
python3 "$SKILL_DIR/scripts/neon_run.py" --thinking "$LEVEL" \
  [--conversation "$ID"] "$RUN_DIR/briefs/T1-r1.md" "$REPO_ROOT"
```

It pins the model, puts the prompt last, closes stdin, then reads back which
model served the round and whether HEAD moved. It prints Neon's reply, then one
line that it also appends to `$STATE_DIR/neon-runs.log`:

```text
NEON-RUN model=gemini-4-neon-high level=high served=high served_from=db status=SUCCESS agy_exit=0 exit=0 conversation=<id> secs=41 thinking_tokens=812 head=unchanged log=<path>
```

| Exit | Meaning | Your move |
| --- | --- | --- |
| 0 | The asked level served; HEAD unchanged | Review the round (Step 1.3) |
| 1 | agy finished without `status=SUCCESS`, or its output was not JSON | Read the reply; a failed round |
| 2 | Bad arguments or an empty brief | Fix the call |
| 3 | A different level served | Stop and tell the user |
| 4 | HEAD moved: Neon committed | Stop; show the user `git log -3` |
| 5 | agy is missing or exited non-zero | Read the printed stderr; check `agy usage` |
| 6 | The served model could not be read back | Recover by hand: [agy.md](references/agy.md), Readback |

If your own shell runs in a sandbox (Codex does), approve this one command to
run with network access and writes outside the repository; agy needs both.

## Step 0: Preflight, once

1. `agy --version`, `agy models` (lists `gemini-4-neon-<level>`), `agy usage`
   ("Gemini Models" rows above 0%). Neon missing or out of quota: stop and tell
   the user. Neon stays the coder unless the user picks another.
2. Ready probe at the run's level; it must exit 0:
   ```bash
   printf 'Reply with the single word READY\n' > "${TMPDIR:-/tmp}/neon-ready.md"
   python3 "$SKILL_DIR/scripts/neon_run.py" --thinking "$LEVEL" "${TMPDIR:-/tmp}/neon-ready.md" "${TMPDIR:-/tmp}"
   ```
3. Read the plan end to end: tasks, dependency order, per-task test commands,
   guardrails, branch, PR target, per-task levels.
4. Set `REPO_ROOT` (`git rev-parse --show-toplevel`), `GIT_DIR`
   (`git rev-parse --absolute-git-dir`, private to this worktree) and
   `STATE_DIR="$GIT_DIR/neon-build"`. If `$STATE_DIR/current` names a run for
   this branch, resume it: set `RUN_DIR`, reload its files, confirm its last
   commit is `HEAD`, run the scope check, continue at the first open task. A
   run for another branch, or one whose last commit is not `HEAD`: stop, ask.
5. New run: `git status --porcelain` must be empty (dirty: work in a separate
   worktree, or ask). Create or check out the plan's branch, never the default
   branch. Create `RUN_DIR="$STATE_DIR/runs/<run-id>"` and write the id to
   `current`:

   ```text
   $STATE_DIR/
     current                  # active run id
     neon-runs.log            # one NEON-RUN line per round (neon_run.py writes it)
     agy-logs/                # agy's own log per round
     runs/<run-id>/
       run.md                 # plan path and hash, branch, base, level policy, status
       tasks.md               # per task: goal, verbatim plan excerpt, levels, commit
       interfaces.md          # public surface each task created
       allowlists/T1.txt      # the task's files: exact paths, both sides of a rename
       briefs/T1-r1.md
   ```
6. Fill `tasks.md` and the allowlists for every task, show the user the ordered
   tasks with their levels in one short message, and start.

## Step 1: Per task

1. **Claim.** Launch only from a clean tree. Put the check in the same command
   as the round: `[ -z "$(git status --porcelain)" ] || { echo dirty >&2; exit 1; }`.
2. **Brief.** Fill [neon-brief.md](references/neon-brief.md) into
   `$RUN_DIR/briefs/<task>-r1.md` and run the round. Keep the `conversation=` id.
3. **Verify, then review.** Neon's reply is a claim; agy reports success with
   or without a diff.
   - The `NEON-RUN` line shows `exit=0`.
   - `git status --porcelain` is not empty. Empty: a failed round.
   - The scope check passes; non-zero is a hard stop:
     ```bash
     python3 "$SKILL_DIR/scripts/check_scope.py" --repo "$REPO_ROOT" \
       --allowlist "$RUN_DIR/allowlists/<task>.txt"
     ```
   - Read `git diff`: every line of a small diff; the interfaces and risky
     seams of a large one. Look for, in order: a bug, a risk, a scaling
     problem, risky logic without a test, a slow path, code the task did not
     need. Back each finding with a concrete failing case.
   - Open the tests Neon says it wrote; confirm they exist and assert behaviour.
   - Findings go in `briefs/<task>-r<n>.md` with evidence, run with
     `--conversation <id>` at the level the escalation rule gives.
4. **Gate.** Run the plan's test and build commands yourself. Red: back to
   step 3 with the output, as a failed round. Commit only on green.
5. **Commit.** Re-run the scope check, `git add` the task's paths by name, and
   commit `<type>: <imperative summary>` with a body: what changed, why, the
   gate evidence, `Neon level: r1 high, r2 xhigh`. Credit no tool or model.
6. **Ledger.** Append the public surface this task created to `interfaces.md`
   from the committed source (signatures, types, routes, config keys, paths),
   tagged with task id and commit; or "no public interface changes".
7. **Close.** In `tasks.md`: commit hash, gate result, levels, conversation id.
   Tell the user one line of progress.

## Step 2: Finish

1. Run the full gate once more: all tests, the build, any lint the plan names.
2. `git pull --rebase`, `git push` (never forced), and confirm `git status` is
   up to date.
3. Open one PR for the plan (`gh pr create`, `glab mr create`, or the compare
   URL). Body: context, a table of task, commit and Neon levels, test evidence,
   out of scope, follow-ups.
4. Stay with the PR: each review finding becomes a correction round through
   the same loop, until it merges or the user takes it over.
5. Mark `run.md` complete with the final commit, gate evidence and PR URL, and
   report: tasks done or blocked, commits, levels, PR URL, anything deferred.

## Rails

- Disk state is the truth; chat renders it. Secrets stay out of all of it.
- A live instruction from the user beats the plan; note it in the PR body.
- A committed task that later tasks built on turned out wrong: fix forward.
- Amend an allowlist only before Neon touches the file; log why in `tasks.md`.

[walkthrough.md](references/walkthrough.md) traces a real two-task run.
