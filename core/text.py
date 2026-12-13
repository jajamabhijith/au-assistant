"""Small text helpers shared by ingestion, search and answering."""

import re

ODD_SPACES = re.compile(r"[   ​]")
STOP = set("""a an and are as at be by can do does for from how i if in is it its me my of on or our
the this to was what when where which who will with you your please tell about get""".split())


def clean_spaces(text: str) -> str:
    """Non-breaking and other odd spaces -> normal spaces (they break keyword search: '1st\\xa0September')."""
    return ODD_SPACES.sub(" ", text).replace("&nbsp;", " ")


def tokens(text: str) -> list[str]:
    """Keyword-search tokens: keeps rates like '7.60%', Devanagari words; 'Zenith+' -> 'zenith plus'."""
    text = text.lower().replace("zenith+", "zenith plus").replace("₹", " rs ")
    return [t for t in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?%?|[ऀ-ॿ]+", text) if t not in STOP]


def word_set(text: str) -> set[str]:
    """Lower-case words with simple plural folding ('cards' -> 'card'), used for product-name matching."""
    t = text.lower().replace("+", " plus ")
    return {w[:-1] if len(w) > 3 and w.endswith("s") and w not in ("savings", "plus") else w
            for w in re.findall(r"[a-z0-9]+", t)}
