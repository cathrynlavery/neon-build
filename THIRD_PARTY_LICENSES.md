# Third-party licenses

neon-build is MIT-licensed (see [LICENSE](LICENSE)).

`skills/neon-build/scripts/check_scope.py` and its test come from
[codex-build](https://github.com/cathrynlavery/codex-build), by the same author
under the same MIT license, with one change: `--repo` resolves to the
worktree's top level. Nothing else is vendored.

neon-build runs tools you install and license separately:

| Tool | Role | Upstream |
| --- | --- | --- |
| Antigravity CLI (`agy`) | runs Gemini 4 Neon | Google; its own terms of service apply |
| Git | version control | https://git-scm.com |
| GitHub CLI (`gh`), optional | opens the PR | https://github.com/cli/cli |
| GitLab CLI (`glab`), optional | opens the MR | https://gitlab.com/gitlab-org/cli |
