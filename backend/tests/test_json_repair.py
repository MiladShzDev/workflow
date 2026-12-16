import unittest

from agent.response.json_repair import JsonRepair


class JsonRepairTests(unittest.TestCase):

    def test_valid_json_is_parsed_without_repair(self):
        value = JsonRepair.parse(
            '{"action":"create_file","path":"test.txt","content":"hello"}'
        )

        self.assertEqual(
            value["action"],
            "create_file",
        )

    def test_unescaped_quotes_inside_content_are_repaired(self):
        value = JsonRepair.parse(
            '{"action":"create_file","path":"test.txt","content":"print("hello")"}'
        )

        self.assertEqual(
            value["content"],
            'print("hello")',
        )

    def test_trailing_comma_is_repaired(self):
        value = JsonRepair.parse(
            '{"action":"create_file","path":"test.txt","content":"hello",}'
        )

        self.assertEqual(
            value["content"],
            "hello",
        )

    def test_invalid_json_returns_none(self):
        value = JsonRepair.parse(
            '{"action":'
        )

        self.assertIsNone(value)


if __name__ == "__main__":
    unittest.main()
