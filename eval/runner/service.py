"""The connection to the memory service."""

import json
import urllib.error
import urllib.request
from collections.abc import Callable

# send(method, path, body) returns the reply's JSON, or None if the reply is empty.
# Every request to the memory service goes through one such function.
Send = Callable[..., dict | None]

# How long to wait for a reply. With consolidation on, saving a chat or ending the days before
# the question labels a whole day's notes, one call after another: a day of the development
# set has up to 713 notes, about 90 calls, and a call at effort low takes up to 13 seconds.
TIMEOUT_SECONDS = 3600


class ServiceError(Exception):
    """A reply from the memory service that is not 2xx."""

    def __init__(self, status: int, message: str):
        super().__init__(f"memory service replied {status}: {message}")
        self.status = status


def connect(base_url: str) -> Send:
    # The service runs on this machine, so any proxy is bypassed.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def send(method: str, path: str, body: dict | None = None) -> dict | None:
        request = urllib.request.Request(
            base_url.rstrip("/") + path,
            method=method,
            data=None if body is None else json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as reply:
                text = reply.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            raise ServiceError(error.code, _message(error.read().decode("utf-8"))) from None
        return json.loads(text) if text else None

    return send


def _message(text: str) -> str:
    """The service's own message, from a reply such as {"error": "..."}."""
    try:
        return json.loads(text)["error"]
    except (ValueError, KeyError, TypeError):
        return text
