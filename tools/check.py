"""Catalog checks: frontmatter, project leaks in generic layers, overlay references, thread coverage, domain map, digests.

Run: python3 -m tools.check [repo_root]
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

GENERIC_DIRS: tuple[str, ...] = ("roles", "knowledge", "standards")
PRIVATE_TERMS: tuple[str, ...] = (
    "nano", "baileyrd", "rusty_", "rusty-", "mill board", "mill_board", "remind-me",
    "pythrust", "mediboard", "dottius", "baileyai", "rusty mill",
)
_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_BACKTICKED = re.compile(r"`([a-z0-9][a-z0-9-]*)`")
_TOKEN = re.compile(r"[A-Za-z0-9._-]+")
DOMAIN_MAP = "domains.json"
DOMAIN_KINDS: tuple[str, ...] = ("knowledge", "standards")
DIGESTS = "knowledge/digests"
DIGEST_BYTES = 4096


@dataclass(frozen=True)
class Problem:
    """One failed check, tied to a file."""

    path: Path
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def frontmatter(text: str) -> dict[str, str]:
    """Return simple `key: value` frontmatter pairs, or {} when there is none."""
    match = _FRONTMATTER.match(text)
    if not match:
        return {}
    pairs = (line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    return {key.strip(): value.strip() for key, value in pairs}


def catalog_files(root: Path, folder: str) -> list[Path]:
    """Definition files in a folder: skips README and `_`-prefixed support files."""
    return sorted(
        p for p in (root / folder).glob("*.md")
        if p.name != "README.md" and not p.name.startswith("_")
    )


def check_frontmatter(path: Path) -> list[Problem]:
    """Frontmatter exists, `name` equals the file stem, `description` is set."""
    meta = frontmatter(path.read_text(encoding="utf-8"))
    if not meta:
        return [Problem(path, "missing frontmatter")]
    problems: list[Problem] = []
    if meta.get("name") != path.stem:
        problems.append(Problem(path, f"name {meta.get('name')!r} != file stem {path.stem!r}"))
    if not meta.get("description"):
        problems.append(Problem(path, "missing description"))
    return problems


def check_leaks(path: Path, terms: tuple[str, ...] = PRIVATE_TERMS) -> list[Problem]:
    """Generic files must not name private projects or people (whole words; `rusty_` style terms as prefixes)."""
    text = path.read_text(encoding="utf-8")
    return [
        Problem(path, f"private term {term!r} in a generic file")
        for term in terms
        if _term_pattern(term).search(text)
    ]


def _term_pattern(term: str) -> re.Pattern[str]:
    end = r"\b" if term[-1].isalnum() else ""
    return re.compile(rf"\b{re.escape(term)}{end}", re.IGNORECASE)


def overlay_section(text: str, heading: str) -> str:
    """Body of a `# heading` section, up to the next `# ` heading."""
    match = re.search(rf"^# {re.escape(heading)}\n(.*?)(?=^# |\Z)", text, re.DOTALL | re.MULTILINE)
    return match.group(1) if match else ""


def check_overlay(path: Path, root: Path) -> list[Problem]:
    """An overlay names a project and only references knowledge and standards that exist."""
    text = path.read_text(encoding="utf-8")
    problems: list[Problem] = []
    if not frontmatter(text).get("project"):
        problems.append(Problem(path, "missing `project` in frontmatter"))
    for heading, folder in (("Experts", "knowledge"), ("Standards", "standards")):
        for ref in _BACKTICKED.findall(overlay_section(text, heading)):
            if not (root / folder / f"{ref}.md").exists():
                problems.append(Problem(path, f"{heading}: `{ref}` not found in {folder}/"))
    return problems


def check_threads(root: Path) -> list[Problem]:
    """Every role has a thread prompt, and every thread prompt has a role."""
    roles = {p.stem for p in catalog_files(root, "roles")}
    threads = {p.stem for p in catalog_files(root, "threads")}
    missing = [Problem(root / "threads", f"no thread prompt for role {r!r}") for r in sorted(roles - threads)]
    orphan = [Problem(root / "threads", f"thread {t!r} has no role file") for t in sorted(threads - roles)]
    return missing + orphan


def check_domain_map(root: Path) -> list[Problem]:
    """`domains.json` maps a token to files in its kind's folder that exist; absent is fine.

    The token is a path segment for the skill-pack server, so it is `[A-Za-z0-9._-]+`, never `*`.
    """
    path = root / DOMAIN_MAP
    if not path.exists():
        return []
    try:
        domains = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        return [Problem(path, f"not JSON: {err}")]
    if not isinstance(domains, dict):
        return [Problem(path, "top level must be an object of domain tokens")]
    problems: list[Problem] = []
    for token, entry in domains.items():
        problems += _check_domain(path, root, token, entry)
    return problems


def _check_domain(path: Path, root: Path, token: str, entry: object) -> list[Problem]:
    if not _TOKEN.fullmatch(token) or token in (".", ".."):
        return [Problem(path, f"token {token!r} must be [A-Za-z0-9._-]+")]
    if not isinstance(entry, dict) or not entry:
        return [Problem(path, f"{token}: must be a non-empty object")]
    problems: list[Problem] = []
    for kind, files in entry.items():
        if kind not in DOMAIN_KINDS:
            problems.append(Problem(path, f"{token}: unknown key {kind!r}"))
            continue
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
            problems.append(Problem(path, f"{token}.{kind}: must be a list of paths"))
            continue
        folders = (Path(kind), Path(DIGESTS)) if kind == "knowledge" else (Path(kind),)
        problems += [
            Problem(path, f"{token}.{kind}: {f!r} is not a file in {kind}/")
            for f in files
            if Path(f).parent not in folders or not (root / f).is_file()
        ]
        if kind == "knowledge":
            problems += _check_pairs(path, token, files)
    return problems


def _check_pairs(path: Path, token: str, files: list[str]) -> list[Problem]:
    """Each mapped expert is listed with its digest, and each digest with its expert."""
    listed = set(files)
    problems: list[Problem] = []
    for f in files:
        parent, name = Path(f).parent, Path(f).name
        if parent == Path("knowledge") and f"{DIGESTS}/{name}" not in listed:
            problems.append(Problem(path, f"{token}.knowledge: {f!r} is listed without {DIGESTS}/{name}"))
        if parent == Path(DIGESTS) and f"knowledge/{name}" not in listed:
            problems.append(Problem(path, f"{token}.knowledge: {f!r} is listed without knowledge/{name}"))
    return problems


def check_digest(path: Path, root: Path) -> list[Problem]:
    """A digest fits the composer's budget and names the expert it summarizes."""
    problems: list[Problem] = []
    size = len(path.read_bytes())
    if size > DIGEST_BYTES:
        problems.append(Problem(path, f"{size} bytes, over the {DIGEST_BYTES}-byte digest cap"))
    source = f"knowledge/{path.name}"
    if frontmatter(path.read_text(encoding="utf-8")).get("digest_of") != source:
        problems.append(Problem(path, f"`digest_of` must be {source}"))
    elif not (root / source).is_file():
        problems.append(Problem(path, f"{source} does not exist"))
    return problems


def run(root: Path) -> list[Problem]:
    """All checks over the repo at `root`."""
    problems: list[Problem] = []
    for folder in GENERIC_DIRS:
        for path in catalog_files(root, folder):
            problems += check_frontmatter(path) + check_leaks(path)
    for path in catalog_files(root, DIGESTS):
        problems += check_frontmatter(path) + check_leaks(path) + check_digest(path, root)
    for path in catalog_files(root, "overlays"):
        problems += check_overlay(path, root)
    return problems + check_threads(root) + check_domain_map(root)


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    problems = run(root)
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
