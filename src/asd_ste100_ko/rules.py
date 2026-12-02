import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data"

PROCEDURAL_LIMIT = 15
DESCRIPTIVE_LIMIT = 20
PARAGRAPH_LIMIT = 6
BULLET_CHAR_LIMIT = 100
SHORT_REPLY_CHARS = 500
LONG_REPLY_HEADERS = 3

PROCEDURAL_END = re.compile(r"(세요|십시오|마세요|하라|말라)$")
DESCRIPTIVE_END = re.compile(r"(니다|다|요)$")

DOUBLE_PASSIVE = re.compile(r"(되어|보여|불려|쓰여|읽혀|잊혀|나뉘어)(지|진|질|집|져|졌)")
BY_AGENT = re.compile(r"에\s*의(해|한|하여)(?![가-힣])")
PROGRESSIVE = re.compile(r"고\s*있(습니다|다|어요|음)")
IF_WORD = re.compile(r"(?<![가-힣])만약")
TRAILING_EXCEPTION = re.compile(r"단,[^.\n]{0,40}경우")
SEMICOLON = re.compile(r";")
EM_DASH = re.compile(r"—")
EXCLAMATION = re.compile(r"(?<=[가-힣])\s?!")
EMOJI = re.compile("[\U0001F1E6-\U0001F1FF\U0001F300-\U0001FAFF☀-➿⭐⭕]")
HEDGES = (
    re.compile(r"수도\s*있(습니다|다|어요)"),
    re.compile(r"것\s*같(습니다|아요|다)"),
    re.compile(r"시기\s*바랍니다"),
)
WILL_BE = re.compile(r"([가-힣]+)\s+것입니다")
JONG_RIEUL = 8

NOMINAL_SUFFIXES = ("했음", "됐음", "었음", "았음", "였음", "있음", "없음", "않음", "같음", "좋음", "많음", "맞음")
NOMINAL_EXCEPTIONS = ("포함", "프레임")

BOLD = re.compile(r"\*\*[^*\n]+\*\*|__[^_\n]+__")
BOLD_LEAD = re.compile(r"^\s*(\*\*|__)\S")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TABLE_ROW = re.compile(r"^\s*\|")
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
BLOCKQUOTE = re.compile(r"^\s*>")
RULE_LINE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
HTML_LINE = re.compile(r"^\s*<")

PREDICATE_END = re.compile(r"(다|니까|죠|(?<!필|중|주|개|수|소)요)$")
OPENER = re.compile(r"^\s*(좋은\s*질문|훌륭한\s*질문|물론|네[,.!\s]|알겠습니다|좋습니다[,.!])")
CLOSER = re.compile(r"(도움이\s*되(셨|었|길|기를)|더\s*(필요하|궁금하)|말씀해\s*주세요|언제든|문의해\s*주세요)")
NARRATION = re.compile(r"(먼저\s[^.\n]{0,30}(보겠습니다|하겠습니다)|알아보겠습니다|확인해\s*보겠습니다|설명드리겠습니다|정리해\s*드리겠습니다)")
ASIDE_PARAGRAPH = re.compile(r"^\s*([-*+]\s+)?(참고로|추가로)")

VISIBLE_CHECKS = frozenset({
    "bold", "em_dash", "emoji", "bullet_ending", "opener", "closer", "slop", "table_index",
})

LABELS = {
    "sentence_length": "문장 길이",
    "paragraph_length": "문단 문장 수",
    "slop": "slop 어휘",
    "word_swap": "단어 통일",
    "double_passive": "이중 피동",
    "by_agent": "\"~에 의해\"",
    "progressive": "\"-고 있다\"",
    "if_word": "\"만약\"",
    "trailing_exception": "명령 뒤 \"단, ~경우\"",
    "semicolon": "세미콜론",
    "em_dash": "em-dash",
    "exclamation": "감탄부호",
    "emoji": "이모지",
    "hedge": "양태 금지형",
    "bold_lead": "굵은 글씨로 시작하는 문단",
    "nominal_ending": "본문 \"-함\"·\"-음\" 종결",
    "bullet_ending": "불릿 서술형 종결",
    "bullet_length": "불릿 길이",
    "bold": "굵은 글씨",
    "headers": "헤더",
    "lead_structure": "첫 줄 헤더·목록",
    "table_index": "표 첫 열 # 누락",
    "opener": "인사말",
    "closer": "맺음말",
    "narration": "자기 과정 서술",
    "aside": "\"참고로\"·\"추가로\" 단락",
}

SEVERITY_LABELS = {"error": "오류", "warning": "경고"}


def _load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return json.load(f)["entries"]


def _compile(entries, flags_for):
    out = []
    for entry in entries:
        if entry.get("regex"):
            out.append((entry, re.compile(entry["regex"], flags_for(entry))))
    return out


def slop_patterns():
    return _compile(_load("slop.json"), lambda e: re.IGNORECASE if e["lang"] == "en" else 0)


def word_swap_patterns():
    return _compile(_load("word-swaps.json"), lambda e: 0)


def has_rieul_final(ch):
    code = ord(ch) - 0xAC00
    return 0 <= code <= 11171 and code % 28 == JONG_RIEUL
