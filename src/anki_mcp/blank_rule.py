"""The rule a blanked example sentence must follow.

Card 2 ("Wort produzieren") shows "Example (blanked)" and asks for "Word" to
be typed; Anki compares the typed answer to "Word" exactly. So the blank has to
hold precisely what "Word" says, in the form it is written there, and nothing
else in the sentence may give it away. A 2026-12 sweep of the collection found
two thirds of the notes breaking this: an inflected form outside the blank
("Das Flugzeug ___ über die Alpen." for "fliegen"), the article left outside
("mit der ___" for "die Bahn"), the word repeated elsewhere ("Was trinkt sie?"
on "trinken"), or no blank at all.

With "Test Spelling" filled, the whole rule applies:

1. Swap test: putting "Word" into the blank gives "Example (DE)" (minus its
   [sound:] tag) exactly, character for character.
2. The blank is not glued to letters: "___e" means the ending is outside it.
3. A "Word" that starts lowercase never fills the first blank of a sentence,
   where it would have to be capitalised.
4. No leak: no form of "Word" appears elsewhere in the blanked sentence.
5. One blank, unless "Word" is several words that the sentence separates.

With "Test Spelling" empty only the leak check applies, plus: no article next
to the blank when "Word" carries its own article.

Pure functions with no Anki import, so the rule can be tested on its own.
"""

from __future__ import annotations

import itertools
import re
import unicodedata

WORD_FIELD = "Word"
EXAMPLE_FIELD = "Example (DE)"
BLANKED_FIELD = "Example (blanked)"
SPELLING_FIELD = "Test Spelling"
FIELDS = (WORD_FIELD, EXAMPLE_FIELD, BLANKED_FIELD, SPELLING_FIELD)

BLANK = re.compile(r"_{2,}")
_SOUND = re.compile(r"\[sound:[^\]]*\]")
_TAG = re.compile(r"<[^>]+>")
_WORD = re.compile(r"[A-Za-zÄÖÜäöüß]+")
_ARTICLES = {"der", "die", "das"}
_ANY_ARTICLE = _ARTICLES | {"den", "dem", "des", "ein", "eine", "einen", "einem",
                            "einer", "eines"}
# Peeled off to reach a stem for the leak check, longest first. Crude on
# purpose: the check errs towards flagging, since a missed leak gives the
# answer away while a false alarm only costs a rewrite.
_ENDINGS = ("ungen", "enen", "eten", "ern", "est", "end", "en", "er", "es", "em",
            "st", "et", "te", "e", "n", "s", "t")


def plain(value: str | None) -> str:
    """A field's text without its [sound:] tag or markup."""
    return _TAG.sub("", _SOUND.sub("", value or "")).strip()


def _fold(text: str) -> str:
    """Lowercase without umlauts, so Mutter/Mütter and Haus/Häuser stem-match."""
    text = text.lower().replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn")


def _stem(token: str) -> str:
    folded = _fold(token)
    for ending in _ENDINGS:
        if folded.endswith(ending) and len(folded) - len(ending) >= 3:
            return folded[: -len(ending)]
    return folded


def leak(word: str, blanked: str) -> str | None:
    """The first word of `blanked` (blanks removed) that looks like a form of
    `word`, or None. For a phrase every one of its words counts."""
    rest = [_fold(t) for t in _WORD.findall(BLANK.sub(" ", blanked))]
    for token in _WORD.findall(word):
        if _fold(token) in _ARTICLES:
            continue
        stem = _stem(token)
        whole = _fold(token)
        for other in rest:
            if len(stem) <= 3 and stem == whole:
                # A short word as such ("zu", "um", "ist"): only itself, or
                # every sentence would leak.
                hit = other == whole
            elif len(stem) <= 3:
                # A short stem cut from a longer word -- "Haus" -> "hau",
                # "gehen" -> "geh". Its inflections ("Häuser", "geht") still
                # give it away; a few letters past the stem is the guard
                # against unrelated longer words.
                hit = other == whole or (
                    other.startswith(stem) and len(other) - len(stem) <= 3)
            else:
                # An inflection (trinkt) or the word inside a compound
                # (Wohnungstür) -- the latter only for stems long enough not
                # to match by accident.
                hit = other.startswith(stem) or (len(stem) >= 5 and stem in other)
            if hit:
                return other
    return None


def _swap_ok(word: str, blanked: str, example: str) -> bool:
    parts = BLANK.split(blanked)
    blanks = len(parts) - 1
    if blanks == 1:
        return f"{parts[0]}{word}{parts[1]}".strip() == example
    tokens = word.split()
    if blanks < 2 or blanks > len(tokens):
        return False
    # Several blanks: Word's words, in order, split across them.
    for cuts in itertools.combinations(range(1, len(tokens)), blanks - 1):
        bounds = (0, *cuts, len(tokens))
        groups = [" ".join(tokens[a:b]) for a, b in zip(bounds, bounds[1:])]
        filled = parts[0] + "".join(g + p for g, p in zip(groups, parts[1:]))
        if filled.strip() == example:
            return True
    return False


def check(fields: dict[str, str]) -> str | None:
    """None when the note's example follows the rule, else why it does not.

    A note with neither an example nor a blanked sentence has nothing to
    check: card 2 then rests on the picture and the definition.
    """
    word = plain(fields.get(WORD_FIELD))
    blanked = plain(fields.get(BLANKED_FIELD))
    example = plain(fields.get(EXAMPLE_FIELD))
    if not example and not blanked:
        return None
    spelling = spelling_on(fields)
    reasons: list[str] = []

    if spelling:
        if not example:
            return f"{EXAMPLE_FIELD!r} is empty but {BLANKED_FIELD!r} is not"
        if not BLANK.search(blanked):
            return f"{BLANKED_FIELD!r} has no blank (___)"
        blanks = len(BLANK.findall(blanked))
        if not _swap_ok(word, blanked, example):
            reasons.append(
                f"putting {word!r} into the blank does not give {EXAMPLE_FIELD!r} "
                "exactly (an inflected form, or an article left outside the blank?)")
        if blanks > 1 and len(word.split()) < 2:
            reasons.append(f"{blanks} blanks for a one-word Word")
        for m in BLANK.finditer(blanked):
            if blanked[m.start() - 1: m.start()].isalpha() or blanked[m.end(): m.end() + 1].isalpha():
                reasons.append("the blank touches letters (an ending outside the blank?)")
                break
        lead = blanked[: BLANK.search(blanked).start()]
        if word[:1].islower() and (
            re.fullmatch(r"[\s„\"'»«(¿¡–-]*", lead)
            or re.search(r"[.!?]\s*[„\"'»«]?\s*$", lead)
        ):
            reasons.append(f"the blank starts a sentence, but {word!r} is lowercase")
    elif BLANK.search(blanked) and word.split()[:1] and _fold(word.split()[0]) in _ARTICLES:
        for m in BLANK.finditer(blanked):
            before = blanked[: m.start()]
            previous = _WORD.findall(before)
            if (previous and _fold(previous[-1]) in _ANY_ARTICLE
                    and not before.rstrip().endswith((".", "!", "?", ","))):
                reasons.append(f"the article {previous[-1]!r} stands next to the blank, "
                               f"but {word!r} carries its own")
                break

    leaked = leak(word, blanked)
    if leaked:
        reasons.append(f"{leaked!r} gives the word away")
    return "; ".join(reasons) or None


def spelling_on(fields: dict[str, str]) -> bool:
    """Whether the full rule applies: "Test Spelling" is filled."""
    return bool((fields.get(SPELLING_FIELD) or "").strip())


def applies_to(field_names: list[str] | set[str]) -> bool:
    """Whether a note type has the fields this rule is about."""
    return {WORD_FIELD, EXAMPLE_FIELD, BLANKED_FIELD} <= set(field_names)


def refusal(reason: str, spelling: bool = True) -> str:
    """The error a tool returns for a sentence that fails.

    `spelling` is whether "Test Spelling" is set: without it only the leak
    and article checks apply, and the advice must not ask for more.
    """
    if spelling:
        rule = (
            f"Card 2 asks for {WORD_FIELD!r} to be typed exactly, so the blank "
            f"must hold {WORD_FIELD!r} verbatim (nouns with their article in the "
            "nominative, verbs as the infinitive, adjectives without an ending), "
            "and no form of the word may appear elsewhere in the sentence."
        )
    else:
        rule = (
            f"With {SPELLING_FIELD!r} empty only one thing is required: nothing "
            f"else in the sentence may give {WORD_FIELD!r} away -- no form of it, "
            "and no article next to the blank when the word carries its own."
        )
    return (f"{BLANKED_FIELD!r} breaks the blank rule: {reason}. {rule} "
            "Rewrite the example rather than the word.")
