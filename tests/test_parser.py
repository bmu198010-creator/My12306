import unittest

from ticket_assistant.models import is_available
from ticket_assistant.parser import parse_left_ticket_response
from ticket_assistant.stations import parse_station_js


class ParserTests(unittest.TestCase):
    def test_parse_station_js(self) -> None:
        js = "var station_names ='@bjb|北京北|VAP|beijingbei|bjb|0@shh|上海|SHH|shanghai|sh|1';"

        stations = parse_station_js(js)

        self.assertEqual(stations["北京北"].code, "VAP")
        self.assertEqual(stations["上海"].pinyin, "shanghai")

    def test_parse_left_ticket_response(self) -> None:
        fields = [""] * 38
        fields[1] = "预订"
        fields[3] = "G1"
        fields[6] = "BJP"
        fields[7] = "SHH"
        fields[8] = "07:00"
        fields[9] = "11:30"
        fields[10] = "04:30"
        fields[11] = "Y"
        fields[30] = "有"
        fields[31] = "3"
        fields[32] = "无"
        payload = {"data": {"result": ["|".join(fields)], "map": {"BJP": "北京", "SHH": "上海"}}}

        tickets = parse_left_ticket_response(payload)

        self.assertEqual(len(tickets), 1)
        self.assertEqual(tickets[0].train_code, "G1")
        self.assertEqual(tickets[0].second_seat, "有")
        self.assertTrue(tickets[0].has_available_seat(["二等座"]))
        self.assertFalse(tickets[0].has_available_seat(["商务座"]))

    def test_is_available(self) -> None:
        self.assertTrue(is_available("有"))
        self.assertTrue(is_available("1"))
        self.assertFalse(is_available("无"))
        self.assertFalse(is_available("--"))


if __name__ == "__main__":
    unittest.main()
