import json, os

def _table():
    import boto3
    return boto3.resource("dynamodb").Table(os.environ["TABLE"])

def handler(event, context):
    if "requestContext" in event:                      # a browser: read only, never refreshes
        if event.get("rawPath", "/").endswith("/data"):
            item = _table().get_item(Key={"pk": "latest"}).get("Item")
            body = item["body"] if item else json.dumps({"events": [], "cells": [], "places": {}, "generated": None})
            return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": body}
        page = open(os.path.join(os.path.dirname(__file__), "map.html"), encoding="utf-8").read()
        return {"statusCode": 200, "headers": {"Content-Type": "text/html; charset=utf-8"}, "body": page}
    from run_live import fetch_forecast, run          # scheduled run
    from locations import LOCATIONS
    base = json.load(open(os.path.join(os.path.dirname(__file__), "baselines.json")))
    result = run(base, fetch_forecast(LOCATIONS))
    _table().put_item(Item={"pk": "latest", "body": json.dumps(result, ensure_ascii=False)})
    return {"events": len(result["events"]), "cells": len(result["cells"])}
