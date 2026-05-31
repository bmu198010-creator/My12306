from __future__ import annotations

import argparse
import sys
import time
import webbrowser
from datetime import datetime
from urllib.parse import quote

from .client import QueryRequest, TicketClient
from .models import SEAT_FIELDS, TrainTicket
from .parser import parse_left_ticket_response
from .stations import StationStore


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "query":
            return run_query(args)
        if args.command == "monitor":
            return run_monitor(args)
    except KeyboardInterrupt:
        print("\n已停止。")
        return 130
    except Exception as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    parser.print_help()
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="12306 余票查询和提醒助手")
    subparsers = parser.add_subparsers(dest="command", required=True)

    query = subparsers.add_parser("query", help="查询一次余票")
    add_common_args(query)

    monitor = subparsers.add_parser("monitor", help="循环监控余票")
    add_common_args(monitor)
    monitor.add_argument("--interval", type=int, default=60, help="检查间隔秒数，最小 30")
    monitor.add_argument("--max-checks", type=int, default=0, help="最多检查次数，0 表示一直检查")
    monitor.add_argument("--open-browser", action="store_true", help="发现可用车次时打开 12306 官方页面")
    return parser


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--date", required=True, help="乘车日期，格式 YYYY-MM-DD")
    parser.add_argument("--from", dest="from_station", required=True, help="出发站中文名")
    parser.add_argument("--to", dest="to_station", required=True, help="到达站中文名")
    parser.add_argument("--purpose", default="ADULT", help="乘客类型，默认 ADULT")
    parser.add_argument("--seats", default="", help="席别，多个用英文逗号分隔")
    parser.add_argument("--trains", default="", help="指定车次，多个用英文逗号分隔")
    parser.add_argument("--prefixes", default="", help="车次前缀，多个用英文逗号分隔，例如 G,D,C")
    parser.add_argument("--refresh-stations", action="store_true", help="强制刷新车站代码缓存")


def run_query(args: argparse.Namespace) -> int:
    tickets = fetch_and_filter(args)
    print_ticket_table(tickets, parse_csv(args.seats))
    return 0


def run_monitor(args: argparse.Namespace) -> int:
    interval = max(args.interval, 30)
    checks = 0
    target_seats = parse_csv(args.seats)

    while True:
        checks += 1
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] 第 {checks} 次检查")
        tickets = fetch_and_filter(args)
        print_ticket_table(tickets, target_seats)

        available = [ticket for ticket in tickets if ticket.has_available_seat(target_seats)]
        if available:
            print("\a")
            print(f"发现 {len(available)} 趟符合条件的可购车次。请在 12306 官方页面手动提交订单。")
            if args.open_browser:
                open_12306_page(args)
            return 0

        if args.max_checks and checks >= args.max_checks:
            print("达到最大检查次数，未发现符合条件的可购车次。")
            return 1
        time.sleep(interval)


def fetch_and_filter(args: argparse.Namespace) -> list[TrainTicket]:
    validate_date(args.date)
    seats = parse_csv(args.seats)
    validate_seats(seats)

    store = StationStore()
    from_code = store.resolve_code(args.from_station, refresh=args.refresh_stations)
    to_code = store.resolve_code(args.to_station, refresh=args.refresh_stations)
    client = TicketClient()
    payload = client.query_left_tickets(
        QueryRequest(
            train_date=args.date,
            from_station=from_code,
            to_station=to_code,
            purpose_codes=args.purpose,
        )
    )
    tickets = parse_left_ticket_response(payload)
    return filter_tickets(tickets, seats=seats, trains=parse_csv(args.trains), prefixes=parse_csv(args.prefixes))


def filter_tickets(
    tickets: list[TrainTicket],
    seats: list[str],
    trains: list[str],
    prefixes: list[str],
) -> list[TrainTicket]:
    selected = tickets
    if trains:
        train_set = {train.upper() for train in trains}
        selected = [ticket for ticket in selected if ticket.train_code.upper() in train_set]
    if prefixes:
        prefix_tuple = tuple(prefix.upper() for prefix in prefixes)
        selected = [ticket for ticket in selected if ticket.train_code.upper().startswith(prefix_tuple)]
    if seats:
        selected = [ticket for ticket in selected if ticket.has_available_seat(seats)]
    return selected


def print_ticket_table(tickets: list[TrainTicket], seats: list[str]) -> None:
    if not tickets:
        print("没有符合条件的车次。")
        return

    display_seats = seats or ["商务座", "一等座", "二等座", "软卧", "硬卧", "硬座", "无座"]
    header = ["车次", "出发", "到达", "发车", "抵达", "历时", *display_seats, "状态"]
    rows = []
    for ticket in tickets:
        rows.append(
            [
                ticket.train_code,
                ticket.from_station,
                ticket.to_station,
                ticket.start_time,
                ticket.arrive_time,
                ticket.duration,
                *[ticket.seat_value(name) or "--" for name in display_seats],
                "可购" if ticket.can_buy else ticket.note,
            ]
        )
    print(format_table(header, rows))


def format_table(header: list[str], rows: list[list[str]]) -> str:
    widths = [len(item) for item in header]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], display_len(value))

    lines = [format_row(header, widths), format_row(["-" * width for width in widths], widths)]
    lines.extend(format_row(row, widths) for row in rows)
    return "\n".join(lines)


def format_row(row: list[str], widths: list[int]) -> str:
    return "  ".join(pad_display(value, width) for value, width in zip(row, widths))


def pad_display(value: str, width: int) -> str:
    return value + " " * (width - display_len(value))


def display_len(value: str) -> int:
    return sum(2 if ord(char) > 127 else 1 for char in value)


def parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def validate_date(value: str) -> None:
    datetime.strptime(value, "%Y-%m-%d")


def validate_seats(seats: list[str]) -> None:
    unknown = [seat for seat in seats if seat not in SEAT_FIELDS]
    if unknown:
        valid = "、".join(SEAT_FIELDS)
        raise ValueError(f"不支持的席别：{','.join(unknown)}。可选：{valid}")


def open_12306_page(args: argparse.Namespace) -> None:
    url = (
        "https://kyfw.12306.cn/otn/leftTicket/init?"
        f"linktypeid=dc&fs={quote(args.from_station)}&ts={quote(args.to_station)}"
        f"&date={quote(args.date)}&flag=N,N,Y"
    )
    webbrowser.open(url)
