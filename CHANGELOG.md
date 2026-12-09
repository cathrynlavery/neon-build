# Changelog

## 2.0.0 (2026-12-09)

First public release.

- `neon_run.py` maps agy's own failures to exit 5 instead of passing agy's
  exit code through, where it could look like a model mismatch (3) or a moved
  HEAD (4).
- New exit 6 when the served model cannot be read back, with the recovery
  steps in `references/agy.md`. A changed or unreadable conversation database
  falls back to the log label instead of crashing after the round ran.
- The `NEON-RUN` line gains `served_from=db|log|none`.
- Bad arguments, empty or missing briefs, a missing workdir and an unwritable
  state directory exit 2 with a message. Non-UTF-8 output from agy no longer
  crashes the runner after Neon has written files.
- Tests for `main()` against a fake agy on `PATH`.
- The skill is user-invoked only, in Claude Code and Codex.
- `SKILL.md` cut from 266 to 162 lines; agy details, thinking-level timings
  and field notes moved to `references/agy.md`.
- `check_scope.py` and its tests are vendored, so the skill folder stands alone.
  It now resolves `--repo` to the worktree's top level, so a subdirectory no
  longer hides or misnames changed files.
- Finish rebases onto the plan's base and pushes with `-u`, which works on a
  new branch; the PR opens against the plan's target.
- A task's `Thinking:` pin beats `--thinking`; tasks carry their own test
  command.
- A sample plan in `references/plan-example.md`.

## 1.0.0 (2026-12-04)

First version, used privately.
