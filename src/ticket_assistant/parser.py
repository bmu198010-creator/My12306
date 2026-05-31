from __future__ import annotations

from .models import TrainTicket


def parse_left_ticket_response(payload: dict) -> list[TrainTicket]:
    result = payload.get("data", {}).get("result", [])
    station_map = payload.get("data", {}).get("map", {})
    tickets: list[TrainTicket] = []
    for raw in result:
        fields = raw.split("|")
        if len(fields) < 33:
            continue
        tickets.append(_parse_ticket(fields, station_map))
    return tickets


def _parse_ticket(fields: list[str], station_map: dict[str, str]) -> TrainTicket:
    return TrainTicket(
        train_code=fields[3],
        from_station=station_map.get(fields[6], fields[6]),
        to_station=station_map.get(fields[7], fields[7]),
        start_time=fields[8],
        arrive_time=fields[9],
        duration=fields[10],
        can_buy=fields[11] in {"Y", "I"},
        note=fields[1] or fields[11],
        business_seat=_at(fields, 32),
        premium_seat=_at(fields, 25),
        first_seat=_at(fields, 31),
        second_seat=_at(fields, 30),
        advanced_soft_sleeper=_at(fields, 21),
        soft_sleeper=_at(fields, 23),
        moving_sleeper=_at(fields, 33),
        hard_sleeper=_at(fields, 28),
        soft_seat=_at(fields, 24),
        hard_seat=_at(fields, 29),
        no_seat=_at(fields, 26),
    )


def _at(fields: list[str], index: int) -> str:
    return fields[index].strip() if index < len(fields) else ""
