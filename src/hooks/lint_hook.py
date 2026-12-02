#!/usr/bin/env python3
"""ASD-STE100-Ko 글쓰기 점검 훅. 알리기만 하고 막지 않는다.

PostToolUse(Write|Edit, .md): 파일을 doc 모드로 검사해 위반을 stderr로 최대 MAX_HITS건 내고 2로 끝낸다.
Stop: last_assistant_message가 한국어이면 답변 규칙을 점검해 위반이 있을 때만 systemMessage를 낸다. 항상 0으로 끝낸다.
"""
import json
import pathlib
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

MAX_HITS = 12
MIN_HANGUL_RATIO = 0.3
CLAUDE_DIR = ".claude"
STOP_ORDER = (
    "bold", "em_dash", "emoji", "bullet_ending", "table_index", "opener", "closer", "slop",
)


def load():
    try:
        from asd_ste100_ko import lint, rules, text
        return lint, rules, text
    except Exception:
        return None


def _target(path, cwd):
    p = pathlib.Path(path).expanduser()
    if not p.is_absolute():
        p = pathlib.Path(cwd or ".") / p
    return p


def _skipped(target):
    return CLAUDE_DIR in target.parts or CLAUDE_DIR in target.resolve().parts


def _edited_lines(event, text):
    tool_input = event.get("tool_input") or {}
    if event.get("tool_name") != "Edit" or tool_input.get("replace_all"):
        return None
    new = tool_input.get("new_string")
    if not isinstance(new, str) or not new.strip():
        return None
    first = text.find(new)
    if first < 0 or text.find(new, first + 1) >= 0:
        return None
    start = text.count("\n", 0, first) + 1
    return start, start + new.count("\n")


def post_tool_use(event):
    path = (event.get("tool_input") or {}).get("file_path") or ""
    if not path.endswith(".md"):
        return 0
    modules = load()
    if modules is None:
        return 0
    lint, rules, text_mod = modules
    target = _target(path, event.get("cwd"))
    if _skipped(target):
        return 0
    try:
        text = text_mod.nfc(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return 0
    if text_mod.hangul_ratio(text) < MIN_HANGUL_RATIO:
        return 0
    hits = lint.lint(text, "doc")["hits"]
    edited = _edited_lines(event, text)
    if edited:
        hits = [h for h in hits if edited[0] <= h["line"] <= edited[1]]
    if not hits:
        return 0
    hits.sort(key=lambda h: (h["severity"] != "error", h["line"]))
    errors = sum(1 for h in hits if h["severity"] == "error")
    out = [f"ASD-STE100-Ko: {target.name} 오류 {errors}건, 경고 {len(hits) - errors}건"]
    for h in hits[:MAX_HITS]:
        label = rules.LABELS.get(h["check"], h["check"])
        severity = rules.SEVERITY_LABELS[h["severity"]]
        out.append(f"  {h['line']}번 줄 {h['rule']} {label}({severity}): {h['text']}")
    if len(hits) > MAX_HITS:
        out.append(f"  외 {len(hits) - MAX_HITS}건")
    out.append("방금 쓴 파일의 위 항목을 고친 뒤 계속하세요.")
    sys.stderr.write("\n".join(out) + "\n")
    return 2


def stop(event):
    reply = event.get("last_assistant_message") or ""
    modules = load()
    if not reply or modules is None:
        return 0
    lint, rules, text_mod = modules
    if text_mod.hangul_ratio(reply) < MIN_HANGUL_RATIO:
        return 0
    counts = Counter(h["check"] for h in lint.lint(reply, "reply")["hits"]
                     if h["check"] in rules.VISIBLE_CHECKS)
    problems = [f"{rules.LABELS[c]} {counts[c]}건" for c in STOP_ORDER if counts[c]]
    if problems:
        message = "ASD-STE100-Ko 답변 점검: " + ", ".join(problems) + ". 다음 답변부터 고칠 것."
        print(json.dumps({"systemMessage": message}, ensure_ascii=False))
    return 0


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0
    try:
        name = event.get("hook_event_name", "")
        if name == "PostToolUse":
            return post_tool_use(event)
        if name == "Stop":
            return stop(event)
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
