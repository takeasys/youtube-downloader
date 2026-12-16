import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from youtube_downloader import YouTubeDownloader


class CookiesTests(unittest.TestCase):
    def test_cookie_file_is_passed_for_both_modes(self):
        for mode in ("video", "audio"):
            for cookies in ("", r"C:\private\cookies.txt"):
                with self.subTest(mode=mode, cookies=bool(cookies)):
                    app = MagicMock()
                    with patch("youtube_downloader.yt_dlp.YoutubeDL") as downloader:
                        with patch("youtube_downloader.bundled_ffmpeg_location", return_value=None):
                            YouTubeDownloader._download_video(
                                app, "https://example.com/video", Path("downloads"), mode, cookies
                            )
                    options = downloader.call_args.args[0]
                    self.assertEqual(options.get("cookiefile"), cookies or None)
                    self.assertTrue(options["noplaylist"])
                    downloader.return_value.__enter__.return_value.download.assert_called_once_with(
                        ["https://example.com/video"]
                    )

    def test_missing_cookie_file_does_not_start_download(self):
        app = MagicMock()
        app.url_var.get.return_value = "https://example.com/video"
        app.cookies_file_var.get.return_value = r"C:\missing\cookies.txt"
        app._text.side_effect = lambda key, **kwargs: key
        with patch("youtube_downloader.Path.is_file", return_value=False):
            with patch("youtube_downloader.messagebox.showerror") as showerror:
                with patch("youtube_downloader.threading.Thread") as thread:
                    YouTubeDownloader._handle_download(app, "video")
        showerror.assert_called_once()
        thread.assert_not_called()

    def test_selected_cookie_file_is_forwarded_to_worker(self):
        app = MagicMock()
        app.url_var.get.return_value = "https://example.com/video"
        app.cookies_file_var.get.return_value = r"C:\private\cookies.txt"
        app.output_dir_var.get.return_value = "downloads"
        app._text.return_value = ""
        with patch("youtube_downloader.Path.is_file", return_value=True):
            with patch("youtube_downloader.Path.mkdir"):
                with patch("youtube_downloader.threading.Thread") as thread:
                    YouTubeDownloader._handle_download(app, "audio")
        self.assertEqual(
            thread.call_args.kwargs["args"],
            ("https://example.com/video", Path("downloads"), "audio", r"C:\private\cookies.txt"),
        )
        thread.return_value.start.assert_called_once()


if __name__ == "__main__":
    unittest.main()
