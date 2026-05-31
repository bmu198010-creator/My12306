from __future__ import annotations

import json
import socket
from dataclasses import dataclass
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener


LEFT_TICKET_ENDPOINTS = (
    "https://kyfw.12306.cn/otn/leftTicket/query",
    "https://kyfw.12306.cn/otn/leftTicket/queryA",
    "https://kyfw.12306.cn/otn/leftTicket/queryO",
)


@dataclass(frozen=True)
class QueryRequest:
    train_date: str
    from_station: str
    to_station: str
    purpose_codes: str = "ADULT"


class TicketClient:
    def __init__(self, timeout: int = 15) -> None:
        self.timeout = timeout
        self._opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def query_left_tickets(self, query: QueryRequest) -> dict:
        last_error: Exception | None = None
        for endpoint in LEFT_TICKET_ENDPOINTS:
            url = f"{endpoint}?{urlencode(self._query_params(query))}"
            try:
                return self._get_json(url)
            except (HTTPError, URLError, TimeoutError, socket.timeout, ValueError) as exc:
                last_error = exc
                continue
        if last_error is None:
            raise RuntimeError("No 12306 query endpoint configured.")
        raise RuntimeError(f"12306 query failed: {last_error}") from last_error

    def _get_json(self, url: str) -> dict:
        request = Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/125.0 Safari/537.36"
                ),
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Referer": "https://kyfw.12306.cn/otn/leftTicket/init",
            },
        )
        with self._opener.open(request, timeout=self.timeout) as response:
            payload = response.read().decode("utf-8")
        return json.loads(payload)

    @staticmethod
    def _query_params(query: QueryRequest) -> dict[str, str]:
        return {
            "leftTicketDTO.train_date": query.train_date,
            "leftTicketDTO.from_station": query.from_station,
            "leftTicketDTO.to_station": query.to_station,
            "purpose_codes": query.purpose_codes,
        }
