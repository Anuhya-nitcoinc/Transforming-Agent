from __future__ import annotations

import json
from pathlib import Path

import httpx

from app.services.delivery.handlers.folder_handler import DeliveryResult


class APIHandler:
    async def deliver(self, file_path: str, destination: str, options: dict | None = None) -> DeliveryResult:
        options = options or {}
        headers = dict(options.get("headers", {}))
        if options.get("bearer_token"):
            headers["Authorization"] = f"Bearer {options['bearer_token']}"
        async with httpx.AsyncClient(timeout=60) as client:
            for attempt in range(2):
                if options.get("api_mode") == "json_payload":
                    response = await client.post(destination, json=json.loads(Path(file_path).read_text()), headers=headers)
                else:
                    with Path(file_path).open("rb") as file:
                        response = await client.post(destination, files={"file": (Path(file_path).name, file)}, headers=headers)
                if 200 <= response.status_code < 300:
                    return DeliveryResult(True, destination, None)
                if response.status_code < 500 or attempt == 1:
                    return DeliveryResult(False, destination, str(response.status_code))
        return DeliveryResult(False, destination, "request failed")
