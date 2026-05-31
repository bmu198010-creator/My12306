from __future__ import annotations

from dataclasses import dataclass


SEAT_FIELDS = {
    "商务座": "business_seat",
    "特等座": "premium_seat",
    "一等座": "first_seat",
    "二等座": "second_seat",
    "高级软卧": "advanced_soft_sleeper",
    "软卧": "soft_sleeper",
    "动卧": "moving_sleeper",
    "硬卧": "hard_sleeper",
    "软座": "soft_seat",
    "硬座": "hard_seat",
    "无座": "no_seat",
}


@dataclass(frozen=True)
class TrainTicket:
    train_code: str
    from_station: str
    to_station: str
    start_time: str
    arrive_time: str
    duration: str
    can_buy: bool
    note: str
    business_seat: str = ""
    premium_seat: str = ""
    first_seat: str = ""
    second_seat: str = ""
    advanced_soft_sleeper: str = ""
    soft_sleeper: str = ""
    moving_sleeper: str = ""
    hard_sleeper: str = ""
    soft_seat: str = ""
    hard_seat: str = ""
    no_seat: str = ""

    def seat_value(self, seat_name: str) -> str:
        field = SEAT_FIELDS.get(seat_name)
        if not field:
            return ""
        return getattr(self, field, "")

    def has_available_seat(self, seat_names: list[str]) -> bool:
        if not seat_names:
            return self.can_buy
        return any(is_available(self.seat_value(name)) for name in seat_names)


def is_available(value: str) -> bool:
    normalized = value.strip()
    return bool(normalized and normalized not in {"无", "--", "*", "候补"})
