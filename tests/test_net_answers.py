"""Answers that aren't answers: a page that should be JSON, a search GitHub cut short, a refused search."""

from __future__ import annotations

import json

import pytest

from puzzle.context import make_context
from puzzle.db import Database
from puzzle.models import CallStats, Piece, PieceSet, QuerySet, RunMeta
from puzzle.net import Fetcher, OfflineMiss, Response
from puzzle.pipeline import run_warnings, search_warnings
from puzzle.runstore import RunStore
from puzzle.search import search

SEARCH = "https://api.github.com/search/repositories?q=x"
LOGIN = "<html>Welcome to the hotel wifi</html>"


class Script:
    """Answers in the order given, then repeats the last one."""

    def __init__(self, *answers: tuple[int, str]):
        self.answers, self.asked = list(answers), 0

    def request(self, method, url, headers, body):
        status, text = self.answers[min(self.asked, len(self.answers) - 1)]
        self.asked += 1
        if status == 0:
            raise OfflineMiss("no network")
        return Response(status, {}, text, url, raw_bytes=len(text))


def fetcher(tmp_path, *answers, retries=4):
    t = Script(*answers)
    return Fetcher(Database(tmp_path / "s.sqlite"), t, None, retries=retries, backoff=0), t


def found(cut: bool, n=0) -> str:
    return json.dumps({"total_count": n, "incomplete_results": cut, "items": []})


@pytest.mark.parametrize("url", [SEARCH, "https://registry.npmjs.org/x/latest", "https://pypi.org/pypi/x/json", "https://crates.io/api/v1/crates/x",
                                 "https://api.deps.dev/v3/projects/x", "https://api.osv.dev/v1/query", "https://api.github.com/repos/a/b"])
@pytest.mark.parametrize("body", [LOGIN, '{"items": [', ""])
def test_a_page_that_is_not_json_is_no_answer_and_is_not_cached(tmp_path, url, body):
    f, t = fetcher(tmp_path, (200, body), retries=0)
    assert f.request(url).status == 599 and f.get_json(url) is None
    assert t.asked == 2  # asked again: a login page must not be remembered for a week


def test_plain_text_answers_stay_plain_text(tmp_path):
    f, t = fetcher(tmp_path, (200, "0123abc"))
    sha = "https://api.github.com/repos/a/b/commits/main"
    assert f.request(sha, headers={"Accept": "application/vnd.github.sha"}).body == "0123abc"
    assert f.request("https://raw.githubusercontent.com/a/b/main/README.md").body == "0123abc"
    assert f.request("https://api.github.com/repos/a/b/x").status == 599


def test_a_search_cut_short_is_tried_once_more_and_then_counted(tmp_path):
    f, t = fetcher(tmp_path, (200, found(True)), (200, found(False)))
    with f.track() as st:
        assert f.get_json(SEARCH)["incomplete_results"] is False
    assert t.asked == 2 and st.failed_searches == 0
    f.request(SEARCH)
    assert t.asked == 2  # the full answer is cached

    f, t = fetcher(tmp_path / "b", (200, found(True, 3)))
    with f.track() as st:
        assert f.get_json(SEARCH)["total_count"] == 3  # what it did find is used
    assert t.asked == 2 and st.failed_searches == 1
    f.request(SEARCH)
    assert t.asked == 4  # half an answer is never cached


@pytest.mark.parametrize("answer", [(403, "saml"), (422, "Validation Failed"), (503, ""), (200, LOGIN), (0, "")])
def test_a_refused_search_is_counted(tmp_path, answer):
    f, _ = fetcher(tmp_path, answer, retries=0)
    with f.track() as st:
        try:
            f.request(SEARCH)
        except OfflineMiss:
            pass
    assert st.failed_searches == 1 and f.total.failed_searches == 1


def test_a_run_says_which_pieces_have_a_hole_in_their_search(tmp_path, monkeypatch):
    ctx = make_context(transport="recorded", fixture_dir=tmp_path / "none", db_path=tmp_path / "s.sqlite", llm_backend="none")
    ctx.fetcher.transport, ctx.fetcher.backoff, ctx.fetcher.limiter = Script((403, "saml")), 0, None
    ps = PieceSet(plan_title="t", pieces=[Piece(id="dates", title="dates", size="small_focused", queries=QuerySet(short="human dates"))])
    store = RunStore(tmp_path / "run")
    store.save_meta(RunMeta(run_id="run", plan_title="t"))
    store.save("search", search(ctx, ps, "D"), CallStats())
    ctx.close()
    assert "for dates" in search_warnings(store)[0] and "proof" in run_warnings(store)[0]


def test_old_runs_have_no_search_warning(tmp_path):
    from puzzle.config import PROJECT_ROOT

    assert search_warnings(RunStore(PROJECT_ROOT / "runs" / "20261216-004548-music-mapper")) == []
