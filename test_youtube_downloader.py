import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from yt_dlp.utils import PostProcessingError

from youtube_downloader import DownloadedSourceCleanupPP, YouTubeDownloader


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
                    youtube_dl = downloader.return_value.__enter__.return_value
                    youtube_dl.download.assert_called_once_with(["https://example.com/video"])
                    youtube_dl.add_post_processor.assert_called_once()
                    self.assertEqual(
                        youtube_dl.add_post_processor.call_args.kwargs["when"],
                        "after_move",
                    )

    def test_cleanup_removes_downloaded_sources_but_preserves_final_output(self):
        with TemporaryDirectory() as directory:
            final_file = Path(directory) / "video.mp4"
            source_file = Path(directory) / "video.f137.mp4"
            unrelated_file = Path(directory) / "other.mp4"
            final_file.touch()
            source_file.touch()
            unrelated_file.touch()

            _, info = DownloadedSourceCleanupPP().run({
                "filepath": str(final_file),
                "requested_downloads": [
                    {"filepath": str(source_file)},
                    {"filepath": str(final_file)},
                ],
            })

            self.assertTrue(final_file.is_file())
            self.assertFalse(source_file.exists())
            self.assertTrue(unrelated_file.is_file())
            self.assertEqual(info["filepath"], str(final_file))

    def test_cleanup_failure_is_reported_as_postprocessing_error(self):
        with TemporaryDirectory() as directory:
            final_file = Path(directory) / "video.mp4"
            source_file = Path(directory) / "video.f137.mp4"
            final_file.touch()
            source_file.touch()

            with patch("youtube_downloader.os.remove", side_effect=PermissionError("locked")):
                with self.assertRaises(PostProcessingError):
                    DownloadedSourceCleanupPP().run({
                        "filepath": str(final_file),
                        "requested_downloads": [{"filepath": str(source_file)}],
                    })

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
