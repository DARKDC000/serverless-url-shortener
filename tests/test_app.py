import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import app


class Missing(Exception):
    pass


class FakeTable:
    meta = SimpleNamespace(client=SimpleNamespace(
        exceptions=SimpleNamespace(ConditionalCheckFailedException=Missing)))

    def __init__(self):
        self.items = {}

    def put_item(self, Item, **_):
        self.items[Item["code"]] = dict(Item)

    def get_item(self, Key):
        item = self.items.get(Key["code"])
        return {"Item": item} if item else {}

    def update_item(self, Key, **_):
        if Key["code"] not in self.items:
            raise Missing()
        item = self.items[Key["code"]]
        item["clicks"] += 1
        return {"Attributes": item}


def call(route, code=None, body=None):
    return app.handler({"routeKey": route, "body": body,
                        "pathParameters": {"code": code}}, None)


class ShortenerTests(unittest.TestCase):
    def setUp(self):
        app._table = FakeTable()

    def test_create_redirect_stats(self):
        res = call("POST /links", body='{"url": "https://example.com"}')
        self.assertEqual(res["statusCode"], 201)
        code = json.loads(res["body"])["code"]
        res = call("GET /{code}", code)
        self.assertEqual(res["headers"]["Location"], "https://example.com")
        self.assertEqual(json.loads(call("GET /links/{code}", code)["body"])["clicks"], 1)

    def test_bad_input(self):
        for body in (None, "x", "[]", '{"url": 5}', '{"url": "javascript:alert(1)"}'):
            self.assertEqual(call("POST /links", body=body)["statusCode"], 400, body)

    def test_unknown_code(self):
        self.assertEqual(call("GET /{code}", "nope")["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
