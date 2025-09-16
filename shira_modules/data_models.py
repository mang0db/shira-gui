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
    """데이터클래스 인스턴스를 dictionary로 변환"""
    if not is_dataclass(instance):
        if isinstance(instance, DynamicDict):
            return instance.to_dict()
        return instance

    result = {}
    for f in fields(instance):
        value = getattr(instance, f.name)
        # _dynamic_fields는 별도로 처리하므로 pass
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
    """dictionary에서 데이터클래스 인스턴스 생성"""
    if not is_dataclass(cls):
        return data

    field_types = {f.name: f.type for f in fields(cls)}
    init_args = {}
    dynamic_fields = {}

    for key, value in data.items():
        if key in field_types:
            field_type = field_types[key]
            if isinstance(value, dict):
                # Check for custom types like Path
                if "__type__" in value:
                    if value["__type__"] == "Path":
                        init_args[key] = Path(value["value"])
                    else:
                        # Handle other potential custom types or just treat as dict
                        init_args[key] = value
                else:
                    # Recursively convert dict to dataclass if the field type is a dataclass
                    if is_dataclass(field_type):
                        init_args[key] = dict_to_dataclass(value, field_type)
                    else:
                        init_args[key] = value # Or DynamicDict(value) if you prefer
            else:
                init_args[key] = value
        else:
            # This key is not a defined field, so treat it as a dynamic field
            dynamic_fields[key] = value

    instance = cls(**init_args)

    # Set dynamic fields after initialization
    if hasattr(instance, '_dynamic_fields'):
        for key, value in dynamic_fields.items():
            # Use setattr to trigger the custom logic in DynamicDataclass
            setattr(instance, key, value)

    return instance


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
        """기본 설정값 반환"""
        # Create default instances of dataclasses

        settings = Settings(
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