import requests

import os

import time


class Youtube:

    def __init__(self):

        self.api_key = os.getenv("YOUTUBE_API")

        self.copy_right = 0

        self.format = ["mp3", "m4a", "WAV", "1080", "720", "480", "360", "144"]

        self.scrape_api = "NzcyYjQ1NTI0NzdjMTVjYTVhOGYyMDBlYTRhOGQyYTgwZDk4OTAxZGI4NDJkN2FhYzRmM2VjYTMyYTNlMTQwOHxNVGM1TmpBME16RTBORFl3TWc9PQ=="

        self.base_url = "https://cnv.cx/v2/converter"

        self.iframe_url = "https://iframe.y2meta-uk.com/"

        self.session = requests.Session()

        self.headers = {

            "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:158.0) Gecko/20100101 Firefox/158.0",

            "Accept": "*/*",

            "Accept-Language": "en-US,en;q=0.9",

            "Accept-Encoding": "gzip, deflate, br, zstd",

            "Content-Type": "application/x-www-form-urlencoded",

            "key": self.scrape_api,

            "Origin": "https://iframe.y2meta-uk.com",

            "Referer": "https://iframe.y2meta-uk.com/",

            "Connection": "keep-alive",

            "Sec-Fetch-Dest": "empty",

            "Sec-Fetch-Mode": "cors",

            "Sec-Fetch-Site": "cross-site",

            "Pragma": "no-cache",

            "Cache-Control": "no-cache",

            "TE": "trailers",

        }

    def _establish_session(self):

        try:

            self.session.get(self.iframe_url, headers=self.headers, timeout=15)

        except Exception:

            pass

    def _extract_video_id(self, url):

        if "youtu.be/" in url:

            return url.split("youtu.be/")[-1].split("?")[0].split("&")[0]

        if "v=" in url:

            return url.split("v=")[-1].split("&")[0].split("#")[0]

        return None

    def _fetch_key(self, video_id):

        if not video_id:

            return self.scrape_api

        try:

            key_headers = dict(self.headers)

            key_headers.pop("Content-Type", None)

            key_headers.pop("key", None)

            response = self.session.get(

                f"https://cnv.cx/v2/sanity/key?id={video_id}",

                headers=key_headers,

                timeout=15,

            )

            if response.status_code == 200:

                data = response.json()

                key = data.get("key") or data.get("token") or data.get("apiKey")

                if key:

                    return key

        except Exception:

            pass

        return self.scrape_api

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

        data = {

            "link": url,

            "format": fmt,

            "audioBitrate": "256",

            "videoQuality": "720",

            "filenameStyle": "pretty",

            "vCodec": "h264",

        }

        self._establish_session()

        video_id = self._extract_video_id(url)

        fresh_key = self._fetch_key(video_id)

        request_headers = dict(self.headers)

        request_headers["key"] = fresh_key

        response = self.session.post(self.base_url, headers=request_headers, data=data)

        print(response)

        if response.status_code != 200:

            raise Exception(f"Download initialization failed: {response.text}")

        result = response.json()

        print(result)

        if result.get("status") != "tunnel":

            raise Exception("Download initialization failed")

        download_url = result.get("url")

        filename = result.get("filename")

        title = filename

        thumb = None

        results = {

            "title": title,

            "thumb": thumb,

            "download_url": download_url,

        }

        return results

    def get_file(self, progress_url, retries=100):

        for _ in range(retries):

            response = self.session.get(progress_url, headers=self.headers, timeout=15)

            data = response.json()

            if data.get("success") == 1:

                return data.get("download_url")

            time.sleep(1)

        raise Exception("Failed to get download URL")
