"""Small GitHub API client using the login `gh` already has.

The token is kept in memory only. It is never printed, saved or put in an address.
"""

import json
import re
import subprocess
import time
import urllib.error
import urllib.request

API = "https://api.github.com/"
_token = ""


def _login() -> str:
    command = ["gh", "auth", "token"]
    return subprocess.run(command, capture_output=True, check=True, encoding="utf-8").stdout.strip()


def fetch(path: str, body: dict | None = None) -> tuple[object, str]:
    """The parsed answer and its Link header, retrying when GitHub is slow or asks for a pause."""
    global _token
    problem = ""
    for attempt in range(8):
        _token = _token or _login()
        headers = {"Authorization": f"Bearer {_token}", "User-Agent": "contributor-departure"}
        data = json.dumps(body).encode() if body else None
        try:
            request = urllib.request.Request(API + path, data, headers)
            with urllib.request.urlopen(request, timeout=60) as response:
                answer = json.load(response)
                if body and answer.get("errors"):
                    problem = str(answer["errors"])[:200]
                else:
                    return answer, response.headers.get("Link", "")
        except urllib.error.HTTPError as error:
            problem = f"HTTP {error.code}"
            if error.code == 401:
                _token = ""  # it expires after some hours, and gh renews it
            elif error.code in (404, 409, 422):
                break
        except (
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
            json.JSONDecodeError,
        ) as error:
            problem = type(error).__name__
        time.sleep(min(2**attempt, 60))
    raise RuntimeError(f"GitHub request failed: {path.split('?')[0]} ({problem})")


def get(path: str) -> object:
    return fetch(path)[0]


def count(path: str) -> int:
    """How many items a list has, read from the last page number at one item a page."""
    items, link = fetch(path + ("&" if "?" in path else "?") + "per_page=1")
    last = re.search(r'[?&]page=(\d+)>; rel="last"', link)
    return int(last.group(1)) if last else len(items)
