import requests

import os

import time

class Youtube:

    def __init__(self):

        self.api_key = os.getenv("YOUTUBE_API")

        self.copy_right = 0

        self.format = ["mp3", "m4a", "WAV", "1080", "720", "480", "360", "144"]

        self.scrape_api = os.getenv(
            "VIDEO_DOWNLOAD_API_KEY",
            "dfcb6d76f2f6a9894gjkege8a4ab232222",
        )

        self.base_url = "https://p.savenow.to/api/v2/download"

        self.headers = {
            "Accept": "application/json",
            "Origin": "https://video-download-api.com",
            "Referer": "https://video-download-api.com/",
        }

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

        formats = {f.upper(): f for f in self.format}

        if fmt.upper() not in formats:

            error = (
                f"Available formats: {self.format}"
            )

            raise Exception(error)

        fmt = formats[fmt.upper()]

        params = {

            "format": "wav" if fmt == "WAV" else fmt,

            "url": url,

            "apikey": self.scrape_api,
        }

        response = requests.get(
            self.base_url,
            params=params,
            headers=self.headers,
            timeout=30,
        )

        try:

            data = response.json()

        except ValueError:

            data = {}

        print(data)

        if response.status_code != 200 or data.get("success") is not True:

            message = (
                data.get("message")
                or data.get("text")
                or f"Download initialization failed (HTTP {response.status_code})"
            )

            raise Exception(message)

        info = data.get("info") or {}

        title = data.get("title") or info.get("title")

        thumb = info.get("image") or data.get("thumbnail_url")

        download_url = data.get("url")

        if not download_url:

            progress_url = data.get("progress_url")

            if not progress_url:

                raise Exception("Download initialization failed: missing progress_url")

            download_url = self.get_file(progress_url)

        results = {

            "title": title,

            "thumb": thumb,

            "download_url": download_url
        }

        return results

    def get_file(self, progress_url, retries=100):

        for _ in range(retries):

            response = requests.get(progress_url, timeout=30)

            if response.status_code != 200:

                raise Exception(f"Progress request failed (HTTP {response.status_code})")

            data = response.json()

            progress = data.get("progress")

            if progress is not None and progress < 1000:

                time.sleep(3)

                continue

            if data.get("success") in (1, True) and data.get("download_url"):

                return data.get("download_url")

            if progress is None or progress >= 1000:

                message = (
                    data.get("text")
                    or data.get("message")
                    or "Failed to get download URL"
                )

                raise Exception(message)

            time.sleep(3)

        raise Exception("Failed to get download URL")