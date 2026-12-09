#!/usr/bin/env python3
"""Check every skill's frontmatter, invocation pairing, links and version.

Fails when a SKILL.md frontmatter does not parse or lacks name/description,
when the name differs from the folder, when Claude and Codex disagree on
user-invoked vs model-invoked, when a relative link leaves the skill folder or
points nowhere, when the skill folder holds a symlink, or when the versions in
SKILL.md, the plugin manifests and CHANGELOG.md differ.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def check_skill(skill: Path, errors: list[str]) -> str | None:
    where = skill.relative_to(ROOT)
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        errors.append(f"{where}/SKILL.md: no frontmatter block")
        return None
    try:
        data = yaml.safe_load(m.group(1))
        if not isinstance(data, dict):
            raise yaml.YAMLError("frontmatter is not a mapping")
    except yaml.YAMLError as e:
        errors.append(f"{where}/SKILL.md: {str(e).splitlines()[0]}")
        return None
    for key in ("name", "description"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            errors.append(f"{where}/SKILL.md: missing `{key}`")
    if data.get("name") != skill.name:
        errors.append(f"{where}/SKILL.md: name {data.get('name')!r} differs from folder {skill.name!r}")
    if len(data.get("description") or "") > 1024:
        errors.append(f"{where}/SKILL.md: description over 1024 characters")

    user_invoked = data.get("disable-model-invocation") is True
    oa = skill / "agents" / "openai.yaml"
    implicit = (yaml.safe_load(oa.read_text()) or {}).get("policy", {}).get("allow_implicit_invocation", True) if oa.exists() else True
    if user_invoked == implicit:
        errors.append(f"{where}: disable-model-invocation and agents/openai.yaml allow_implicit_invocation disagree")

    for path in skill.rglob("*"):
        if path.is_symlink():
            errors.append(f"{path.relative_to(ROOT)}: symlink; vendor the file so the folder stands alone")
        elif path.suffix == ".md":
            for target in LINK.findall(path.read_text(encoding="utf-8")):
                if "://" in target:
                    continue
                dest = (path.parent / target).resolve()
                if not dest.is_relative_to(skill.resolve()) or not dest.exists():
                    errors.append(f"{path.relative_to(ROOT)}: link {target} leaves the skill folder or is missing")
    return str((data.get("metadata") or {}).get("version"))


def main() -> int:
    errors: list[str] = []
    versions = {}
    skills = sorted(ROOT.glob("skills/*/SKILL.md"))
    for skill_md in skills:
        versions[str(skill_md.relative_to(ROOT))] = check_skill(skill_md.parent, errors)
    if not skills:
        errors.append("no skills/*/SKILL.md found")
    for manifest in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
        versions[manifest] = json.loads((ROOT / manifest).read_text())["version"]
    for plugin in json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())["plugins"]:
        versions[".claude-plugin/marketplace.json"] = plugin.get("version")
    top = re.search(r"^## \[?(\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(), re.M)
    versions["CHANGELOG.md"] = top.group(1) if top else None
    if len(set(versions.values())) != 1:
        errors.append("versions differ: " + ", ".join(f"{k}={v}" for k, v in versions.items()))

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"frontmatter ok: {len(skills)} skill(s), version {versions['CHANGELOG.md']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
