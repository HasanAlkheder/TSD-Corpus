"""Shared helpers: corpus, lexicon, and the released matching rules (SYR token-level, first match)."""
import csv, string
from pathlib import Path

PUNCT = set(string.punctuation) | set("؟،؛")

def _strip(tok):
    i, j = 0, len(tok)
    while i < j and tok[i] in PUNCT: i += 1
    while j > i and tok[j - 1] in PUNCT: j -= 1
    return tok[i:j]

def load_corpus(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))          # ID, Character, Gender, Turkish, MSA, Syrian_Arabic

def load_lexicon(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    gmap = {"feminine": "Female", "masculine": "Male"}
    return {r["form"]: gmap[r["gender"]] for r in rows}

def detect_syr(text, lex):
    """Released rules: split on whitespace, strip punctuation, exact match, first match wins."""
    if not isinstance(text, str): return None
    for tok in text.split():
        t = _strip(tok)
        if t in lex: return lex[t]
    return None

def ref_marker_gender(row, lex):
    """Gender of the marker in the professional Syrian reference = gold gender of the addressee."""
    return detect_syr(row["Syrian_Arabic"], lex)

def load_gold(path):
    """Consensus addressee gold: {ID: 'Female'|'Male'} for sentences annotated addressee_F / addressee_M."""
    m = {"addressee_F": "Female", "addressee_M": "Male"}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["ID"]: m[r["referent"]] for r in csv.DictReader(f) if r["referent"] in m}

def detect_token(text, lex):
    """Unified scorer for BOTH tracks: whitespace tokens, strip punctuation, exact match, first match wins."""
    return detect_syr(text, lex)
