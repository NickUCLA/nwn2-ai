import re
from rapidfuzz import fuzz

def normalize_text(text):
    if not text:
        return []
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    lines = [ln.strip() for ln in text.split("\n")]
    return [ln for ln in lines if ln]

def text_similarity(a, b):
    return fuzz.ratio(a, b)

def is_duplicate(a, b, threshold=90):
    return text_similarity(a, b) >= threshold