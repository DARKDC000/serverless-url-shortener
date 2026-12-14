import base64
import json
import os
import secrets
import string
from urllib.parse import urlparse

ALPHABET = string.ascii_letters + string.digits
_table = None


def get_table():
    global _table
    if _table is None:
        import boto3  # provided by the Lambda runtime
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def respond(status, body=None, headers=None):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", **(headers or {})},
        "body": json.dumps(body) if body is not None else "",
    }


def create_link(event):
    try:
        raw = event.get("body") or ""
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode()
        url = json.loads(raw)["url"]
        parsed = urlparse(url)
        valid = parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except (ValueError, KeyError, TypeError, AttributeError):
        valid = False
    if not valid or len(url) > 2048:
        return respond(400, {"error": "Send JSON like {\"url\": \"https://example.com\"}"})

    table = get_table()
    for _ in range(3):
        code = "".join(secrets.choice(ALPHABET) for _ in range(7))
        try:
            table.put_item(
                Item={"code": code, "url": url, "clicks": 0},
                ConditionExpression="attribute_not_exists(code)",
            )
            return respond(201, {"code": code, "url": url})
        except table.meta.client.exceptions.ConditionalCheckFailedException:
            continue
    return respond(503, {"error": "Could not create a code, try again"})


def redirect(code):
    table = get_table()
    try:
        item = table.update_item(
            Key={"code": code},
            UpdateExpression="ADD clicks :one",
            ConditionExpression="attribute_exists(code)",
            ExpressionAttributeValues={":one": 1},
            ReturnValues="ALL_NEW",
        )["Attributes"]
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return respond(404, {"error": "Not found"})
    return respond(302, headers={"Location": item["url"]})


def stats(code):
    item = get_table().get_item(Key={"code": code}).get("Item")
    if not item:
        return respond(404, {"error": "Not found"})
    return respond(200, {"code": code, "url": item["url"], "clicks": int(item["clicks"])})


def handler(event, context):
    route = event.get("routeKey")
    if route == "POST /links":
        return create_link(event)
    code = (event.get("pathParameters") or {}).get("code", "")
    if route == "GET /{code}":
        return redirect(code)
    if route == "GET /links/{code}":
        return stats(code)
    return respond(404, {"error": "Not found"})
