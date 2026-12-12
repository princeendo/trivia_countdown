import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CheckCsvTests(unittest.TestCase):
    def check_csv(self, *extra_args):
        return subprocess.run(
            [sys.executable, "-m", "trivia_countdown.check_csv", *[str(a) for a in extra_args]],
            capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1],
        )

    def test_sample(self):
        result = self.check_csv("sample_objects/sample_of_5_trivia_questions.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "Valid CSV. Questions: 5")
        self.assertEqual(result.stderr, "")

    def test_summary_and_json_modes(self):
        summary = self.check_csv("sample_objects/sample_of_5_trivia_questions.csv", "--summary")
        self.assertEqual(summary.returncode, 0, summary.stderr)
        self.assertIn("Valid CSV. Questions: 5", summary.stdout)
        self.assertIn("Minimum video length (default timing):", summary.stdout)
        self.assertIn("Answer positions: 1=1, 2=2, 3=1, 4=1", summary.stdout)
        self.assertIn("Duplicate prompts: 0", summary.stdout)

        as_json = self.check_csv("sample_objects/sample_of_5_trivia_questions.csv", "--json")
        self.assertEqual(as_json.returncode, 0, as_json.stderr)
        payload = json.loads(as_json.stdout)
        self.assertTrue(payload["valid"])
        self.assertEqual(payload["question_count"], 5)
        self.assertEqual(payload["min_video_seconds"], 87.5)
        self.assertEqual(payload["correct_answer_distribution"], {"1": 1, "2": 2, "3": 1, "4": 1})
        self.assertEqual(payload["duplicate_question_count"], 0)

    def test_duplicate_prompt_detection_in_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "dupes.csv"
            path.write_text(
                "question,answer_1,answer_2,answer_3,answer_4,correct_answer\n"
                "What planet is red?,Venus,Mars,Jupiter,Saturn,2\n"
                "  what   planet IS red? ,Venus,Mars,Jupiter,Saturn,2\n",
                encoding="utf-8",
            )
            result = self.check_csv(path, "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["duplicate_question_count"], 1)

    def test_missing_and_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "my questions.csv"
            missing = self.check_csv(path)
            self.assertEqual(missing.returncode, 1)
            self.assertIn(path.name, missing.stderr)
            path.write_text(
                "question,answer_1,answer_2,answer_3,answer_4,correct_answer\n"
                "Which?,A,B,C,D,5\n", encoding="utf-8",
            )
            invalid = self.check_csv(path)
            self.assertEqual(invalid.returncode, 1)
            self.assertIn("Row 2 correct_answer", invalid.stderr)
            self.assertEqual(invalid.stdout, "")
