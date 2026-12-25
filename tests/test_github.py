import http.client
import io
import urllib.error
import urllib.request

import github
import pytest


class Reply(io.BytesIO):
    headers = {"Link": '<https://api.github.com/x?per_page=1&page=57>; rel="last"'}


class CutShort(Reply):
    def read(self, *_):
        raise http.client.IncompleteRead(b"[")


@pytest.fixture
def answers(monkeypatch):
    queue, pauses = [], []

    def reply(*_, **__):
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(urllib.request, "urlopen", reply)
    monkeypatch.setattr(github.time, "sleep", pauses.append)
    monkeypatch.setattr(github, "_token", "secret-token")
    return queue


def http_error(code):
    return urllib.error.HTTPError("https://api.github.com/x", code, "", {}, None)


def test_temporary_failures_are_retried(answers):
    answers += [CutShort(b""), http_error(502), TimeoutError(), Reply(b"not json"), Reply(b"[1]")]
    assert github.get("x") == [1]


def test_a_missing_page_fails_at_once_without_showing_the_token(answers):
    answers += [http_error(404), Reply(b"[1]")]
    with pytest.raises(RuntimeError, match="HTTP 404") as error:
        github.get("x?since=1")
    assert "secret-token" not in str(error.value)
    assert len(answers) == 1


def test_lists_are_counted_from_the_last_page_link(answers):
    answers.append(Reply(b"[{}]"))
    assert github.count("x") == 57
