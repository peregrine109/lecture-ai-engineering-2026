"""第8回 宿題（実装）：出典のページが、検索で取得したページに含まれるかのルール。APIキー不要。"""

import pytest

from app import agent as agent_module
from app import gate
from tests.test_gate import CASE, HIT, fake_model

SEARCHED = ["search_materials"]


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        # 第5回の宿題で、実際にエージェントが書いた出典の形
        ("元の重みは固定します（第2回・PDF p.52）", {(2, 52)}),
        ("変化分だけを学習します（第2回・PDF p.51, p.52）", {(2, 51), (2, 52)}),
        ("要約に置き換えます（第3回・PDF p.39, 65）", {(3, 39), (3, 65)}),
        ("次の会話に戻します（第3回・PDF p.13、p.39）", {(3, 13), (3, 39)}),
        ("（根拠：第2回・PDF p.42-43）", {(2, 42), (2, 43)}),
        ("（第1回・PDF p.61）…（第1回・PDF p.62）", {(1, 61), (1, 62)}),
        ("第2回・PDF p.51〜53", {(2, 51), (2, 52), (2, 53)}),
        ("第 2 回・PDF p. 52", {(2, 52)}),
        # 並びの続きに見えても、ページ番号ではない数字は数えない
        ("第2回・PDF p.52、3つの点に注意します", {(2, 52)}),
        ("出典なしの回答です", set()),
    ],
)
def test_cited_pages_are_extracted(answer, expected):
    assert gate.cited_pages(answer) == expected


def test_rule_passes_only_when_every_cited_page_was_retrieved():
    retrieved = {(2, 51), (2, 52)}
    check = lambda answer: gate.check_answer(answer, SEARCHED, [], 2, retrieved)["cited_pages_retrieved"]
    assert check("固定します（第2回・PDF p.52）")
    assert check("（第2回・PDF p.51, p.52）")
    assert not check("固定します（第2回・PDF p.99）")              # 検索していないページ
    assert not check("（第2回・PDF p.52, p.53）")                  # 1ページでも取得していなければ不合格
    assert not check("（第3回・PDF p.52）")                        # ページ番号が同じでも回が違う


def test_no_citation_fails_only_the_citation_rule():
    checks = gate.check_answer("元の重みは固定します。", SEARCHED, [], 2, {(2, 52)})
    assert not checks["citation"] and checks["cited_pages_retrieved"]


def test_rule_has_a_display_name_and_a_metric():
    assert gate.CHECK_NAMES["cited_pages_retrieved"] == "出典のページ"
    assert "出典のページ" in gate.fingerprint(agent_module, gate.load_gate_config())["judge"]


def test_gate_fails_a_case_that_cites_a_page_it_did_not_retrieve(monkeypatch):
    monkeypatch.setattr("app.retrieval.search", lambda *args, **kwargs: [HIT])  # 取得するのは第2回 p.52 だけ
    ok = gate.run_case(agent_module.agent, CASE, fake_model("元の重みは固定します（第2回・PDF p.52）"))
    made_up = gate.run_case(agent_module.agent, CASE, fake_model("元の重みは固定します（第2回・PDF p.99）"))
    assert ok["passed"] and ok["checks"]["cited_pages_retrieved"]
    assert not made_up["passed"]
    assert [k for k, v in made_up["checks"].items() if not v] == ["cited_pages_retrieved"]
    assert gate.summarize([[ok, made_up]])["cited_pages_retrieved_rate"] == 0.5
