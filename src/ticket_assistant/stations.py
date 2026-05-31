from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen


STATION_URL = "https://www.12306.cn/index/script/core/common/station_name_v10103.js"
FALLBACK_STATION_URL = "https://kyfw.12306.cn/otn/resources/js/framework/station_name.js"


@dataclass(frozen=True)
class Station:
    name: str
    code: str
    pinyin: str
    short_pinyin: str


class StationStore:
    def __init__(self, cache_path: Path | None = None) -> None:
        self.cache_path = cache_path or Path("data") / "stations.json"

    def load(self, refresh: bool = False) -> dict[str, Station]:
        if not refresh and self.cache_path.exists():
            return self._load_cache()

        try:
            stations = fetch_stations()
            self._save_cache(stations)
            return stations
        except Exception:
            if self.cache_path.exists():
                return self._load_cache()
            raise

    def resolve_code(self, station_name: str, refresh: bool = False) -> str:
        stations = self.load(refresh=refresh)
        station = stations.get(station_name)
        if not station:
            candidates = ", ".join(sorted(name for name in stations if station_name in name)[:8])
            hint = f"。相近站名：{candidates}" if candidates else ""
            raise ValueError(f"找不到车站：{station_name}{hint}")
        return station.code

    def _load_cache(self) -> dict[str, Station]:
        payload = json.loads(self.cache_path.read_text(encoding="utf-8"))
        return {item["name"]: Station(**item) for item in payload}

    def _save_cache(self, stations: dict[str, Station]) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [station.__dict__ for station in sorted(stations.values(), key=lambda item: item.name)]
        self.cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_stations() -> dict[str, Station]:
    text = _download_station_js(STATION_URL)
    stations = parse_station_js(text)
    if stations:
        return stations
    text = _download_station_js(FALLBACK_STATION_URL)
    return parse_station_js(text)


def parse_station_js(text: str) -> dict[str, Station]:
    match = re.search(r"'([^']+)'", text)
    if not match:
        match = re.search(r'"([^"]+)"', text)
    if not match:
        return {}

    stations: dict[str, Station] = {}
    for item in match.group(1).split("@"):
        parts = item.split("|")
        if len(parts) < 5:
            continue
        short_pinyin, name, code, pinyin = parts[0], parts[1], parts[2], parts[3]
        if name and code:
            stations[name] = Station(name=name, code=code, pinyin=pinyin, short_pinyin=short_pinyin)
    return stations


def _download_station_js(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://www.12306.cn/index/",
        },
    )
    with urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8")
