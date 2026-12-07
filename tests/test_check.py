"""Tests for tools.check, plus the real repo passing it."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools import check

REPO = Path(__file__).resolve().parent.parent


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def agent(name: str, body: str = "body") -> str:
    return f"---\nname: {name}\ndescription: does things\n---\n\n{body}\n"


class FrontmatterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())

    def test_valid(self) -> None:
        path = write(self.root, "roles/planner.md", agent("planner"))
        self.assertEqual(check.check_frontmatter(path), [])

    def test_missing(self) -> None:
        path = write(self.root, "roles/planner.md", "# no frontmatter\n")
        self.assertEqual([p.message for p in check.check_frontmatter(path)], ["missing frontmatter"])

    def test_name_mismatch_and_no_description(self) -> None:
        path = write(self.root, "roles/planner.md", "---\nname: plan\n---\n")
        messages = [p.message for p in check.check_frontmatter(path)]
        self.assertEqual(len(messages), 2)
        self.assertIn("file stem", messages[0])


class LeakTest(unittest.TestCase):
    def test_flags_private_term_case_insensitively(self) -> None:
        root = Path(tempfile.mkdtemp())
        path = write(root, "knowledge/x.md", agent("x", "Used by Rusty_Term."))
        self.assertEqual(len(check.check_leaks(path)), 1)

    def test_word_boundary(self) -> None:
        root = Path(tempfile.mkdtemp())
        path = write(root, "knowledge/x.md", agent("x", "Timers in nanoseconds."))
        self.assertEqual(check.check_leaks(path), [])

    def test_clean_file(self) -> None:
        root = Path(tempfile.mkdtemp())
        path = write(root, "knowledge/x.md", agent("x", "Uses microsoft/terminal."))
        self.assertEqual(check.check_leaks(path), [])


class OverlayTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        write(self.root, "knowledge/windows-console-expert.md", agent("windows-console-expert"))
        write(self.root, "standards/rust.md", agent("rust"))

    def overlay(self, experts: str, standards: str, project: str = "demo") -> Path:
        text = f"---\nproject: {project}\n---\n\n# Experts\n{experts}\n\n# Standards\n{standards}\n"
        return write(self.root, "overlays/demo.md", text)

    def test_valid_references(self) -> None:
        path = self.overlay("- `windows-console-expert`: always", "- `rust`")
        self.assertEqual(check.check_overlay(path, self.root), [])

    def test_unknown_expert_and_standard(self) -> None:
        path = self.overlay("- `no-such-expert`", "- `cobol`")
        self.assertEqual(len(check.check_overlay(path, self.root)), 2)

    def test_missing_project(self) -> None:
        path = self.overlay("", "", project="")
        self.assertIn("project", check.check_overlay(path, self.root)[0].message)


class ThreadsTest(unittest.TestCase):
    def test_missing_and_orphan(self) -> None:
        root = Path(tempfile.mkdtemp())
        write(root, "roles/planner.md", agent("planner"))
        write(root, "roles/_protocol.md", "protocol")
        write(root, "threads/builder.md", "# Builder thread")
        write(root, "threads/_loop.md", "loop")
        messages = sorted(p.message for p in check.check_threads(root))
        self.assertEqual(len(messages), 2)
        self.assertTrue(any("planner" in m for m in messages))
        self.assertTrue(any("builder" in m for m in messages))


class DomainMapTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        write(self.root, "knowledge/rust-expert.md", agent("rust-expert"))
        write(self.root, "standards/rust.md", agent("rust"))

    def problems(self, text: str) -> list[str]:
        write(self.root, "domains.json", text)
        return [p.message for p in check.check_domain_map(self.root)]

    def test_absent_is_fine(self) -> None:
        self.assertEqual(check.check_domain_map(self.root), [])

    def test_valid(self) -> None:
        text = '{"rust": {"standards": ["standards/rust.md"]}}'
        self.assertEqual(self.problems(text), [])

    def test_not_json_or_not_object(self) -> None:
        self.assertIn("not JSON", self.problems("{")[0])
        self.assertIn("object", self.problems("[]")[0])

    def test_bad_tokens(self) -> None:
        for token in ("*", "a/b", "..", ""):
            with self.subTest(token=token):
                text = f'{{"{token}": {{"standards": ["standards/rust.md"]}}}}'
                self.assertIn("token", self.problems(text)[0])

    def test_digest_pairs(self) -> None:
        write(self.root, "knowledge/digests/rust-expert.md", agent("rust-expert"))
        both = '{"rust": {"knowledge": ["knowledge/rust-expert.md", "knowledge/digests/rust-expert.md"]}}'
        self.assertEqual(self.problems(both), [])
        self.assertIn("without knowledge/digests", self.problems('{"rust": {"knowledge": ["knowledge/rust-expert.md"]}}')[0])
        self.assertIn("without knowledge/rust", self.problems('{"rust": {"knowledge": ["knowledge/digests/rust-expert.md"]}}')[0])

    def test_bad_entries(self) -> None:
        cases = {
            '{"rust": {}}': "non-empty",
            '{"rust": {"roles": ["roles/x.md"]}}': "unknown key",
            '{"rust": {"knowledge": "knowledge/rust-expert.md"}}': "list of paths",
            '{"rust": {"knowledge": ["knowledge/missing.md"]}}': "not a file",
            '{"rust": {"knowledge": ["standards/rust.md"]}}': "not a file",
            '{"rust": {"standards": ["standards/../knowledge/rust-expert.md"]}}': "not a file",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIn(expected, self.problems(text)[0])


class DigestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        write(self.root, "knowledge/rust-expert.md", agent("rust-expert"))

    def digest(self, body: str = "short", source: str = "knowledge/rust-expert.md") -> list[str]:
        text = f"---\nname: rust-expert\ndescription: d\ndigest_of: {source}\n---\n\n{body}\n"
        path = write(self.root, "knowledge/digests/rust-expert.md", text)
        return [p.message for p in check.check_digest(path, self.root)]

    def test_valid(self) -> None:
        self.assertEqual(self.digest(), [])

    def test_over_cap(self) -> None:
        self.assertIn("digest cap", self.digest("x" * check.DIGEST_BYTES)[0])

    def test_wrong_or_missing_source(self) -> None:
        self.assertIn("digest_of", self.digest(source="knowledge/other-expert.md")[0])
        (self.root / "knowledge/rust-expert.md").unlink()
        self.assertIn("does not exist", self.digest()[0])


class RepoTest(unittest.TestCase):
    def test_repo_passes(self) -> None:
        problems = check.run(REPO)
        self.assertEqual(problems, [], "\n".join(map(str, problems)))


if __name__ == "__main__":
    unittest.main()
