"""Check Windows minimum dimensions independently of host display settings."""

import unittest
from unittest.mock import Mock

from trivia_countdown.gui import TriviaCountdownApp


class WindowsLayoutTests(unittest.TestCase):
    def test_window_minimum_tracks_content_within_tk_limits(self):
        for requested, maximum, expected in [
            ((763, 515), (1920, 1040), (1152, 648)),
            ((1106, 684), (1920, 1040), (1152, 684)),
            ((1412, 796), (1920, 1040), (1412, 796)),
            ((1412, 796), (1280, 720), (1280, 720)),
        ]:
            with self.subTest(requested=requested, maximum=maximum):
                app = Mock()
                app.root.maxsize.return_value = maximum
                app.winfo_reqwidth.return_value, app.winfo_reqheight.return_value = requested
                TriviaCountdownApp._fit_windows_minimum(app)
                app.root.minsize.assert_called_once_with(*expected)
