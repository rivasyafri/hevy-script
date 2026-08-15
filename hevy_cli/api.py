"""Minimal Hevy API client (stdlib urllib)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE = "https://api.hevyapp.com"


class ApiError(RuntimeError):
    def __init__(self, status: int, body: str, path: str):
        self.status = status
        self.body = body
        self.path = path
        snippet = body[:300].replace("\n", " ")
        super().__init__(f"HTTP {status} {path}: {snippet}")


class HevyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: dict | None = None,
    ) -> Any:
        url = f"{BASE}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"api-key": self.api_key, "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code in (401, 403):
                raise ApiError(
                    e.code,
                    "Unauthorized — check Pro + developer API key for this profile.",
                    path,
                ) from e
            raise ApiError(e.code, err_body, path) from e

    def list_routines(self) -> list[dict]:
        page = 1
        all_routines: list[dict] = []
        while True:
            data = self._request(
                "GET",
                "/v1/routines",
                query={"page": page, "pageSize": 10},
            )
            all_routines.extend(data.get("routines") or [])
            page_count = int(data.get("page_count") or 1)
            if page >= page_count:
                break
            page += 1
        return all_routines

    def list_exercise_templates(self) -> list[dict]:
        page = 1
        all_items: list[dict] = []
        while True:
            data = self._request(
                "GET",
                "/v1/exercise_templates",
                query={"page": page, "pageSize": 100},
            )
            all_items.extend(data.get("exercise_templates") or [])
            page_count = int(data.get("page_count") or 1)
            if page >= page_count:
                break
            page += 1
        return all_items

    def create_routine(self, routine: dict) -> dict:
        return self._request("POST", "/v1/routines", body={"routine": routine})

    def update_routine(self, routine_id: str, routine: dict) -> dict:
        return self._request(
            "PUT",
            f"/v1/routines/{routine_id}",
            body={"routine": routine},
        )
