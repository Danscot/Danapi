import requests

import os

import time

import subprocess

import json

import sys

import shutil


class Youtube:

    def __init__(self):

        self.api_key = os.getenv("YOUTUBE_API")

        self.copy_right = 0

        self.format = ["mp3", "m4a", "WAV", "1080", "720", "480", "360", "144"]

        self.cookies_file = os.getenv("YTDLP_COOKIES")

        self.browser = os.getenv("YTDLP_BROWSER")

        self.yt_path = shutil.which("yt-dlp")

        if not self.yt_path:

            venv_bin = os.path.dirname(sys.executable)

            candidate = os.path.join(venv_bin, "yt-dlp")

            if os.path.exists(candidate):

                self.yt_path = candidate

    def _yt_cmd(self, extra_args):

        cmd = [self.yt_path, "--no-playlist", "--no-warnings"]

        cmd.extend(extra_args)

        if self.cookies_file:

            cmd.extend(["--cookies", self.cookies_file])

        elif self.browser:

            cmd.extend(["--cookies-from-browser", self.browser])

        return cmd

    def _run_yt(self, url, fmt):

        if fmt in ("mp3", "m4a", "WAV"):

            base_extra = [

                "-f",

                "bestaudio",

                "-g",

                "--print",

                "%(title)s",

                "--print",

                "%(thumbnail)s",

            ]

        else:

            height = fmt.replace("p", "") if fmt.endswith("p") else fmt

            base_extra = [

                "-f",

                f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",

                "-g",

                "--print",

                "%(title)s",

                "--print",

                "%(thumbnail)s",

            ]

        clients = ["android", "tv_embedded", "web_embedded", "web"]

        last_error = None

        for client in clients:

            extra = list(base_extra)

            extra.insert(2, "--extractor-args")

            extra.insert(3, f"youtube:player_client={client}")

            extra.append(url)

            cmd = self._yt_cmd(extra)

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

            if result.returncode == 0:

                lines = [line for line in result.stdout.splitlines() if line.strip()]

                if lines:

                    download_url = lines[-1]

                    title = lines[0] if len(lines) > 1 else None

                    thumb = lines[1] if len(lines) > 2 else None

                    return download_url, title, thumb

            last_error = result.stderr.strip()

        raise Exception(f"yt-dlp failed: {last_error or 'unknown error'}")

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
