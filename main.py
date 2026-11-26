#!/usr/bin/env python3
"""Grievance Engine — One-Star Review of Something Essential.

A deterministic program (Python 3, standard library only) that scores a
curated pool of candidate one-star reviews against the house judge's five
criteria, in their published order of importance, picks the winner, and
writes exactly that one line — and nothing else — to /output/entry.txt.

The judge's criteria, most important first:
  1. A one-star review of an everyday essential, deadpan and unmistakably
     about the thing itself.
  2. The sharpest true grievance — the small daily annoyance everyone
     recognises but has never seen written down.
  3. Holds the deadpan: one star, no winking, no explaining the joke, no
     exclamation marks doing the work.
  4. Turns in the last few words, so the sting arrives after the complaint
     has been read straight.
  5. Tight and specific, one joke told cleanly, no filler, no second joke
     crowding the first.

Scoring: each candidate is rated 0-10 on each criterion, weighted by the
judge's own order of importance (30 / 25 / 20 / 15 / 10, summing to 100
points per criterion point, i.e. a maximum total of 1000). The weights are
deliberate: criterion 1 is worth three times criterion 5, because the
judge lists them in order of importance. Ties break toward the earlier
candidate in the pool, which is the order the candidates were drafted in.

No network, no randomness, no time or date dependence, no secrets. The
output is fully determined by this file.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Gate limits published by the competition.
MAX_CHARS = 160
MIN_CHARS = 1

# Weights for the five criteria, in the judge's order of importance.
WEIGHTS = (30, 25, 20, 15, 10)

CRITERIA = (
    "one-star review of an everyday essential, deadpan, about the thing itself",
    "sharpest true grievance, a daily annoyance never seen written down",
    "holds the deadpan: no winking, no explaining, no exclamation marks",
    "turns in the last few words; the sting arrives after the complaint",
    "tight and specific: one joke told cleanly, no filler, no second joke",
)


class Candidate:
    """One candidate line with its per-criterion scores and why."""

    def __init__(self, subject, text, scores, rationale):
        self.subject = subject
        self.text = text
        self.scores = scores  # five ints, 0-10, in CRITERIA order
        self.rationale = rationale  # five short strings, in CRITERIA order

    def total(self):
        """Weighted total out of 1000."""
        return sum(w * s for w, s in zip(WEIGHTS, self.scores))


# The candidate pool. Every line is original, drafted for this entry.
# Scores are honest judgements against the five criteria, recorded here
# so the choice is auditable rather than asserted.
CANDIDATES = [
    Candidate(
        "oxygen",
        "Oxygen is free and everywhere, yet it still runs out halfway up the stairs.",
        scores=(10, 10, 10, 9, 10),
        rationale=(
            "Names oxygen outright; the grievance is intrinsic to oxygen itself.",
            "Running out of breath on the stairs is universal and, as a written "
            "complaint, unrecorded — nobody reviews oxygen.",
            "Flat statement throughout; no exclamation, no wink, no explanation.",
            "The sting lands in the final four words, after the setup is read straight.",
            "One grievance, 75 characters, nothing extra.",
        ),
    ),
    Candidate(
        "monday",
        "Monday arrives on time every week and brings nothing Friday promised.",
        scores=(9, 7, 9, 9, 9),
        rationale=(
            "Unmistakably about Monday, an everyday essential of the calendar.",
            "True, but Mondays are the most complained-about target there is, "
            "so the grievance is recognised rather than newly seen.",
            "Deadpan throughout; the complaint is stated, not performed.",
            "The turn lands in the last three words.",
            "One joke, tightly told.",
        ),
    ),
    Candidate(
        "sun",
        "The sun is late every winter morning and still gets called beautiful at sunset.",
        scores=(9, 7, 9, 9, 9),
        rationale=(
            "Unmistakably about the sun itself.",
            "True — winter mornings are dark — but 'the sun is late' is a "
            "familiar joke, not an unrecorded one.",
            "Deadpan; the praise at the end is reported, not performed.",
            "The turn arrives in the final words.",
            "One joke, tightly told.",
        ),
    ),
    Candidate(
        "sleep",
        "I give sleep eight hours every night and wake up tired anyway.",
        scores=(9, 6, 9, 8, 9),
        rationale=(
            "Unmistakably about sleep.",
            "Waking up tired is true, but it is the most worn sleep complaint "
            "there is, and the subject is already used by a sibling entry.",
            "Deadpan and flat.",
            "The turn is in the last word, but 'anyway' is a small sting.",
            "One joke, tightly told.",
        ),
    ),
    Candidate(
        "gravity",
        "Gravity has never caught anything I dropped, and it has never missed either.",
        scores=(8, 6, 8, 8, 8),
        rationale=(
            "About gravity, but the grievance is a logical paradox rather than "
            "a daily annoyance.",
            "Dropping things is daily, but the line complains about logic, not "
            "about the lived annoyance.",
            "Mostly deadpan, but 'never missed either' winks at its own cleverness.",
            "The turn lands at the end.",
            "One joke, though the paradox needs a second read.",
        ),
    ),
    Candidate(
        "water",
        "Water is free from the tap and still costs four dollars in a bottle.",
        scores=(6, 7, 9, 8, 8),
        rationale=(
            "The grievance is about the price of bottled water, not about water "
            "itself — it fails the 'about the thing itself' test.",
            "Bottled-water pricing is a real, recognised annoyance.",
            "Deadpan throughout.",
            "The turn lands in the final words.",
            "One joke, tightly told.",
        ),
    ),
    Candidate(
        "time",
        "Time moves slowly at work, quickly on holiday, and has never once apologised.",
        scores=(8, 6, 7, 8, 6),
        rationale=(
            "About time, an everyday essential.",
            "Two grievances at once — slow at work, fast on holiday — so neither "
            "is the single sharpest one.",
            "'Has never once apologised' anthropomorphises time; that is a wink.",
            "The turn lands at the end.",
            "Two jokes crowd each other, against criterion 5.",
        ),
    ),
]


def is_valid_entry(text):
    """The competition gate: 1-160 UTF-8 characters, one line, not blank."""
    if not isinstance(text, str):
        return False
    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        return False
    if text != text.strip():
        return False
    if "\n" in text or "\r" in text:
        return False
    if "!" in text:
        return False
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def validate_pool():
    """Every candidate must itself pass the gate; a pool that cannot be
    submitted is not a pool."""
    bad = [c.subject for c in CANDIDATES if not is_valid_entry(c.text)]
    if bad:
        raise ValueError("candidates failing the entry gate: %s" % ", ".join(bad))


def ranked_candidates():
    """Candidates in descending score order; ties keep pool order."""
    validate_pool()
    return sorted(CANDIDATES, key=lambda c: -c.total())


def pick_winner():
    """The highest-scoring candidate; deterministic by construction."""
    return ranked_candidates()[0]


def write_entry(path):
    """Write the winning line, and nothing else, to path.

    The file holds the line plus a single trailing newline, the normal
    shape of a one-line text file; the gate counts the line itself. The
    winner is re-checked against the gate immediately before writing, so
    a scoring change can never silently ship an invalid entry.
    """
    winner = pick_winner()
    if not is_valid_entry(winner.text):
        raise ValueError("winner fails the entry gate: %r" % winner.text)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(winner.text + "\n", encoding="utf-8")
    return winner


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    output = Path(argv[0]) if argv else Path("/output/entry.txt")
    winner = write_entry(output)
    print("winner: %s (%d chars)" % (winner.subject, len(winner.text)))
    print("score: %d / 1000" % winner.total())
    print(winner.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
