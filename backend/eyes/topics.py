"""Topic extraction. Version 1 topics are the hashtags people wrote, nothing else."""
import re
import unicodedata

# A hashtag starts after anything except a word character, '/', '&' or '#', which
# keeps URL fragments and HTML entities out. NFKC folds the full-width sign to '#'.
_HASHTAG = re.compile(r"(?<![\w/&#＃])[#＃]([^\s#＃]+)")
_TRAILING_PUNCTUATION = re.compile(r"[\W_]+$")
# Joiners are part of words in Persian and several Indic scripts.
_JOINERS = "\u200c\u200d"


def _key(tag: str) -> str:
    return unicodedata.normalize("NFKC", tag).casefold()


def _word(run: str) -> str:
    """Leading part of run made of letters, marks, digits, underscores and joiners.
    `\\w` alone would cut Arabic, Hebrew and Indic words at their vowel signs."""
    end = 0
    for ch in run:
        if ch not in "_" + _JOINERS and unicodedata.category(ch)[0] not in "LMN":
            break
        end += 1
    return run[:end].strip(_JOINERS)


def extract(text: str, tags: list[str]) -> list[tuple[str, str]]:
    """(topic key, display) pairs in a post, one per key. The spelling in the text
    wins over the platform's tag, which some servers lowercase."""
    found: dict[str, str] = {}
    for tag in tags:
        tag = tag.strip().lstrip("#＃")
        found[_key(tag)] = tag
    for run in _HASHTAG.findall(text):
        # Bluesky allows punctuation inside tags: do not also count the part before it.
        whole = _TRAILING_PUNCTUATION.sub("", run)
        tag = whole if _key(whole) in found else _word(run)
        found[_key(tag)] = tag
    return [(key, f"#{tag}") for key, tag in found.items()
            if len(key) >= 2 and not key.isdecimal()]
