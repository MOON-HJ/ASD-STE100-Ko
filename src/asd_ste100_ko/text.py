import re
import unicodedata

OFF_REGION = re.compile(r"<!--\s*asd-ste100-ko:\s*off\s*-->.*?(?:<!--\s*asd-ste100-ko:\s*on\s*-->|\Z)", re.S)
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]*\1[ \t]*$|\Z)", re.S | re.M)
COMMENT = re.compile(r"<!--.*?-->", re.S)
INLINE_CODE = re.compile(r"`[^`\n]+`")
URL = re.compile(r"https?://[^\s)<>\]]+")
LINK = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")
FRONTMATTER = re.compile(r"\A---[ \t]*\n.*?\n---[ \t]*(?=\n|\Z)", re.S)
QUOTES = (
    re.compile(r'"[^"\n]{1,200}"'),
    re.compile(r"“[^”\n]{1,200}”"),
    re.compile(r"‘[^’\n]{1,200}’"),
)
HANGUL = re.compile(r"[가-힣]")
LATIN = re.compile(r"[A-Za-z]")


def nfc(text):
    text = unicodedata.normalize("NFC", text)
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _blank(match):
    return re.sub(r"[^\n]", " ", match.group(0))


def _placeholder(match):
    body = match.group(0)
    if len(body) < 2:
        return " " * len(body)
    return "x" + re.sub(r"[^\n]", " ", body[1:])


def mask(text, quotes=True, keep_tokens=False):
    """코드, 주석, URL, 끔 구역을 같은 길이의 공백으로 지운다. 줄 번호와 위치는 원문과 같다.

    keep_tokens가 참이면 인라인 코드와 URL 자리에 글자 하나를 남겨 어절 수에 한 어절로 센다.
    """
    t = FRONTMATTER.sub(_blank, text, count=1)
    t = OFF_REGION.sub(_blank, t)
    t = FENCE.sub(_blank, t)
    t = COMMENT.sub(_blank, t)
    inline = _placeholder if keep_tokens else _blank
    t = INLINE_CODE.sub(inline, t)
    t = URL.sub(inline, t)
    if quotes:
        for rx in QUOTES:
            t = rx.sub(_blank, t)
    return t


def unlink(text):
    return LINK.sub(lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1))), text)


def hangul_ratio(text):
    masked = mask(text, quotes=False)
    hangul = len(HANGUL.findall(masked))
    latin = len(LATIN.findall(masked))
    total = hangul + latin
    return hangul / total if total else 0.0


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def eojeol_count(sentence):
    return sum(1 for token in sentence.split() if re.search(r"[\w가-힣]", token))
