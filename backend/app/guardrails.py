"""Checks on text that comes from outside the app. No model is used here."""

import unicodedata

# The plan's proposed maximum. The minimum only blocks text too short to describe a job.
MAX_JOB_CHARACTERS = 30_000
MIN_JOB_CHARACTERS = 50
MIN_LETTER_SHARE = 0.5

# Two invisible characters that some languages, such as Urdu and Hindi, need.
NEEDED_JOINERS = {"\u200c", "\u200d"}


class InputRejectedError(Exception):
    """The user's input cannot be used. The message is safe to show to the user."""

    def __init__(self, code: str, message: str) -> None:
        """Store a stable code for programs and a message for people."""
        super().__init__(message)
        self.code = code


def check_job_text(text: str) -> str:
    """Return the cleaned job text, or raise InputRejectedError.

    This cannot tell whether the text is really a job description, or whether it
    contains instructions aimed at the model. The JD Analyzer handles those.
    """
    if len(text) > MAX_JOB_CHARACTERS:
        raise InputRejectedError(
            "JOB_TEXT_TOO_LONG",
            f"The job description is longer than {MAX_JOB_CHARACTERS:,} characters.",
        )
    cleaned = _remove_invisible(text.replace("\r\n", "\n")).strip()
    if not cleaned:
        raise InputRejectedError("JOB_TEXT_EMPTY", "Please paste a job description.")
    if len(cleaned) < MIN_JOB_CHARACTERS:
        raise InputRejectedError(
            "JOB_TEXT_TOO_SHORT", "This is too short. Please paste the full job description."
        )
    visible = [char for char in cleaned if not char.isspace()]
    # Marks are the vowel signs and accents that many languages write separately.
    letters = sum(unicodedata.category(char)[0] in "LM" for char in visible)
    if letters / len(visible) < MIN_LETTER_SHARE:
        raise InputRejectedError(
            "JOB_TEXT_NOT_TEXT", "This does not look like readable text. Please paste plain text."
        )
    return cleaned


def _remove_invisible(text: str) -> str:
    """Remove characters a person cannot see, because they can hide instructions."""
    kept = []
    for char in text:
        category = unicodedata.category(char)
        if category == "Cc" and char not in "\n\t":
            kept.append(" ")  # A control character may be all that separates two words.
        elif category not in ("Cf", "Cs") or char in NEEDED_JOINERS:
            kept.append(char)
    return "".join(kept)


def appears_in(quote: str, source: str) -> bool:
    """Tell whether `quote` is in `source`, ignoring case, spacing and quote style.

    Whole words must match, so "Java" is not found inside "JavaScript".
    """
    wanted = _simplify(quote)
    text = _simplify(source)
    start = text.find(wanted) if wanted else -1
    while start != -1:
        end = start + len(wanted)
        joins_before = start > 0 and text[start - 1].isalnum() and wanted[0].isalnum()
        joins_after = end < len(text) and text[end].isalnum() and wanted[-1].isalnum()
        if not joins_before and not joins_after:
            return True
        start = text.find(wanted, start + 1)
    return False


def _simplify(text: str) -> str:
    """Make differences in case, spacing and quotation marks disappear."""
    straight = text.translate(str.maketrans("\u2018\u2019\u201c\u201d\u2013\u2014", "''\"\"--"))
    return " ".join(straight.split()).casefold()
