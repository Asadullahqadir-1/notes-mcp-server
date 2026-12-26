"""BM25, the classic way to rank text by keywords: rare words count more, and long passages count less."""
import math
import re
from collections import Counter


def words(text: str) -> list[str]:
    return [singular(word) for word in re.findall(r"\w+", text.lower())]


def singular(word: str) -> str:
    """Let "routers" find "router" and "batteries" find "battery". Short words such as "bus" stay as they are."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def rank(passages: list[str], question: str, k: float = 1.5, b: float = 0.75) -> list[tuple[float, int]]:
    """Return (score, position) for every passage that shares a word with the question, best first."""
    counts = [Counter(words(p)) for p in passages]
    lengths = [sum(c.values()) for c in counts]
    average = sum(lengths) / len(lengths) if any(lengths) else 1
    found_in = Counter(word for c in counts for word in c)
    results = []
    for position, (count, length) in enumerate(zip(counts, lengths)):
        score = 0.0
        for word in set(words(question)):
            if times := count[word]:
                rare = math.log(1 + (len(passages) - found_in[word] + 0.5) / (found_in[word] + 0.5))
                score += rare * times * (k + 1) / (times + k * (1 - b + b * length / average))
        if score:
            results.append((score, position))
    return sorted(results, key=lambda r: (-r[0], r[1]))
