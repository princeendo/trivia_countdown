"""Question browsing must keep native widget usage bounded on large CSVs."""

import os
from pathlib import Path
import tkinter as tk
import unittest
from unittest.mock import patch

from trivia_countdown.gui import (
    QuestionTable,
    TriviaCountdownApp,
    format_preview_summary,
    quote_cli_argument,
    window_title,
)
from trivia_countdown.lib.models import TriviaQuestion


class WindowTitleTests(unittest.TestCase):
    def test_windows_package_identity_and_fallback(self):
        with patch("trivia_countdown.gui.sys.platform", "win32"), patch(
            "trivia_countdown.gui.is_frozen", return_value=True
        ), patch("trivia_countdown.gui.windows_package_full_name") as identity:
            identity.return_value = "ColinWhite.TriviaCountdown_1.0.1.0_x64__example"
            self.assertEqual(window_title(), "Trivia Countdown (MSIX)")
            identity.return_value = None
            self.assertEqual(window_title(), "Trivia Countdown (Standalone)")
            identity.side_effect = OSError("Identity unavailable")
            self.assertEqual(window_title(), "Trivia Countdown")

    def test_source_and_mac_keep_original_title(self):
        for platform, frozen in (("win32", False), ("darwin", True)):
            with patch("trivia_countdown.gui.sys.platform", platform), patch(
                "trivia_countdown.gui.is_frozen", return_value=frozen
            ), patch("trivia_countdown.gui.windows_package_full_name") as identity:
                self.assertEqual(window_title(), "Trivia Countdown")
                identity.assert_not_called()

    def test_format_preview_summary_reports_capacity_and_overflow(self):
        self.assertEqual(
            format_preview_summary(0, 10.0, 5, 10, 150.0),
            "Question 1 at 10.0s | 5 of 5 questions fit (2m 30s video)",
        )
        self.assertEqual(
            format_preview_summary(2, 35.0, 23, 22, 300.0),
            "Question 3 at 35.0s | 22 of 23 questions fit (5m 00s video)",
        )
        self.assertEqual(
            format_preview_summary(22, 285.0, 23, 22, 300.0),
            "Question 23 at 285.0s | 22 of 23 questions fit (5m 00s video) — selected question is beyond video length",
        )
        self.assertEqual(
            format_preview_summary(0, 10.0, 5, 0, 20.0),
            "Question 1 at 10.0s | 0 questions fit (20.0s video)",
        )


class QuestionBrowserTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        # Flush queued theme changes before the Tcl interpreter is destroyed.
        self.addCleanup(self.root.update_idletasks)
        self.selections = []
        self.table = QuestionTable(self.root, self.selections.append)
        self.question = TriviaQuestion("Question", ("One", "Two", "Three", "Four"), 2)

    def test_large_collection_bounds_widgets_and_uses_global_question_numbers(self):
        self.table.set_questions([self.question] * 10_003)
        self.assertEqual(len(self.table._row_widgets), 25)
        self.assertEqual(len(self.table._content.winfo_children()), 26 * 7)
        self.assertTrue(self.table._previous_button.instate(["disabled"]))
        old_label = self.table._row_widgets[0][0]
        self.table._next_button.invoke()
        self.assertFalse(old_label.winfo_exists())
        self.assertEqual(self.table._row_widgets[0][0].cget("text"), "26")
        self.assertEqual(len(self.table._content.winfo_children()), 26 * 7)
        self.table.select(25)
        self.assertEqual(self.selections, [25])
        self.assertEqual(self.table._row_widgets[0][0].cget("background"), "#d9f2df")
        self.table._previous_button.invoke()
        self.assertEqual(self.selections, [25])
        self.table._next_button.invoke()
        self.assertEqual(self.table._row_widgets[0][0].cget("background"), "#d9f2df")

        self.table.select(10_002)
        self.assertEqual(self.selections[-1], 10_002)
        self.assertEqual(len(self.table._row_widgets), 3)
        self.assertEqual(self.table._row_widgets[-1][0].cget("text"), "10003")
        self.assertEqual(self.table._page_status.get(), "Questions 10001-10003 of 10003 | Page 401 of 401")
        self.assertTrue(self.table._next_button.instate(["disabled"]))
        self.table._change_page(1)
        self.assertEqual(len(self.table._row_widgets), 3)

    def test_empty_short_exact_page_and_replacement_collections(self):
        for count in (0, 1, 25, 26, 50):
            with self.subTest(count=count):
                self.table.set_questions([self.question] * count)
                self.assertEqual(self.table._page, 0)
                self.assertIsNone(self.table._selected_index)
                self.assertEqual(len(self.table._row_widgets), min(count, 25))
                self.assertTrue(self.table._previous_button.instate(["disabled"]))
                self.assertEqual(self.table._next_button.instate(["disabled"]), count <= 25)
                if count:
                    self.assertEqual(self.table._row_widgets[0][3].cget("background"), "#ffe024")
                    self.table.select(count - 1)
                    self.assertTrue(self.table._next_button.instate(["disabled"]))
                else:
                    self.table.select(0)
                    self.assertEqual(self.table._page_status.get(), "No questions loaded")

    def test_master_csv_loads_and_reloading_resets_browsing(self):
        app = TriviaCountdownApp(self.root)
        master = Path(__file__).resolve().parents[1] / "sample_objects" / "master_trivia.csv"
        app.trivia_path.set(str(master))
        app._questions_changed()
        self.assertGreater(len(app._questions), 800)
        self.assertEqual(len(app.question_table._row_widgets), 25)
        app.question_table.select(51)
        self.assertEqual(app._selected_question, 51)
        self.assertEqual(app.question_status.get(), "Preview updated to show question 52.")
        app._questions_changed()
        self.assertEqual(app._selected_question, 0)
        self.assertEqual(app.question_table._page, 0)

    def test_question_filter_matches_prompts_and_answers_and_preserves_global_indices(self):
        questions = [
            TriviaQuestion("What planet is known as the Red Planet?", ("Venus", "Mars", "Jupiter", "Saturn"), 2),
            TriviaQuestion("Which element has the symbol O?", ("Gold", "Oxygen", "Silver", "Iron"), 2),
            TriviaQuestion("Who wrote Romeo and Juliet?", ("Shakespeare", "Austen", "Dickens", "Twain"), 1),
        ]
        self.table.set_questions(questions)

        self.table.set_filter("oxygen")
        self.assertEqual(len(self.table._row_widgets), 1)
        self.assertEqual(self.table._row_widgets[0][0].cget("text"), "2")
        self.assertEqual(
            self.table._page_status.get(),
            "Showing 1-1 of 1 matching (3 total) | Page 1 of 1",
        )
        self.table.select(1)
        self.assertEqual(self.selections[-1], 1)
        self.assertEqual(self.table._row_widgets[0][0].cget("background"), "#d9f2df")

        self.table.set_filter("no-such-match")
        self.assertEqual(len(self.table._row_widgets), 0)
        self.assertEqual(self.table._page_status.get(), "No matching questions (3 total)")

        self.table.set_filter("")
        self.assertEqual(len(self.table._row_widgets), 3)
        self.assertEqual(self.table._page_status.get(), "Questions 1-3 of 3 | Page 1 of 1")

    def test_file_dialog_paths_use_native_separators(self):
        app = TriviaCountdownApp(self.root)
        prefix = "C:/Trivia's Files/æ—¥æœ¬èªž" if os.name == "nt" else "/tmp/Trivia's Files/æ—¥æœ¬èªž"
        with patch.object(app, "_start_preview"), patch.object(app, "_questions_changed"):
            for chooser, dialog, variable, suffix in (
                (app._choose_video, "askopenfilename", app.video_path, "source.mp4"),
                (app._choose_trivia, "askopenfilename", app.trivia_path, "trivia.csv"),
                (app._choose_output, "asksaveasfilename", app.output_path, "output.mp4"),
                (app._choose_overlay_directory, "askdirectory", app.overlay_directory, "overlays"),
            ):
                path = f"{prefix}/{suffix}"
                with self.subTest(dialog=dialog, suffix=suffix), patch(
                    f"trivia_countdown.gui.filedialog.{dialog}", return_value=path
                ):
                    chooser()
                    self.assertEqual(variable.get(), os.path.normpath(path))
                with patch(f"trivia_countdown.gui.filedialog.{dialog}", return_value=""):
                    chooser()
                    self.assertEqual(variable.get(), os.path.normpath(path))
            app.video_path.set(f"{prefix}/pasted.mp4")
            command = app._build_cli_command()
            self.assertIn(quote_cli_argument(os.path.normpath(f"{prefix}/pasted.mp4")), command)
            self.assertEqual(str(app._render_options().overlay_dir), os.path.normpath(f"{prefix}/overlays"))
            app.max_questions.set("10")
            self.assertEqual(app._render_options().max_questions, 10)
            self.assertIn(
                f"{quote_cli_argument('--max-questions')} {quote_cli_argument('10')}",
                app._build_cli_command(),
            )
            app.max_questions.set("")
            self.assertIsNone(app._render_options().max_questions)
            self.assertNotIn("--max-questions", app._build_cli_command())

    def test_gui_preset_save_and_load_round_trip(self):
        from tempfile import TemporaryDirectory

        app = TriviaCountdownApp(self.root)
        with TemporaryDirectory() as tmp, patch.object(app, "_questions_changed"):
            preset_file = Path(tmp) / "custom.json"
            app.randomize.set(True)
            app.seed.set("7")
            app.max_questions.set("15")
            app.topic_filter.set("Gospels")
            app.min_difficulty.set("2")
            app.max_difficulty.set("5")
            app.theme.set("emerald")
            app.option_values["question_duration"].set("14.0")
            app.option_values["start_delay"].set("12.0")

            with patch("trivia_countdown.gui.filedialog.asksaveasfilename", return_value=str(preset_file)):
                app._save_preset()
            self.assertTrue(preset_file.is_file())

            app._reset_defaults()
            self.assertFalse(app.randomize.get())
            self.assertEqual(app.seed.get(), "")
            self.assertEqual(app.max_questions.get(), "")
            self.assertEqual(app.topic_filter.get(), "")
            self.assertEqual(app.min_difficulty.get(), "")
            self.assertEqual(app.max_difficulty.get(), "")
            self.assertEqual(app.theme.get(), "classic")
            self.assertEqual(app.option_values["question_duration"].get(), "10.0")

            with patch("trivia_countdown.gui.filedialog.askopenfilename", return_value=str(preset_file)):
                app._load_preset()
            self.assertTrue(app.randomize.get())
            self.assertEqual(app.seed.get(), "7")
            self.assertEqual(app.max_questions.get(), "15")
            self.assertEqual(app.topic_filter.get(), "Gospels")
            self.assertEqual(app.min_difficulty.get(), "2")
            self.assertEqual(app.max_difficulty.get(), "5")
            self.assertEqual(app.theme.get(), "emerald")
            self.assertEqual(app.option_values["question_duration"].get(), "14.0")
            self.assertEqual(app.option_values["start_delay"].get(), "12.0")

    def test_save_preview_png_exports_full_resolution_image(self):
        from tempfile import TemporaryDirectory
        from PIL import Image

        app = TriviaCountdownApp(self.root)
        self.assertTrue(app.save_preview_button.instate(["disabled"]))
        sample_image = Image.new("RGBA", (320, 180), (11, 34, 82, 255))
        app._questions = [self.question]
        app._selected_question = 0
        app._show_preview(sample_image, 10.0, 60.0, 4)
        self.assertFalse(app.save_preview_button.instate(["disabled"]))

        with TemporaryDirectory() as tmp:
            out_png = Path(tmp) / "preview.png"
            with patch("trivia_countdown.gui.filedialog.asksaveasfilename", return_value=str(out_png)):
                app._save_preview_png()
            self.assertTrue(out_png.is_file())
            with Image.open(out_png) as saved:
                self.assertEqual(saved.size, (320, 180))

    @unittest.skipUnless(os.name == "nt", "Windows path display")
    def test_windows_network_paths_keep_their_network_prefix(self):
        app = TriviaCountdownApp(self.root)
        with patch.object(app, "_start_preview"), patch(
            "trivia_countdown.gui.filedialog.askopenfilename", return_value="//server/share/Trivia's/source.mp4"
        ):
            app._choose_video()
        self.assertEqual(app.video_path.get(), r"\\server\share\Trivia's\source.mp4")
        self.assertEqual(app.output_path.get(), r"\\server\share\Trivia's\source_trivia_countdown.mp4")


if __name__ == "__main__":
    unittest.main()
