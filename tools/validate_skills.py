#!/usr/bin/env python3
"""Check every skills/*/SKILL.md against the Agent Skills frontmatter rules.

Rules checked (https://agentskills.io/specification):
  - file starts with a YAML frontmatter block
  - name: 1-64 chars, lowercase a-z 0-9 and single hyphens, matches directory
  - description: 1-1024 chars
  - SKILL.md under 500 lines; referenced relative files exist
Standard library only (simple frontmatter parser for flat keys).
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\]\(((?:references|scripts|assets)/[^)]+)\)")


def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        if line and not line.startswith(" ") and ":" in line:
            k, v = line.split(":", 1)
            fields[k.strip()] = v.strip()
    return fields


def main():
    errors = 0
    skills = sorted(d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d)))
    for d in skills:
        path = os.path.join(ROOT, d, "SKILL.md")
        problems = []
        if not os.path.exists(path):
            problems.append("missing SKILL.md")
        else:
            text = open(path, encoding="utf-8").read()
            fm = frontmatter(text)
            if fm is None:
                problems.append("no frontmatter")
            else:
                name, desc = fm.get("name", ""), fm.get("description", "")
                if not (1 <= len(name) <= 64 and NAME_RE.match(name)):
                    problems.append(f"invalid name '{name}'")
                if name != d:
                    problems.append(f"name '{name}' does not match directory '{d}'")
                if not 1 <= len(desc) <= 1024:
                    problems.append(f"description length {len(desc)} not in 1..1024")
            if text.count("\n") >= 500:
                problems.append("SKILL.md has 500+ lines")
            for rel in LINK_RE.findall(text):
                if not os.path.exists(os.path.join(ROOT, d, rel)):
                    problems.append(f"broken link {rel}")
        status = "ok" if not problems else "FAIL: " + "; ".join(problems)
        print(f"{d:<28}{status}")
        errors += bool(problems)
    if not skills:
        print("no skills found")
        return 1
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
