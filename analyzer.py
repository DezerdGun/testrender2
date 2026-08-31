"""Разбор текста: статистика, частотность слов и транслитерация узбекского."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, asdict

WORD_RE = re.compile(r"[^\W\d_]+(?:[’'`ʼ-][^\W\d_]+)*", re.UNICODE)
SENTENCE_RE = re.compile(r"[.!?…]+(?:\s|$)")

# Слова-пустышки, которые засоряют топ частотности.
STOP_WORDS = {
    "и", "в", "на", "с", "не", "что", "как", "это", "по", "для", "а", "но", "к", "из", "у",
    "the", "a", "an", "of", "to", "in", "is", "it", "and", "for", "on", "that", "with",
    "va", "bu", "uchun", "bilan", "ham", "yoki", "lekin", "men", "siz", "u",
}

# Порядок важен: диграфы должны сработать раньше одиночных букв.
LATIN_TO_CYRILLIC = [
    ("o‘", "ў"), ("o'", "ў"), ("oʻ", "ў"), ("g‘", "ғ"), ("g'", "ғ"), ("gʻ", "ғ"),
    ("sh", "ш"), ("ch", "ч"), ("ng", "нг"), ("ya", "я"), ("yo", "ё"), ("yu", "ю"),
    ("ye", "е"), ("ts", "ц"),
    ("a", "а"), ("b", "б"), ("d", "д"), ("e", "е"), ("f", "ф"), ("g", "г"), ("h", "ҳ"),
    ("i", "и"), ("j", "ж"), ("k", "к"), ("l", "л"), ("m", "м"), ("n", "н"), ("o", "о"),
    ("p", "п"), ("q", "қ"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"), ("v", "в"),
    ("x", "х"), ("y", "й"), ("z", "з"), ("’", "ъ"), ("'", "ъ"), ("ʼ", "ъ"),
]

CYRILLIC_TO_LATIN = [
    ("ў", "o‘"), ("ғ", "g‘"), ("ш", "sh"), ("ч", "ch"), ("я", "ya"), ("ё", "yo"),
    ("ю", "yu"), ("ц", "ts"), ("щ", "sh"),
    ("а", "a"), ("б", "b"), ("в", "v"), ("г", "g"), ("д", "d"), ("е", "e"), ("ж", "j"),
    ("з", "z"), ("и", "i"), ("й", "y"), ("к", "k"), ("л", "l"), ("м", "m"), ("н", "n"),
    ("о", "o"), ("п", "p"), ("р", "r"), ("с", "s"), ("т", "t"), ("у", "u"), ("ф", "f"),
    ("х", "x"), ("ҳ", "h"), ("қ", "q"), ("ъ", "’"), ("ь", ""), ("э", "e"),
]

WORDS_PER_MINUTE = 180


@dataclass
class Analysis:
    characters: int
    characters_no_spaces: int
    words: int
    unique_words: int
    sentences: int
    paragraphs: int
    reading_seconds: int
    top_words: list[dict]
    script: str
    transliterated: str

    def as_dict(self) -> dict:
        return asdict(self)


def _apply_map(text: str, table: list[tuple[str, str]]) -> str:
    """Заменяет по таблице, сохраняя регистр первой буквы исходного куска."""
    result: list[str] = []
    i = 0
    lowered = text.lower()

    while i < len(text):
        for src, dst in table:
            if lowered.startswith(src, i):
                chunk = text[i : i + len(src)]
                if chunk[0].isupper():
                    dst = dst.capitalize() if len(dst) > 1 else dst.upper()
                result.append(dst)
                i += len(src)
                break
        else:
            result.append(text[i])
            i += 1

    return "".join(result)


def detect_script(text: str) -> str:
    cyrillic = sum(1 for ch in text if "Ѐ" <= ch <= "ӿ")
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())

    if cyrillic == 0 and latin == 0:
        return "unknown"
    return "cyrillic" if cyrillic > latin else "latin"


def transliterate(text: str, script: str) -> str:
    if script == "cyrillic":
        return _apply_map(text, CYRILLIC_TO_LATIN)
    if script == "latin":
        return _apply_map(text, LATIN_TO_CYRILLIC)
    return text


def analyze(text: str, top_n: int = 8) -> Analysis:
    words = WORD_RE.findall(text)
    lowered = [w.lower() for w in words]

    stripped = text.strip()
    sentences = len([s for s in SENTENCE_RE.split(stripped) if s.strip()]) if stripped else 0
    paragraphs = len([p for p in re.split(r"\n\s*\n", stripped) if p.strip()]) if stripped else 0

    counter = Counter(w for w in lowered if w not in STOP_WORDS and len(w) > 2)
    top_words = [{"word": w, "count": c} for w, c in counter.most_common(top_n)]

    script = detect_script(text)

    return Analysis(
        characters=len(text),
        characters_no_spaces=len(re.sub(r"\s", "", text)),
        words=len(words),
        unique_words=len(set(lowered)),
        sentences=sentences,
        paragraphs=paragraphs,
        reading_seconds=round(len(words) / WORDS_PER_MINUTE * 60) if words else 0,
        top_words=top_words,
        script=script,
        transliterated=transliterate(text, script),
    )
