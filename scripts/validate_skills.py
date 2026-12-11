#!/usr/bin/env python3
"""Validate skill structure, frontmatter, links, and scripts in daily-skill.

Uses Python standard library only so it works anywhere with zero dependencies.
"""

from __future__ import annotations

import ast
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
ROOT_README = REPO_ROOT / "README.md"

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
CODE_FENCE_RE = re.compile(r"^```")


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Parse simple top-level YAML frontmatter (supports folded/literal scalars)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None

    fm: dict[str, str] = {}
    current_key: str | None = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal current_key, buf
        if current_key is not None:
            fm[current_key] = " ".join(s.strip() for s in buf if s.strip()).strip()
        current_key = None
        buf = []

    for line in lines[1:end_idx]:
        if not line.strip():
            continue
        if not line[0].isspace() and ":" in line:
            flush()
            key, val = line.split(":", 1)
            current_key = key.strip()
            val = val.strip()
            if val and val not in {">", ">-", "|", "|-"}:
                buf.append(val.strip("\"'"))
        elif current_key is not None:
            buf.append(line.strip())

    flush()
    return fm


def check_markdown_links(md_path: pathlib.Path) -> list[str]:
    """Verify local relative Markdown links resolve to existing files."""
    errors: list[str] = []
    in_fence = False
    for lineno, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), start=1):
        if CODE_FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in LINK_RE.finditer(line):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target = raw_target.split("#", 1)[0].split("?", 1)[0].strip()
            if not target:
                continue
            resolved = (md_path.parent / target).resolve()
            if not resolved.exists():
                rel = md_path.relative_to(REPO_ROOT)
                errors.append(f"{rel}:{lineno}: broken local link -> {raw_target}")
    return errors


def check_python_script(py_path: pathlib.Path) -> list[str]:
    """Check syntax, stdlib-only imports, and --help exit code."""
    errors: list[str] = []
    rel = py_path.relative_to(REPO_ROOT)

    source = py_path.read_text(encoding="utf-8")
    try:
        compile(source, str(py_path), "exec")
    except SyntaxError as exc:
        errors.append(f"{rel}: syntax error: {exc}")
        return errors

    tree = ast.parse(source, filename=str(py_path))
    stdlib = sys.stdlib_module_names
    local_modules = {p.stem for p in py_path.parent.glob("*.py")}

    non_stdlib: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top not in stdlib and top not in local_modules:
                    non_stdlib.add(top)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            top = node.module.split(".")[0]
            if top not in stdlib and top not in local_modules:
                non_stdlib.add(top)

    if non_stdlib:
        errors.append(
            f"{rel}: non-stdlib imports not allowed in skill scripts: {sorted(non_stdlib)}"
        )

    proc = subprocess.run(
        [sys.executable, str(py_path), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        errors.append(f"{rel}: `--help` exited with code {proc.returncode}: {proc.stderr.strip()}")

    return errors


def check_shell_script(sh_path: pathlib.Path) -> list[str]:
    """Check shebang and `bash -n` syntax."""
    errors: list[str] = []
    rel = sh_path.relative_to(REPO_ROOT)

    first_line = sh_path.read_text(encoding="utf-8").splitlines()[0] if sh_path.stat().st_size else ""
    if not first_line.startswith("#!") or "sh" not in first_line:
        errors.append(f"{rel}: missing or invalid shell shebang (got {first_line!r})")

    proc = subprocess.run(
        ["bash", "-n", str(sh_path)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        errors.append(f"{rel}: `bash -n` failed: {proc.stderr.strip()}")

    return errors


def main() -> int:
    errors: list[str] = []

    if not SKILLS_DIR.is_dir():
        print("ERROR: skills/ directory not found", file=sys.stderr)
        return 1

    root_readme_text = ROOT_README.read_text(encoding="utf-8") if ROOT_README.is_file() else ""
    if ROOT_README.is_file():
        errors.extend(check_markdown_links(ROOT_README))
    else:
        errors.append("README.md: missing repository root README.md")

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("skills/: no skill directories found")

    for skill_dir in skill_dirs:
        skill_name = skill_dir.name
        skill_md = skill_dir / "SKILL.md"

        if not skill_md.is_file():
            errors.append(f"skills/{skill_name}: missing SKILL.md")
        else:
            text = skill_md.read_text(encoding="utf-8")
            fm = parse_frontmatter(text)
            if fm is None:
                errors.append(f"skills/{skill_name}/SKILL.md: missing YAML frontmatter")
            else:
                if fm.get("name") != skill_name:
                    errors.append(
                        f"skills/{skill_name}/SKILL.md: frontmatter name {fm.get('name')!r} "
                        f"does not match directory name {skill_name!r}"
                    )
                if not fm.get("description"):
                    errors.append(f"skills/{skill_name}/SKILL.md: frontmatter description is empty")
            errors.extend(check_markdown_links(skill_md))

        for doc_name in ("README.md", "README.en.md"):
            doc_path = skill_dir / doc_name
            if not doc_path.is_file():
                errors.append(f"skills/{skill_name}: missing {doc_name}")
            else:
                errors.extend(check_markdown_links(doc_path))

        expected_ref = f"skills/{skill_name}/SKILL.md"
        if root_readme_text and expected_ref not in root_readme_text:
            errors.append(f"README.md: missing reference to {expected_ref}")

        scripts_dir = skill_dir / "scripts"
        if scripts_dir.is_dir():
            for py_path in sorted(scripts_dir.glob("*.py")):
                errors.extend(check_python_script(py_path))
            for sh_path in sorted(scripts_dir.glob("*.sh")):
                errors.extend(check_shell_script(sh_path))

    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"Validation passed for {len(skill_dirs)} skill(s): {', '.join(d.name for d in skill_dirs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
