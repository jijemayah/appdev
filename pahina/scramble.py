"""Locked text: scrambled, but with a few words left readable. No pygame in here."""

import random
import re

_SYMBOLS = "#%&?*+=~"


def scramble(text, seed=0, keep_every=5):
    """Replace letters with symbols, but keep about one word in keep_every readable."""
    rng = random.Random(f"{seed}:{text}")
    words = re.split(r"(\s+)", text)
    real = [i for i, w in enumerate(words) if re.search(r"\w", w)]
    if not real:
        return text
    keep = set(rng.sample(real, max(1, len(real) // keep_every)))
    out = []
    for i, word in enumerate(words):
        if i in keep or i not in real:
            out.append(word)
        else:
            out.append("".join(rng.choice(_SYMBOLS) if ch.isalnum() else ch for ch in word))
    return "".join(out)
