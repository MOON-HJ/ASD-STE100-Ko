import ast
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HOOK = HERE / "lint_hook.py"
SAMPLES = ROOT / "evals" / "samples"
sys.path.insert(0, str(ROOT / "src"))

from asd_ste100_ko import lint as L  # noqa: E402
from asd_ste100_ko import rules as R  # noqa: E402

SELF_DOCS = [
    "README.md",
    "AGENTS.md",
    "prompts/system-prompt.md",
    "output-styles/asd-ste100-ko.md",
    "skills/asd-ste100-ko/SKILL.md",
    "skills/asd-ste100-ko/references/rule-catalog.md",
    "skills/asd-ste100-ko/references/reply-format.md",
    "skills/asd-ste100-ko/references/document-format.md",
    "skills/asd-ste100-ko/references/slop-list.md",
    "skills/asd-ste100-ko/references/word-swaps.md",
]


def run_hook(event):
    proc = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(event, ensure_ascii=False),
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


def table_rows(path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| ") or line.startswith("| #"):
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        rows.append(cells)
    return rows


class DataSyncTest(unittest.TestCase):
    def test_slop_list_matches_json(self):
        entries = json.loads((ROOT / "data" / "slop.json").read_text(encoding="utf-8"))["entries"]
        rows = table_rows(ROOT / "skills" / "asd-ste100-ko" / "references" / "slop-list.md")
        self.assertEqual(len(rows), len(entries))
        for index, (row, entry) in enumerate(zip(rows, entries), 1):
            self.assertEqual(row[0], str(index))
            self.assertEqual(row[1], f"`{entry['phrase']}`")
            self.assertEqual(row[2], entry["kind"])
            self.assertEqual(row[3], entry["replace"])
            self.assertEqual(row[4], entry["severity"])
            self.assertEqual(row[5], "검사" if entry["regex"] else "미검사")

    def test_word_swaps_matches_json(self):
        entries = json.loads((ROOT / "data" / "word-swaps.json").read_text(encoding="utf-8"))["entries"]
        rows = table_rows(ROOT / "skills" / "asd-ste100-ko" / "references" / "word-swaps.md")
        self.assertEqual(len(rows), len(entries))
        for index, (row, entry) in enumerate(zip(rows, entries), 1):
            self.assertEqual(row[0], str(index))
            self.assertEqual(row[1], entry["avoid"] or "-")
            self.assertEqual(row[2], entry["use"])
            self.assertEqual(row[3], entry["note"] or "-")

    def test_every_entry_has_replacement_and_valid_regex(self):
        for name in ("slop.json", "word-swaps.json"):
            for entry in json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))["entries"]:
                if entry.get("regex"):
                    re.compile(entry["regex"])
        for entry in json.loads((ROOT / "data" / "slop.json").read_text(encoding="utf-8"))["entries"]:
            self.assertTrue(entry["replace"], entry["id"])
            self.assertIn(entry["severity"], ("error", "warning"))


class SampleTest(unittest.TestCase):
    def test_samples_match_expected(self):
        expected = json.loads((SAMPLES / "expected.json").read_text(encoding="utf-8"))
        self.assertTrue(expected)
        for name, want in expected.items():
            with self.subTest(name=name):
                result = L.lint((SAMPLES / name).read_text(encoding="utf-8"), want["type"])
                self.assertEqual(result["errors_total"], want["errors_total"])
                self.assertEqual(result["warnings_total"], want["warnings_total"])
                if want["type"] == "reply":
                    self.assertEqual(result["visible_total"], want["visible_total"])
                self.assertEqual(dict(Counter(h["check"] for h in result["hits"])), want["checks"])

    def test_compliant_samples_are_clean(self):
        for path in SAMPLES.iterdir():
            if path.name.startswith(("doc-compliant", "reply-compliant")):
                kind = "reply" if path.suffix == ".txt" else "doc"
                result = L.lint(path.read_text(encoding="utf-8"), kind)
                self.assertEqual(result["errors_total"] + result["warnings_total"], 0, path.name)


class LinterTest(unittest.TestCase):
    def checks(self, text, kind="doc"):
        return Counter(h["check"] for h in L.lint(text, kind)["hits"])

    def test_code_is_not_counted(self):
        text = "설명입니다.\n\n```\n배포를 진행합니다 — 끝; 에러\n```\n\n`배포를 진행합니다;` 값입니다.\n"
        self.assertEqual(self.checks(text), Counter())

    def test_off_region_is_not_counted(self):
        text = "<!-- asd-ste100-ko: off -->\n배포를 진행합니다 — 끝.\n<!-- asd-ste100-ko: on -->\n설명입니다.\n"
        self.assertEqual(self.checks(text), Counter())

    def test_procedural_limit_is_15(self):
        words = " ".join(["단어"] * 15)
        self.assertEqual(self.checks(f"{words} 실행하세요.")["sentence_length"], 1)
        self.assertEqual(self.checks(f"{' '.join(['단어'] * 14)} 실행하세요.")["sentence_length"], 0)

    def test_descriptive_limit_is_20(self):
        self.assertEqual(self.checks(f"{' '.join(['단어'] * 19)} 있습니다.")["sentence_length"], 0)
        self.assertEqual(self.checks(f"{' '.join(['단어'] * 20)} 있습니다.")["sentence_length"], 1)

    def test_paragraph_limit_is_6(self):
        self.assertEqual(self.checks(" ".join(["설명입니다."] * 7))["paragraph_length"], 1)
        self.assertEqual(self.checks(" ".join(["설명입니다."] * 6))["paragraph_length"], 0)

    def test_nominal_ending_only_in_doc(self):
        self.assertEqual(self.checks("테스트를 확인함.")["nominal_ending"], 1)
        self.assertEqual(self.checks("기능 포함.")["nominal_ending"], 0)
        self.assertEqual(self.checks("테스트를 확인함.", "reply")["nominal_ending"], 0)

    def test_will_be_needs_rieul(self):
        self.assertEqual(self.checks("곧 끝날 것입니다.")["hedge"], 1)
        self.assertEqual(self.checks("이것이 바로 그 것입니다.")["hedge"], 0)

    def test_reply_bullet_ending(self):
        text = "결과 공유\n- 분리 완료\n- 확인 필요\n- 테스트를 고쳤습니다\n- 다시 돌려 볼게요\n"
        self.assertEqual(self.checks(text, "reply")["bullet_ending"], 2)

    def test_reply_table_index(self):
        good = "비교 결과\n\n| # | 안 |\n|---|---|\n| 1 | 캐시 |\n"
        bad = "비교 결과\n\n| 안 | 위험 |\n|---|---|\n| 캐시 | 낮음 |\n"
        self.assertEqual(self.checks(good, "reply")["table_index"], 0)
        self.assertEqual(self.checks(bad, "reply")["table_index"], 1)

    def test_reply_lead_structure_and_headers(self):
        self.assertEqual(self.checks("## 결과\n분리 완료\n", "reply")["lead_structure"], 1)
        self.assertEqual(self.checks("결과 공유\n\n## 세부\n분리 완료\n", "reply")["headers"], 1)

    def test_english_slop_case_insensitive(self):
        self.assertEqual(self.checks("We Leverage a robust cache.")["slop"], 2)

    def test_python39_syntax(self):
        for path in list((ROOT / "src" / "asd_ste100_ko").glob("*.py")) + [HOOK, pathlib.Path(__file__)]:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=(3, 9))


class SelfDocsTest(unittest.TestCase):
    def test_self_docs_have_no_errors(self):
        for rel in SELF_DOCS:
            path = ROOT / rel
            if not path.exists():
                continue
            with self.subTest(doc=rel):
                hits = [h for h in L.lint(path.read_text(encoding="utf-8"), "doc")["hits"] if h["severity"] == "error"]
                self.assertEqual(hits, [])


class StopHookTest(unittest.TestCase):
    def test_bad_reply_gets_system_message(self):
        code, out, _ = run_hook({
            "hook_event_name": "Stop",
            "last_assistant_message": "좋은 질문입니다! **결론**적으로 — 완료했습니다.",
        })
        self.assertEqual(code, 0)
        message = json.loads(out)["systemMessage"]
        for word in ("굵은 글씨", "em-dash", "인사말"):
            self.assertIn(word, message)

    def test_good_reply_is_silent(self):
        code, out, _ = run_hook({
            "hook_event_name": "Stop",
            "last_assistant_message": (SAMPLES / "reply-compliant.txt").read_text(encoding="utf-8"),
        })
        self.assertEqual((code, out), (0, ""))

    def test_english_reply_is_skipped(self):
        code, out, _ = run_hook({
            "hook_event_name": "Stop",
            "last_assistant_message": "Great question! **Done** — it works.",
        })
        self.assertEqual((code, out), (0, ""))

    def test_bad_input_exits_zero(self):
        proc = subprocess.run([sys.executable, str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)


class PostToolUseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = self.dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def event(self, path, tool="Write", **tool_input):
        return {
            "hook_event_name": "PostToolUse",
            "tool_name": tool,
            "tool_input": {"file_path": str(path), **tool_input},
            "cwd": str(self.dir),
        }

    def test_violations_exit_2_with_stderr(self):
        path = self.write("doc.md", (SAMPLES / "doc-violations.md").read_text(encoding="utf-8"))
        code, out, err = run_hook(self.event(path))
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("ASD-STE100-Ko: doc.md", err)
        listed = [line for line in err.splitlines() if line.startswith("  ") and "번 줄" in line]
        self.assertEqual(len(listed), 12)
        self.assertIn("외 6건", err)

    def test_clean_file_exits_0(self):
        path = self.write("doc.md", (SAMPLES / "doc-compliant.md").read_text(encoding="utf-8"))
        self.assertEqual(run_hook(self.event(path))[0], 0)

    def test_claude_dir_is_skipped(self):
        path = self.write(".claude/notes.md", "배포를 진행합니다 — 끝.\n")
        self.assertEqual(run_hook(self.event(path))[0], 0)

    def test_low_hangul_is_skipped(self):
        path = self.write("en.md", "This is an English document — robust and seamless. 진행합니다.\n")
        self.assertEqual(run_hook(self.event(path))[0], 0)

    def test_non_markdown_is_skipped(self):
        path = self.write("a.txt", "배포를 진행합니다 — 끝.\n")
        self.assertEqual(run_hook(self.event(path))[0], 0)

    def test_relative_path_uses_cwd(self):
        self.write("doc.md", "배포를 진행합니다.\n")
        self.assertEqual(run_hook(self.event("doc.md"))[0], 2)

    def test_edit_reports_only_edited_lines(self):
        text = "배포를 진행합니다.\n\n설명입니다.\n\n새 문장에 대해 씁니다.\n"
        path = self.write("doc.md", text)
        code, _, err = run_hook(self.event(path, "Edit", old_string="x", new_string="새 문장에 대해 씁니다."))
        self.assertEqual(code, 2)
        self.assertIn("5번 줄", err)
        self.assertNotIn("1번 줄", err)


if __name__ == "__main__":
    os.chdir(ROOT)
    unittest.main()
