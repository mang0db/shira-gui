from dataclasses import dataclass, field, is_dataclass, fields
from datetime import datetime
from json import JSONEncoder
from pathlib import Path
from typing import Dict, Optional, Any, Type

import yaml
from PySide6.QtCore import QObject, Signal

from shira_modules.metadata_tagger import Tags


class DynamicDict:
    """Wrapper Class that makes dictionary accessible as objects"""
    def __init__(self, data: dict):
        self._data = {}
        for key, value in data.items():
            self._data[key] = self._convert_value(value)

    def _convert_value(self, value):
        """리스트 등에 nested 된 요소도 recursive하게 처리"""
        if isinstance(value, dict):
            return DynamicDict(value)
        elif isinstance(value, list):
            # 리스트 내부 요소 변환
            return [self._convert_value(item) for item in value]
        else:
            return value

    def __getattr__(self, name):
        if name in self._data:
            return self._data[name]
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def __setattr__(self, name, value):
        if name == '_data':
            super().__setattr__(name, value)
        else:
            if isinstance(value, dict):
                self._data[name] = DynamicDict(value)
            else:
                self._data[name] = value

    def __delattr__(self, name):
        if name in self._data:
            del self._data[name]
        else:
            raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        if isinstance(value, dict):
            self._data[key] = DynamicDict(value)
        else:
            self._data[key] = value

    def __delitem__(self, key):
        del self._data[key]

    def __contains__(self, key):
        return key in self._data

    def items(self):
        return self._data.items()

    def keys(self):
        return self._data.keys()

    def values(self):
        return self._data.values()

    def __len__(self):
        return len(self._data)

    def __str__(self):
        return str(self._data)

    def __repr__(self):
        return f"{self.__class__.__name__}({self._data})"

    def clear(self):
        self._data.clear()

    def copy(self):
        return DynamicDict(self._data.copy())

    def get(self, key, default=None):
        return self._data.get(key, default)

    def pop(self, key, default=None):
        return self._data.pop(key, default)

    def popitem(self):
        return self._data.popitem()

    def setdefault(self, key, default=None):
        if key not in self._data:
            self._data[key] = self._convert_value(default)
        return self._data[key]

    def update(self, other=None, **kwargs):
        if other is not None:
            if isinstance(other, DynamicDict):
                other = other._data
            for key, value in other.items():
                self[key] = value
        for key, value in kwargs.items():
            self[key] = value

    def to_dict(self):
        result = {}
        for key, value in self._data.items():
            if isinstance(value, DynamicDict):
                result[key] = value.to_dict()
            else:
                result[key] = value
        return result

@dataclass
class DynamicDataclass:
    _dynamic_fields: Dict[str, Any] = field(init=False)

    def __post_init__(self):
        self._dynamic_fields = {}

    def __getattr__(self, name):
        if name in [f.name for f in fields(self.__class__)]:
            return super().__getattribute__(name)
        if name in self._dynamic_fields:
            return self._dynamic_fields[name]
        raise AttributeError(f"'{self.__class__.__name__}' has no attribute '{name}'")

    def __setattr__(self, name, value):
        dataclass_fields = {f.name for f in fields(self.__class__)}
        if name in dataclass_fields or name == '_dynamic_fields':
            super().__setattr__(name, value)
        else:
            if not hasattr(self, '_dynamic_fields'):
                self._dynamic_fields = {}

            if isinstance(value, dict):
                self._dynamic_fields[name] = DynamicDict(value)
            else:
                self._dynamic_fields[name] = value


def dataclass_to_dict(instance: Any) -> dict:
    """Serialize dataclass instance into dictionary format"""
    if not is_dataclass(instance):
        if isinstance(instance, DynamicDict):
            return instance.to_dict()
        # Path 직접 처리
        if isinstance(instance, Path):
            return {"__type__": "Path", "value": instance.absolute().as_posix()}
        return instance

    result = {}
    for f in fields(instance):
        value = getattr(instance, f.name)
        if f.name == '_dynamic_fields':
            continue

        if is_dataclass(value) or isinstance(value, DynamicDict):
            result[f.name] = dataclass_to_dict(value)
        elif isinstance(value, dict):
            result[f.name] = {k: dataclass_to_dict(v) for k, v in value.items()}
        elif isinstance(value, Path):
            result[f.name] = {
                "__type__": "Path",
                "value": value.absolute().as_posix()
            }
        else:
            result[f.name] = value

    # _dynamic_fields 처리
    if hasattr(instance, '_dynamic_fields'):
        for key, value in instance._dynamic_fields.items():
            result[key] = dataclass_to_dict(value)

    return result


def dict_to_dataclass(data: Dict[str, Any], cls: Type) -> Any:
    """Deserialize dictionary into dataclass instance"""
    if not is_dataclass(cls):
        return data

    field_types = {f.name: f.type for f in fields(cls)}
    init_args = {}
    dynamic_fields = {}

    def _process_value(value):
        """Helper function that recursively converts values based on their type"""
        if isinstance(value, dict):
            if "__type__" in value:
                if value["__type__"] == "Path":
                    return Path(value["value"])
        return value

    for key, value in data.items():
        processed_value = _process_value(value)

        if key in field_types:
            field_type = field_types[key]
            # 값이 딕셔너리이고 필드 타입이 데이터클래스인 경우 재귀 호출
            if is_dataclass(field_type) and isinstance(processed_value, dict):
                init_args[key] = dict_to_dataclass(processed_value, field_type)
            else:
                init_args[key] = processed_value
        else:
            # 동적 필드도 값 변환을 거친 후 할당
            dynamic_fields[key] = processed_value

    instance = cls(**init_args)

    if hasattr(instance, '_dynamic_fields'):
        for key, value in dynamic_fields.items():
            setattr(instance, key, value)

    return instance


@dataclass
class TrackData:
    """A structured class to hold all information about a single track."""
    # Initial data from yt-dlp playlist extraction
    id: str
    url: str
    title: str  # This will be the initial title, updated after metadata fetch

    # Data added after full metadata fetch (from smart_metadata, musicbrainz)
    artist: Optional[str | list[str]] = None
    album: Optional[str] = None
    albumartist: Optional[str | list[str]] = None
    track: Optional[int] = None
    tracktotal: Optional[int] = None
    year: Optional[str] = None
    date: Optional[str] = None
    cover_url: Optional[str] = None
    cover_bytes: Optional[bytes] = None
    lyrics: Optional[str] = None
    comments: Optional[str] = None

    # GUI-specific data managed by MetadataFetcher
    available_formats: list[Dict[str, Any]] = field(default_factory=list)
    selected_itag: Optional[str] = None
    format_fallback_warning: Optional[str] = None

    # To hold the full, raw yt-dlp dictionary for functions that need deep access
    raw_ydl_info: Dict[str, Any] = field(default_factory=dict, repr=False)

    def to_tags_dict(self) -> dict:
        """
        Converts the track data into a dictionary compatible with the `Tags` TypedDict,
        which is used by the metadata_tagger and get_final_location functions.
        """
        tags = {
            "title": self.title,
            "album": self.album,
            "artist": self.artist,
            "albumartist": self.albumartist,
            "track": self.track,
            "tracktotal": self.tracktotal,
            "year": self.year,
            "date": self.date,
            "cover_url": self.cover_url,
            "cover_bytes": self.cover_bytes,
            "lyrics": self.lyrics,
            "comments": self.comments,
        }
        # Filter out None values to avoid issues with taggers
        return {k: v for k, v in tags.items() if v is not None}

    def update_from_tags_dict(self, tags: Dict[str, Any]):
        """Updates the object's attributes from a 'Tags' dictionary."""
        for key, value in tags.items():
            if hasattr(self, key):
                setattr(self, key, value)


class SongSignals(QObject):
    download_status_changed = Signal(bool)
    download_progress_changed = Signal(int)
    metadata_changed = Signal()


@dataclass
class Song(DynamicDataclass):
    tags: Tags
    cover_image_path: Optional[Path] = None

    is_downloaded: bool = field(default=False, repr=False)
    download_progress: int = field(default=0, repr=False) # 0-100

    signals: SongSignals = field(default_factory=SongSignals, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()

    def set_download_status(self, downloaded: bool):
        if self.is_downloaded != downloaded:
            self.is_downloaded = downloaded
            self.signals.download_status_changed.emit(self.is_downloaded)

    def set_download_progress(self, progress: int):
        progress = max(0, min(100, progress))
        if self.download_progress != progress:
            self.download_progress = progress
            self.signals.download_progress_changed.emit(self.download_progress)

    @property
    def title(self) -> str:
        return self.tags.get('title')

    @property
    def artist(self) -> str | list[str]:
        return self.tags.get('artist')

    @property
    def album(self) -> str:
        return self.tags.get('album')

    @property
    def lyrics(self) -> Optional[str]:
        return self.tags.get('lyrics')

    def display_info(self):
        print(f"Title: {self.title or 'N/A'}")
        print(f"Artist: {self.artist or 'N/A'}")
        print(f"Album: {self.album or 'N/A'}")
        if self.track_number:
            print(f"Track: {self.track_number}")
        if self.duration:
            mins, secs = divmod(self.duration, 60)
            print(f"Duration: {int(mins)}:{int(secs):02d}")
        if self.cover_image_path:
            print(f"Cover Image: '{self.cover_image_path}'")

        # print dynamic fields
        for key, value in self._dynamic_fields.items():
            print(f"{key.replace('_', ' ').title()}: {value}")


@dataclass
class Settings(DynamicDataclass):
    ffmpeg_location: Optional[Path] = None
    audio_quality: Optional[str] = None
    cookie_location: Optional[Path] = None
    cover_size: Optional[int] = None
    cover_format: Optional[str] = None
    folder_template: Optional[str] = None
    file_template: Optional[str] = None
    wrap_singles: Optional[bool] = None
    use_locale: Optional[str] = None
    max_concurrent_downloads: Optional[int] = None


class CustomJSONEncoder(JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Path):
            return {
                "__type__": "Path",
                "value": obj.absolute().as_posix()
            }
        elif hasattr(obj, 'isoformat'):
            return {
                "__type__": "datetime",
                "value": obj.isoformat()
            }
        elif isinstance(obj, bytes):
            return obj.decode('utf-8')
        elif isinstance(obj, set):
            return list(obj)

        try:
            return JSONEncoder.default(self, obj)
        except TypeError:
            return str(obj)

class YAMLConfigHandler:
    @staticmethod
    def get_default_settings() -> dict:
        """Return default settings"""

        # Create default instances of dataclasses
        settings = Settings(
            ffmpeg_location=None,
            audio_quality="128kbps AAC",
            cookie_location=None,
            cover_size=1200,
            cover_format="jpg",
            folder_template="{albumartist}/{title}",
            file_template="{track:02d}. {title}",
            wrap_singles=True,
            use_locale=None,
            max_concurrent_downloads=6,
        )

        # Convert to dict format
        return dataclass_to_dict(settings)

    @staticmethod
    def save_settings(settings_path: Path, settings) -> None:
        """설정을 YAML 파일로 저장"""
        settings_dict = dataclass_to_dict(settings)
        with open(settings_path, 'w', encoding='utf-8') as f:
            yaml.dump(settings_dict, f, allow_unicode=True, sort_keys=False, default_flow_style=False)

    @staticmethod
    def load_settings(settings_path: Path, settings_class) -> Any:
        """YAML 파일에서 설정 로드. 파일이 없으면 기본 설정으로 생성"""
        try:
            if not settings_path.exists():
                # 기본 설정으로 새 파일 생성
                default_settings = YAMLConfigHandler.get_default_settings()
                # Here we convert the dict to the dataclass instance before saving, to ensure consistency
                default_settings_instance = dict_to_dataclass(default_settings, settings_class)
                YAMLConfigHandler.save_settings(settings_path, default_settings_instance)
                return default_settings_instance

            with open(settings_path, 'r', encoding='utf-8') as f:
                settings_dict = yaml.safe_load(f) or {}
                if not settings_dict:  # 파일은 있지만 비어있는 경우
                    default_settings = YAMLConfigHandler.get_default_settings()
                    default_settings_instance = dict_to_dataclass(default_settings, settings_class)
                    YAMLConfigHandler.save_settings(settings_path, default_settings_instance)
                    return default_settings_instance
                return dict_to_dataclass(settings_dict, settings_class)

        except Exception as e:
            raise ValueError(f"Error loading settings from {settings_path}: {str(e)}")


# YAML 직렬화 custom representer
def path_representer(dumper, data):
    return dumper.represent_scalar(
        '!Path',
        data.absolute().as_posix()
    )

def datetime_representer(dumper, data):
    return dumper.represent_scalar(
        '!datetime',
        data.isoformat()
    )


# YAML 역직렬화를 위한 custom constructor
def path_constructor(loader, node):
    value = loader.construct_scalar(node)
    return Path(value)

def datetime_constructor(loader, node):
    value = loader.construct_scalar(node)
    return datetime.fromisoformat(value)


# YAML에 custom 타입 등록
yaml.add_representer(Path, path_representer)
yaml.add_representer(datetime, datetime_representer)

yaml.add_constructor('!Path', path_constructor)
yaml.add_constructor('!datetime', datetime_constructor)