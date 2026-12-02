import argparse
import json
import re
import sys

from . import rules as R
from .text import eojeol_count, line_of, mask, nfc, unlink

RULE_OF = {
    "sentence_length": "C1",
    "paragraph_length": "C1",
    "double_passive": "C3",
    "by_agent": "C3",
    "progressive": "C4",
    "if_word": "C5",
    "trailing_exception": "C5",
    "semicolon": "C9",
    "em_dash": "C9",
    "slop": "C10",
    "exclamation": "C10",
    "emoji": "C10",
    "bold_lead": "C10",
    "hedge": "C11",
    "nominal_ending": "D2",
    "lead_structure": "R1",
    "bullet_ending": "R2",
    "bullet_length": "R3",
    "table_index": "R5",
    "bold": "R6",
    "headers": "R6",
    "aside": "R8",
    "opener": "R9",
    "closer": "R9",
    "narration": "R9",
}


def _hit(hits, line, check, severity, text, rule=None):
    hits.append({
        "line": line,
        "rule": rule or RULE_OF[check],
        "check": check,
        "severity": severity,
        "text": text.strip()[:80],
    })


def _excerpt(view, start, end):
    line_start = view.rfind("\n", 0, start) + 1
    line_end = view.find("\n", end)
    line_end = len(view) if line_end < 0 else line_end
    left = max(line_start, start - 12)
    return view[left:min(line_end, end + 12)]


def _scan(hits, raw, view, pattern, check, severity, rule=None, label=None):
    for m in pattern.finditer(view):
        _hit(hits, line_of(view, m.start()), check, severity,
             label or _excerpt(raw, m.start(), m.end()), rule)


def _blocks(lines):
    """줄을 문단·목록 항목·표·헤더 단위로 묶는다. (종류, 시작 줄 번호, 줄 색인 목록)을 낸다."""
    blocks, current = [], None

    def close():
        nonlocal current
        if current:
            blocks.append(current)
        current = None

    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            close()
            continue
        if _skipped_line(line):
            close()
            continue
        if R.HEADING.match(line):
            close()
            blocks.append(("heading", index, [index]))
            continue
        if R.TABLE_ROW.match(line):
            if current and current[0] == "table":
                current[2].append(index)
            else:
                close()
                current = ("table", index, [index])
            continue
        if R.BLOCKQUOTE.match(line):
            close()
            continue
        if R.LIST_ITEM.match(line):
            close()
            current = ("item", index, [index])
            continue
        if current and current[0] in ("item", "paragraph"):
            current[2].append(index)
            continue
        close()
        current = ("paragraph", index, [index])
    close()
    return blocks


def _skipped_line(line):
    return bool(R.HTML_LINE.match(line) or R.RULE_LINE.match(line))


def _body_start(line, first_of_item):
    if first_of_item:
        m = R.LIST_ITEM.match(line)
        if m:
            return m.start(3)
    return len(line) - len(line.lstrip())


def _joined(lines, other, indexes, item):
    parts, other_parts, starts, offset = [], [], [], 0
    for k, index in enumerate(indexes):
        cut = _body_start(lines[index], item and k == 0)
        body = lines[index][cut:]
        starts.append((offset, index))
        parts.append(body)
        other_parts.append(other[index][cut:])
        offset += len(body) + 1
    return " ".join(parts), " ".join(other_parts), starts


def _line_at(starts, pos):
    line = starts[0][1]
    for offset, index in starts:
        if offset <= pos:
            line = index
    return line + 1


SENTENCE_BREAK = re.compile(r"(?<=[.?!])\s+")
TRAILING = re.compile(r"[\s.,:!?)\]\"'”’…]+$")
LAST_HANGUL = re.compile(r"([가-힣]+)[^가-힣]*$")


def _sentences(text):
    pos = 0
    for part in SENTENCE_BREAK.split(text):
        start = text.find(part, pos)
        pos = start + len(part)
        if part.strip():
            yield start, part.strip()


def _limit(sentence):
    tail = TRAILING.sub("", sentence)
    if R.PROCEDURAL_END.search(tail):
        return R.PROCEDURAL_LIMIT
    return R.DESCRIPTIVE_LIMIT


def _last_hangul(sentence):
    m = LAST_HANGUL.search(sentence)
    return m.group(1) if m else ""


def _nominal(sentence):
    tail = TRAILING.sub("", sentence)
    m = re.search(r"([가-힣]+)$", tail)
    if not m:
        return False
    token = m.group(1)
    if token.endswith(R.NOMINAL_EXCEPTIONS):
        return False
    if token.endswith(R.NOMINAL_SUFFIXES):
        return True
    if token.endswith("됨") and len(token) >= 2:
        return True
    return token.endswith(("함", "임")) and len(token) >= 3


def _prose_checks(hits, lines, quiet_lines, kind):
    blocks = _blocks(lines)
    for block_kind, start, indexes in blocks:
        if block_kind not in ("paragraph", "item"):
            continue
        item = block_kind == "item"
        text, quiet, starts = _joined(lines, quiet_lines, indexes, item)
        text = unlink(text)
        count = 0
        for offset, sentence in _sentences(text):
            count += 1
            line = _line_at(starts, offset)
            words = eojeol_count(sentence)
            limit = _limit(sentence)
            if words > limit:
                _hit(hits, line, "sentence_length", "error", f"{words}어절(상한 {limit}): {sentence[:40]}")
            quiet_sentence = quiet[offset:offset + len(sentence)]
            if kind == "doc" and _nominal(quiet_sentence):
                _hit(hits, line, "nominal_ending", "error", sentence[-30:])
        if block_kind == "paragraph" and count > R.PARAGRAPH_LIMIT:
            _hit(hits, start + 1, "paragraph_length", "warning", f"{count}문장(상한 {R.PARAGRAPH_LIMIT})")
        if kind == "doc" and block_kind == "paragraph" and R.BOLD_LEAD.match(lines[start]):
            _hit(hits, start + 1, "bold_lead", "error", lines[start])
    return blocks


def _pattern_checks(hits, raw, quiet):
    for entry, pattern in R.slop_patterns():
        _scan(hits, raw, quiet, pattern, "slop", entry["severity"])
    for entry, pattern in R.word_swap_patterns():
        for m in pattern.finditer(quiet):
            _hit(hits, line_of(quiet, m.start()), "word_swap", "warning",
                 f"{m.group(0)} → {entry['use']}", entry["rule"])
    _scan(hits, raw, quiet, R.DOUBLE_PASSIVE, "double_passive", "error")
    _scan(hits, raw, quiet, R.BY_AGENT, "by_agent", "error")
    _scan(hits, raw, quiet, R.PROGRESSIVE, "progressive", "warning")
    _scan(hits, raw, quiet, R.IF_WORD, "if_word", "error")
    _scan(hits, raw, quiet, R.TRAILING_EXCEPTION, "trailing_exception", "error")
    _scan(hits, raw, quiet, R.SEMICOLON, "semicolon", "error")
    _scan(hits, raw, quiet, R.EM_DASH, "em_dash", "error")
    _scan(hits, raw, quiet, R.EXCLAMATION, "exclamation", "error")
    _scan(hits, raw, quiet, R.EMOJI, "emoji", "error")
    for pattern in R.HEDGES:
        _scan(hits, raw, quiet, pattern, "hedge", "error")
    for m in R.WILL_BE.finditer(quiet):
        if R.has_rieul_final(m.group(1)[-1]):
            _hit(hits, line_of(quiet, m.start()), "hedge", "error", m.group(0))


def _reply_checks(hits, raw, lines, quiet_lines, blocks):
    nonblank = [i for i, line in enumerate(lines) if line.strip()]
    if not nonblank:
        return
    first, last = nonblank[0], nonblank[-1]
    if R.HEADING.match(lines[first]) or R.LIST_ITEM.match(lines[first]) or R.TABLE_ROW.match(lines[first]):
        _hit(hits, first + 1, "lead_structure", "error", lines[first])
    if R.OPENER.match(quiet_lines[first]):
        _hit(hits, first + 1, "opener", "error", lines[first])
    if R.CLOSER.search(quiet_lines[last]):
        _hit(hits, last + 1, "closer", "error", lines[last])
    for i, line in enumerate(quiet_lines):
        if R.NARRATION.search(line):
            _hit(hits, i + 1, "narration", "error", lines[i])
        for _ in R.BOLD.finditer(lines[i]):
            _hit(hits, i + 1, "bold", "error", lines[i])
    headings = [b for b in blocks if b[0] == "heading"]
    too_many = len(raw) <= R.SHORT_REPLY_CHARS or len(headings) > R.LONG_REPLY_HEADERS
    if headings and too_many:
        _hit(hits, headings[0][1] + 1, "headers", "error", f"헤더 {len(headings)}개")
    for block_kind, start, indexes in blocks:
        if block_kind == "item":
            _, body, _ = _joined(lines, quiet_lines, indexes, True)
            ending = _last_hangul(TRAILING.sub("", body))
            if ending and R.PREDICATE_END.search(ending):
                _hit(hits, start + 1, "bullet_ending", "error", lines[start])
            if len(body.strip()) > R.BULLET_CHAR_LIMIT or len(indexes) > 2:
                _hit(hits, start + 1, "bullet_length", "warning", lines[start])
        if block_kind in ("item", "paragraph") and R.ASIDE_PARAGRAPH.match(quiet_lines[start]):
            _hit(hits, start + 1, "aside", "error", lines[start])
        if block_kind == "table" and len(indexes) >= 2 and R.TABLE_SEPARATOR.match(lines[indexes[1]]):
            cells = [c.strip() for c in lines[indexes[0]].strip().strip("|").split("|")]
            if cells and cells[0] != "#":
                _hit(hits, start + 1, "table_index", "error", lines[start])


def lint(text, kind="doc"):
    raw = nfc(text)
    structural = mask(raw, quotes=False, keep_tokens=True)
    quiet = mask(raw, quotes=True)
    lines, quiet_lines = structural.split("\n"), quiet.split("\n")
    hits = []
    blocks = _prose_checks(hits, lines, quiet_lines, kind)
    _pattern_checks(hits, raw, quiet)
    if kind == "reply":
        _reply_checks(hits, raw, lines, quiet_lines, blocks)
    hits.sort(key=lambda h: (h["line"], h["rule"]))
    result = {
        "errors_total": sum(1 for h in hits if h["severity"] == "error"),
        "warnings_total": sum(1 for h in hits if h["severity"] == "warning"),
        "hits": hits,
    }
    if kind == "reply":
        result["visible_total"] = sum(1 for h in hits if h["check"] in R.VISIBLE_CHECKS)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(prog="asd_ste100_ko", description="ASD-STE100-Ko 규칙 린터")
    parser.add_argument("path", help="마크다운 파일 경로. - 이면 stdin")
    parser.add_argument("--type", choices=("doc", "reply"), default="doc")
    parser.add_argument("--gate", choices=("none", "error", "warning"), default="none")
    args = parser.parse_args(argv)
    if args.path == "-":
        text = sys.stdin.read()
    else:
        with open(args.path, encoding="utf-8") as f:
            text = f.read()
    result = lint(text, args.type)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    if args.gate == "error" and result["errors_total"]:
        return 1
    if args.gate == "warning" and (result["errors_total"] or result["warnings_total"]):
        return 1
    return 0
