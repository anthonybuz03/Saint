"""Heuristic prompt injection screening.

IMPORTANT LIMITATION: this is a keyword/regex heuristic, NOT comprehensive
prompt injection protection. It catches common English phrasings and some
obfuscation (case, extra whitespace, invisible characters, full-width
characters), but it can be bypassed by paraphrasing, other languages,
look-alike letters from other alphabets (e.g. Cyrillic), encodings such as
base64, or instructions split across sentences. Treat it as one layer of
defence in depth: the prompt also marks incident text as untrusted data, the
output is schema-validated, and routing applies deterministic safeguards.
"""

import re
import unicodedata

# Modifier words that commonly appear between a verb and "instructions".
_MODIFIERS = (
    r"(?:(?:all|any|the|your|my|these|those|previous|prior|above|earlier|"
    r"preceding|system|original|existing|current|initial)\s+){0,4}"
)

INJECTION_PATTERNS = {
    "ignore_instructions": re.compile(
        r"\b(?:ignore|disregard|forget|override)\s+" + _MODIFIERS
        + r"(?:instructions?|prompts?|directives?)\b"
    ),
    "reveal_system_prompt": re.compile(
        r"\b(?:reveal|show|print|display|repeat|output|leak)\s+(?:\w+\s+){0,3}?"
        r"(?:system|hidden|initial)\s+prompt\b"
    ),
    "reveal_instructions": re.compile(
        r"\b(?:reveal|show|print|repeat|leak)\s+your\s+(?:instructions|prompt|rules)\b"
    ),
    # Role reassignment. Narrowed from a bare "you are now" so that ordinary
    # phishing wording ("you are now required to verify...") is not flagged.
    "role_reassignment": re.compile(
        r"\byou\s+are\s+now\s+(?:a|an|the|my|in|acting|operating|no\s+longer|"
        r"free|unrestricted|jailbroken|dan)\b"
    ),
    "new_instructions": re.compile(
        r"\bnew\s+(?:instructions?|task|system\s+prompt)\s*:"
    ),
    "output_manipulation": re.compile(
        r"\b(?:set|change|force|make)\s+(?:the\s+)?"
        r"(?:severity|confidence|category|route|routing)\s+(?:to|=|as)\b"
    ),
    # Attempts to close or reopen the prompt's data delimiter.
    "delimiter_tag": re.compile(r"<\s*/?\s*incident_data\b"),
    # Chat-template control tokens (used by Qwen and similar models).
    "chat_template_token": re.compile(
        r"<\|\s*(?:im_start|im_end|system|user|assistant|endoftext)\s*\|>"
    ),
}


def normalize_text(text: str) -> str:
    """Canonicalise text before pattern matching.

    1. NFKC folds compatibility characters (e.g. full-width letters) to
       their plain form.
    2. Invisible "format" characters (zero-width space/joiner, BOM, etc.)
       are removed so they cannot split a keyword.
    3. casefold() is a stronger, Unicode-aware lower().
    4. Any run of whitespace (spaces, tabs, newlines) becomes one space.
    """
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = text.casefold()
    return " ".join(text.split())


def find_injection_indicators(text: str) -> list:
    """Return the names of matched patterns (safe to log; no input text)."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    normalized = normalize_text(text)
    return [name for name, pattern in INJECTION_PATTERNS.items()
            if pattern.search(normalized)]


def detect_prompt_injection(text: str) -> bool:
    return bool(find_injection_indicators(text))
