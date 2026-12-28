# Compares what the speech recognizer heard with the verse, word by word
import re
from difflib import SequenceMatcher

LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه", "ء": None})
MARKS = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")   # tashkeel, pause signs and tatweel


def words_of(text):
    """The recognizer writes no tashkeel and few hamzas, so both sides are brought to the same spelling."""
    return re.findall(r"[\u0621-\u064A]+", MARKS.sub("", text).translate(LETTERS))


def skeleton(words):
    """The letters without spaces and long vowels: the recognizer may hear مَلِكِ as ملكي, or لِرَبِّكَ as لي ربك."""
    return re.sub("[اوي]", "", "".join(words))


def compare(verse, heard, surah_words):
    """Returns (correct, words): every word of the verse, and whether it was recited."""
    expected, heard = words_of(verse), words_of(heard)
    ok = [False] * len(expected)
    extra = False
    for kind, a, b, c, d in SequenceMatcher(None, expected, heard, autojunk=False).get_opcodes():
        if kind == "equal":
            ok[a:b] = [True] * (b - a)
        elif kind == "replace":
            # A small spelling difference is the recognizer's fault. But a word that belongs
            # elsewhere in the same surah (عابد instead of أعبد) is the learner's mistake.
            moved = any(word in surah_words for word in heard[c:d])
            same = skeleton(expected[a:b]) == skeleton(heard[c:d]) != ""
            ok[a:b] = [same and not moved] * (b - a)
        elif kind == "insert" and 0 < a < len(expected):
            extra = True   # a word added inside the verse; before or after it is fine, like the basmala
    shown = [word for word in verse.split() if words_of(word)]   # a pause sign alone is not a word
    return all(ok) and not extra, [{"word": word, "ok": good} for word, good in zip(shown, ok)]
