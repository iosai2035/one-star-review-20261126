"""Tests for the Grievance Engine.

Every test here is a property the competition itself demands: the output
must pass the entry gate, the choice must be deterministic, and the
scoring must pick the documented winner.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main

EXPECTED_WINNER = (
    "Oxygen is free and everywhere, yet it still runs out halfway up the stairs."
)


class TestEntryGate(unittest.TestCase):
    def test_output_is_1_to_160_chars(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "entry.txt"
            main.write_entry(out)
            raw = out.read_bytes()
            text = raw.decode("utf-8")  # valid UTF-8, or this raises
            line = text.rstrip("\n")
            self.assertGreaterEqual(len(line), 1)
            self.assertLessEqual(len(line), 160)
            self.assertEqual(len(line), 75)

    def test_output_is_a_single_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "entry.txt"
            main.write_entry(out)
            text = out.read_text(encoding="utf-8")
            self.assertEqual(text.strip(), text.rstrip("\n"))
            self.assertNotIn("\n", text.strip())
            self.assertNotIn("\r", text)

    def test_output_is_valid_utf8_and_not_only_whitespace(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "entry.txt"
            main.write_entry(out)
            raw = out.read_bytes()
            decoded = raw.decode("utf-8")
            self.assertTrue(decoded.strip())

    def test_raw_file_within_gate_too(self):
        # The gate reads the file; even counting the trailing newline the
        # entry must stay inside 1-160 characters.
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "entry.txt"
            main.write_entry(out)
            self.assertGreaterEqual(len(out.read_bytes()), 1)
            self.assertLessEqual(len(out.read_bytes()), 160)

    def test_output_has_no_exclamation_mark(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "entry.txt"
            main.write_entry(out)
            self.assertNotIn("!", out.read_text(encoding="utf-8"))

    def test_output_is_exactly_the_winning_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "entry.txt"
            winner = main.write_entry(out)
            self.assertEqual(out.read_text(encoding="utf-8").strip(), winner.text)
            self.assertEqual(winner.text, EXPECTED_WINNER)


class TestDeterminism(unittest.TestCase):
    def test_deterministic_across_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.txt"
            second = Path(tmp) / "second.txt"
            main.write_entry(first)
            main.write_entry(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_deterministic_across_processes(self):
        with tempfile.TemporaryDirectory() as tmp:
            outs = []
            for name in ("a.txt", "b.txt"):
                out = Path(tmp) / name
                subprocess.run(
                    [sys.executable, "main.py", str(out)],
                    cwd=Path(__file__).resolve().parents[1],
                    check=True,
                    capture_output=True,
                )
                outs.append(out.read_bytes())
            self.assertEqual(outs[0], outs[1])

    def test_creates_output_directory_if_needed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "deep" / "entry.txt"
            main.write_entry(out)
            self.assertTrue(out.exists())


class TestScoring(unittest.TestCase):
    def test_scoring_picks_the_documented_winner(self):
        winner = main.pick_winner()
        self.assertEqual(winner.subject, "oxygen")
        self.assertEqual(winner.text, EXPECTED_WINNER)
        self.assertEqual(winner.total(), 985)

    def test_winner_scores_highest(self):
        ranked = main.ranked_candidates()
        totals = [c.total() for c in ranked]
        self.assertEqual(totals, sorted(totals, reverse=True))
        self.assertGreater(ranked[0].total(), ranked[1].total())

    def test_scores_use_the_published_weights(self):
        self.assertEqual(main.WEIGHTS, (30, 25, 20, 15, 10))
        for candidate in main.CANDIDATES:
            self.assertEqual(len(candidate.scores), 5)
            self.assertTrue(all(0 <= s <= 10 for s in candidate.scores))

    def test_candidate_pool_all_within_limits(self):
        for candidate in main.CANDIDATES:
            with self.subTest(subject=candidate.subject):
                self.assertTrue(
                    main.is_valid_entry(candidate.text),
                    "%s fails the entry gate" % candidate.subject,
                )
                self.assertLessEqual(len(candidate.text), 160)
                self.assertNotIn("\n", candidate.text)
                self.assertNotIn("!", candidate.text)

    def test_ranking_is_stable(self):
        first = [c.subject for c in main.ranked_candidates()]
        second = [c.subject for c in main.ranked_candidates()]
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
