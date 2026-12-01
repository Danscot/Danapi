import requests

import os

import time

import subprocess

import json


class Youtube:

    def __init__(self):

        self.api_key = os.getenv("YOUTUBE_API")

        self.copy_right = 0

        self.format = ["mp3", "m4a", "WAV", "1080", "720", "480", "360", "144"]

        self.cookies_file = os.getenv("YTDLP_COOKIES")

        self.browser = os.getenv("YTDLP_BROWSER")

    def _yt_cmd(self, extra_args):

        cmd = ["yt-dlp", "--no-playlist", "--no-warnings"]

        cmd.extend(extra_args)

        if self.cookies_file:

            cmd.extend(["--cookies", self.cookies_file])

        elif self.browser:

            cmd.extend(["--cookies-from-browser", self.browser])

        return cmd

    def _run_yt(self, url, fmt):

        if fmt in ("mp3", "m4a", "WAV"):

            audio_fmt = "mp3" if fmt == "WAV" else fmt

            extra = [

                "-x",

                "--audio-format",

                audio_fmt,

                "--audio-quality",

                "0",

                "-g",

                "--print",

                "%(title)s",

                "--print",

                "%(thumbnail)s",

            ]

        else:

            height = fmt.replace("p", "") if fmt.endswith("p") else fmt

            extra = [

                "-f",

                f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",

                "-g",

                "--print",

                "%(title)s",

                "--print",

                "%(thumbnail)s",

            ]

        extra.append(url)

        cmd = self._yt_cmd(extra)

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode != 0:

            raise Exception(f"yt-dlp failed: {result.stderr.strip()}")

        lines = [line for line in result.stdout.splitlines() if line.strip()]

        if not lines:

            raise Exception("yt-dlp returned no output")

        download_url = lines[-1]

        title = lines[0] if len(lines) > 1 else None

        thumb = lines[1] if len(lines) > 2 else None

        return download_url, title, thumb

    def search(self, q, limit=10):

        url = "https://www.googleapis.com/youtube/v3/search"

        params = {

            "part": "snippet",

            "q": q,

            "type": "video",

            "maxResults": limit + 5,

            "key": self.api_key,

        }

        response = requests.get(url, params=params)

        if response.status_code != 200:

            raise Exception(f"Failed to fetch data: {response.text}")

        print(response)

        data = response.json()

        videos = []

        for item in data.get("items", []):

            if item["id"].get("kind") != "youtube#video":

                continue

            video_id = item["id"].get("videoId")

            if not video_id:

                continue

            snippet = item["snippet"]

            videos.append({

                "title": snippet["title"],

                "url": f"https://www.youtube.com/watch?v={video_id}",

                "thumbnail": snippet["thumbnails"]["high"]["url"],

                "channel": snippet["channelTitle"],

                "description": snippet.get("description", ""),

            })

            if len(videos) == limit:

                break

        return videos

    def downloader(self, url, fmt):

        fmt = str(fmt.strip().replace('"', '').replace("'", ""))

        if fmt not in self.format:

            error = (

                f"Available formats: {self.format}"

            )

            raise Exception(error)

        download_url, title, thumb = self._run_yt(url, fmt)

        results = {

            "title": title or "YouTube Video",

            "thumb": thumb,

            "download_url": download_url,

        }

        return results

    def get_file(self, progress_url, retries=100):

        for _ in range(retries):

            response = requests.get(progress_url, timeout=15)

            data = response.json()

            if data.get("success") == 1:

                return data.get("download_url")

            time.sleep(1)

        raise Exception("Failed to get download URL")
