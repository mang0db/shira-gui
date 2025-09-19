import functools
import json
import re
import shutil
import os
import subprocess
from pathlib import Path

from yt_dlp import YoutubeDL
from yt_dlp import DownloadError

from ytmusicapi import YTMusic

from .data_models import TrackData
from .metadata_parser import clean_title, get_year
from .metadata_tagger import MV_SEPARATOR_VISUAL, Tags, get_cover
from .utils import convert_itag_to_quality_name


class Downloader:
    def __init__(
        self,
        final_path: Path,
        temp_path: Path,
        cookies_location: Path,
        ffmpeg_location: Path,
        itag: str,
        cover_size: int,
        cover_format: str,
        cover_quality: int,
        template_folder: str,
        template_file: str,
        exclude_tags: str | None,
        truncate: int,
        dump_json: bool = False,
        use_playlist_name: bool = False,
        overwrite: bool = False,
            **kwargs,
    ):

        self.ytmusic = YTMusic()
        self.final_path = final_path
        self.temp_path = temp_path
        self.cookies_location = cookies_location
        self.ffmpeg_location = ffmpeg_location
        self.itag = itag
        self.cover_size = cover_size
        self.cover_format = cover_format
        self.cover_quality = cover_quality
        self.template_folder = template_folder
        self.template_file = template_file
        self.exclude_tags = [i.lower() for i in exclude_tags.split(",")] if exclude_tags is not None else []
        self.truncate = None if truncate is not None and truncate < 4 else truncate

        self.dump_json = dump_json
        # edit: tags are not managed as class variables
        # self.tags: Tags | None = None
        self.soundcloud = False
        self.default_ydl_opts = {"progress": True, "quiet": True, "no_warnings": True, "fixup": "never"}
        self.use_playlist_name = use_playlist_name
        self.overwrite = overwrite

    def get_ydl_extract_info(self, url) -> dict:
        ydl_opts: dict[str, str | bool] = {"quiet": True, "no_warnings": True, "extract_flat": True}
        if self.cookies_location is not None:
            ydl_opts["cookiefile"] = str(self.cookies_location)
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info is None:
                raise Exception(f"Failed to extract info for {url}")
            return info

    def get_download_queue(self, url) -> list[TrackData]:
        url = url.split("&")[0]
        download_queue = []
        ydl_extract_info: dict = self.get_ydl_extract_info(url)

        if self.dump_json:
            # audio_formats = [ x for x in ydl_extract_info["formats"] if "acodec" in x and x["acodec"] != "none" ]
            # audio_formats = sorted(audio_formats, key = lambda x: x["quality"], reverse=True)

            f = open("info.json", "w", encoding="utf8")
            json.dump(ydl_extract_info, f, indent=4, ensure_ascii=False)
            f.close()

        if "soundcloud" in ydl_extract_info["webpage_url"] :
            # f = open("info.json", "w", encoding="utf8")
            # json.dump(ydl_extract_info, f, indent=4, ensure_ascii=False)
            # f.close()

            # raise Exception("Not a YouTube URL")
            if str(self.final_path) == "./YouTube Music":
                self.final_path = Path("./SoundCloud")
            self.soundcloud = True
        if "MPREb_" in ydl_extract_info["webpage_url_basename"]:
            ydl_extract_info = self.get_ydl_extract_info(ydl_extract_info["url"])
        if "playlist" in ydl_extract_info["webpage_url_basename"]:
            if self.use_playlist_name:
                playlist_name = ydl_extract_info.get("title", "Unknown Playlist")
                self.final_path = self.final_path / self.get_sanitized_string(playlist_name, True)

            # Create TrackData objects from the playlist entries
            for entry in ydl_extract_info["entries"]:
                if entry: # Skip None entries if any
                    download_queue.append(TrackData(
                        id=entry.get('id'),
                        url=entry.get('url'),
                        title=entry.get('title', 'Unknown Title')
                    ))

        if "watch" in ydl_extract_info["webpage_url_basename"] or self.soundcloud:
            # Create a TrackData object for a single video
            download_queue.append(TrackData(
                id=ydl_extract_info.get('id'),
                url=ydl_extract_info.get('webpage_url'),
                title=ydl_extract_info.get('title', 'Unknown Title')
            ))

        return download_queue

    def get_artist(self, artist_list):
        if len(artist_list) == 1:
            return artist_list[0]["name"]
        return ", ".join([i["name"] for i in artist_list][:-1]) + f' & {artist_list[-1]["name"]}'

    def get_ytmusic_watch_playlist(self, video_id):
        if self.soundcloud:
            return None
        ytmusic_watch_playlist = self.ytmusic.get_watch_playlist(video_id)
        if ytmusic_watch_playlist is None or isinstance(ytmusic_watch_playlist, str):
            raise Exception(f"Track is not available (None or string) {video_id}")

        if not ytmusic_watch_playlist["tracks"][0]["length"] and ytmusic_watch_playlist["tracks"][0].get("album"): # type: ignore
            raise Exception(f"Track is not available {video_id}")
        if not ytmusic_watch_playlist["tracks"][0].get("album"): # type: ignore
            return None
        return ytmusic_watch_playlist

    def search_track(self, title):
        return self.ytmusic.search(title, "songs")[0]["videoId"]

    @functools.lru_cache
    def get_ytmusic_album(self, browse_id):
        return self.ytmusic.get_album(browse_id)

    def get_tags(self, ytmusic_watch_playlist, track: dict[str, str | int]) -> Tags:
        '''
        if self.tags is None:
            return self.__collect_tags(ytmusic_watch_playlist, track)
        else:
            return self.tags
        '''
        # edit: always call __col;ect_tags
        return self.__collect_tags(ytmusic_watch_playlist, track)

    def __collect_tags(self, ytmusic_watch_playlist, track: dict[str, str | int]):
        """collects tag information into self.tags"""

        # edit: self.tags are no longer used.
        '''
        if self.tags is not None:
            return self.tags
        '''

        video_id = ytmusic_watch_playlist["tracks"][0]["videoId"]
        ytmusic_album: dict = self.ytmusic.get_album(ytmusic_watch_playlist["tracks"][0]["album"]["id"])
        _year, _date = get_year(track, ytmusic_album)
        tags: Tags = {
            "title": clean_title(ytmusic_watch_playlist["tracks"][0]["title"]),
            "album": ytmusic_album["title"],
            "albumartist": self.get_artist(ytmusic_album["artists"]),
            "artist": self.get_artist(ytmusic_watch_playlist["tracks"][0]["artists"]),
            "comments": f"https://music.youtube.com/watch?v={video_id}",
            "track": 1,
            "tracktotal": ytmusic_album["trackCount"],
            "date": _date,
            "year": _year,
            "cover_url": f'{ytmusic_watch_playlist["tracks"][0]["thumbnail"][0]["url"].split("=")[0]}'
            + f'=w{self.cover_size}-l{self.cover_quality}-{"rj" if self.cover_format == "jpg" else "rp"}'
        }

        for i, video in enumerate(self.get_ydl_extract_info(f'https://www.youtube.com/playlist?list={str(ytmusic_album["audioPlaylistId"])}')["entries"]):
            if video["id"] == video_id:
                tags["track"] = i + 1
                break
            if ytmusic_watch_playlist["lyrics"]:
                lyrics_data = self.ytmusic.get_lyrics(ytmusic_watch_playlist["lyrics"])
                if lyrics_data is not None and "lyrics" in lyrics_data:
                    tags["lyrics"] = lyrics_data["lyrics"]

        # edit: always return collected tags directly.
        #self.tags = tags
        return tags

    def get_sanitized_string(self, dirty_string, is_folder):
        dirty_string = re.sub(r'[\\/:*?"<>|;]', "_", dirty_string)
        if is_folder:
            dirty_string = dirty_string[: self.truncate]
            if dirty_string.endswith("."):
                dirty_string = dirty_string[:-1] + "_"
        else:
            if self.truncate is not None:
                dirty_string = dirty_string[: self.truncate - 4]
        return dirty_string.strip()

    def get_temp_location(self, song_id):
        if self.soundcloud:
            return self.temp_path / f"{song_id}.mp3"
        return self.temp_path / f"{song_id}.m4a"

    def get_fixed_location(self, song_id):
        if self.soundcloud:
            return self.temp_path / f"{song_id}_fixed.mp3"
        return self.temp_path / f"{song_id}_fixed.m4a"

    def get_final_location(self, tags, extension=".m4a", is_single=False, single_folders=False):
        # Split folder and file templates into components
        final_location_folder = self.template_folder.split("/")
        final_location_file = self.template_file.split("/")

        # Handle special case for singles when single_folders is disabled
        if is_single and not single_folders and self.template_folder.endswith("/{album}"):
            folder = self.template_folder[:-8]  # Remove "/{album}" from the end
            if len(folder.strip()) == 0:
                folder = "./"  # Use current directory if folder becomes empty
            final_location_folder = folder.split("/")
            # Adjust file template for singles
            if self.template_file.startswith("{track:02d} "):
                locfile = self.template_file[12:]  # Remove "{track:02d} " prefix
                final_location_file = "{title}".split("/") if locfile.strip() == "" else locfile.split("/")

        # Prepare filename-safe tags with proper type handling
        filename_safe_tags: dict[str, any] = {}
        for k, v in tags.items():
            # Preserve numeric types for specific keys that need them
            if k in ['track', 'tracktotal', 'year'] and isinstance(v, (int, float)):
                filename_safe_tags[k] = v
                continue

            # Convert various data types to string representation
            if isinstance(v, list):
                filename_safe_tags[k] = MV_SEPARATOR_VISUAL.join([str(vv) for vv in v])
            elif isinstance(v, bytes):
                filename_safe_tags[k] = v.decode('utf-8', errors='ignore')
            else:
                filename_safe_tags[k] = str(v)

        # Format and sanitize path components
        try:
            # Format and sanitize folder components
            final_location_folder_str = [self.get_sanitized_string(i.format(**filename_safe_tags), True) for i in final_location_folder]
            # Format and sanitize file components, adding extension to the last part
            final_location_file_str = [self.get_sanitized_string(i.format(**filename_safe_tags), True) for i in final_location_file[:-1]] + [
                self.get_sanitized_string(final_location_file[-1].format(**filename_safe_tags), False) + extension
            ]
            # Combine all components into a full path
            return self.final_path.joinpath(*final_location_folder_str).joinpath(*final_location_file_str)
        except (ValueError, KeyError) as e:
            # Fallback to simple filename if template formatting fails
            print(f"Filename template formatting error: {e}. Using fallback name.")
            fallback_name = self.get_sanitized_string(tags.get('title', 'Untitled'), False) + extension
            return self.final_path.joinpath(fallback_name)

    def get_cover_location(self, final_location):
        return final_location.parent / f"Cover.{self.cover_format}"

    def download(self, video_id, temp_location, itag_override=None):
        """
        Downloads audio using the specified video_id and itag.
        Uses the class's default itag if no itag_override is provided.

        Args:
            video_id (str): YouTube video ID to download.
            temp_location (Path): Temporary storage location.
            itag_override (str, optional): Specific itag to use for this download only. Defaults to None.

        Returns:
            tuple: (is_preferred_format(bool), status_message(str))
        """
        # Create new yt-dlp base options each time for thread safety
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "fixup": "never",
            "outtmpl": str(temp_location),
            "progress_hooks": self.default_ydl_opts.get('progress_hooks', [])
        }
        if self.cookies_location:
            ydl_opts["cookiefile"] = str(self.cookies_location)

        # 1. Determine which itag to use for downloading
        #    - Priority 1: itag_override parameter (if specified)
        #    - Priority 2: Default self.itag from the Downloader instance
        final_itag = itag_override if itag_override else self.itag

        if not final_itag:
            # Raise an error if no download format is specified
            raise DownloadError(f"No audio format (itag) specified for video_id: {video_id}")

        # 2. Specify the format using the determined itag
        ydl_opts["format"] = final_itag

        try:
            # 3. Try download
            with YoutubeDL(ydl_opts) as ydl:
                ydl.download([f"https://music.youtube.com/watch?v={video_id}"])

            # 4. Return results upon success
            is_preferred_format = (final_itag == self.itag)

            quality_str = f"itag {final_itag}" # str for TrackItemWidget

            return is_preferred_format, f"Downloaded as {convert_itag_to_quality_name(final_itag)}({quality_str})"

        except DownloadError as e:
            # When download fails, re-raise the error for DownloadWorker to handle
            # Downloader no longer handles fallback logic
            print(f"Download failed for {video_id} with itag {final_itag}: {e}")
            raise e

    def download_souncloud(self, url, temp_location):
        # opus is obviously a better format, however:
        # it's debatable whether soundcloud's mp3 is better than their opus
        # because they might just use lower quality audio for opus (there have been complaints)
        # this can be possibly later changed, for now we'll stick to mp3
        ydl_opts = {**self.default_ydl_opts, "format": "mp3", "outtmpl": str(temp_location)}

        if self.cookies_location is not None:
            ydl_opts["cookiefile"] = str(self.cookies_location)
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download(url)

    def fixup(self, temp_location, fixed_location):
        fixup = [self.ffmpeg_location, "-loglevel", "error", "-i", temp_location]
        codec = self.get_audio_codec(temp_location)
        if codec == "opus":
            fixup.extend(["-f", "mp4"])
        subprocess.run([*fixup, "-movflags", "+faststart", "-c", "copy", fixed_location], check=True)

    def move_to_final_location(self, fixed_location, final_location):
        final_location.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(fixed_location, final_location)

    def save_cover(self, tags, cover_location):
        with open(cover_location, "wb") as f:
            f.write(get_cover(tags["cover_url"]))

    def cleanup_temp_files_for_id(self, song_id: str):
        """Removes temporary files associated with a particular song_id"""
        temp_location = self.get_temp_location(song_id)
        fixed_location = self.get_fixed_location(song_id)

        # .part 파일까지 삭제
        files_to_delete = [
            temp_location,
            fixed_location,
            Path(f"{temp_location}.part")
        ]

        for file_path in files_to_delete:
            try:
                if file_path.exists():
                    os.remove(file_path)
                    print(f"Removed temp file: {file_path}")
            except OSError as e:
                print(f"Error removing temp file {file_path}: {e}")

    def cleanup(self):
        """Clean up entire temp folder"""
        if self.temp_path.exists():
            print(f"Cleaning up entire temp directory: {self.temp_path}")
            shutil.rmtree(self.temp_path, ignore_errors=True)

    def get_audio_codec(self, file_path):
        """Use ffprobe to extract the audio codec of the given file."""
        # TODO make sure ffprobe is in path as well? otherwise just allow pre-determined codecs like before this MR
        cmd = [
            "ffprobe",
            "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_name",
            "-of", "json",
            str(file_path)
        ]
        # Run ffprobe and parse output
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        codec_info = json.loads(result.stdout)
        # Extract and return codec name
        return codec_info["streams"][0]["codec_name"]