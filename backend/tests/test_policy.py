import io
import json
import shutil
import subprocess
import tarfile

import chess
import pytest
from test_analysis import SECTION, FakeModel, analyze, settings

from ace.agents.schema import CORE, GROUPS, Section
from ace.cache import Cache
from ace.facts.service import build
from ace.policy import bundle
from ace.policy.guard import NO_BUNDLE, NO_DECISION, Guard, describe
from ace.policy.wasm import PolicyBundle, PolicyError

AGENTS = [agent for group in GROUPS.values() for agent in group]
CASES = json.loads((bundle.SOURCES / "cases" / "agents.json").read_text())
EVERY = [
    (agent, case, json.loads(json.dumps(case["input"]).replace("AGENT", agent)))
    for agent in AGENTS
    for case in CASES["every_agent"]
]
CHAT_CASES = json.loads((bundle.SOURCES / "cases" / "chat.json").read_text())["chat"]
BOT_CASES = json.loads((bundle.SOURCES / "cases" / "bot.json").read_text())["bot"]
JUDGED = [case for case in BOT_CASES if case["check"] != "choose"]
ONE = [(case["agent"], case, case["input"]) for case in CASES["one_agent"] + CHAT_CASES + JUDGED]


@pytest.fixture
def no_engine(monkeypatch):
    monkeypatch.setattr("ace.engine.find_stockfish", lambda: None)


@pytest.fixture(scope="module")
def policies(bundle_path) -> PolicyBundle:
    return PolicyBundle(bundle_path, bundle.entrypoints())


# The same cases that "opa test" runs, here through the Wasm bundle


@pytest.mark.parametrize(
    ("agent", "case", "request_"), EVERY + ONE, ids=[f"{a}: {c['name']}" for a, c, _ in EVERY + ONE]
)
def test_cases_in_wasm(policies, agent, case, request_):
    found = policies.decide(f"ace/agents/{agent}/{case['check']}", request_)
    assert found["allow"] is case["allow"]
    if case["allow"]:
        assert found["reasons"] == []
    elif case["reason"]:
        assert any(case["reason"] in reason for reason in found["reasons"])


def test_every_agent_has_its_decisions():
    agents = [*AGENTS, "chat", "bot"]
    wanted = {f"ace/agents/{agent}/{check}" for agent in agents for check in ("pre", "post")}
    wanted |= {"ace/agents/chat/marks", "ace/agents/bot/choose"}
    assert len(wanted) == 30
    assert set(bundle.entrypoints()) == wanted


# Loading


def test_bundle_holds_no_tests_or_local_paths(bundle_path):
    with tarfile.open(bundle_path) as found:
        names = found.getnames()
    assert not any("test" in name or "cases" in name for name in names)
    assert all(str(bundle.ROOT) not in name for name in names)


def test_bundle_revision_follows_the_sources(bundle_path, tmp_path):
    assert Guard(bundle_path).revision == bundle.revision()
    copy = tmp_path / "policies"
    shutil.copytree(bundle.SOURCES, copy)
    assert bundle.revision(copy) == bundle.revision()
    (copy / "tests" / "agents_test.rego").write_text("package x")
    assert bundle.revision(copy) == bundle.revision()
    (copy / "config" / "data.json").write_text("{}")
    assert bundle.revision(copy) != bundle.revision()


def test_missing_decision_is_refused_at_load(bundle_path):
    with pytest.raises(PolicyError, match="ace/agents/chess/pre"):
        PolicyBundle(bundle_path, ["ace/agents/chess/pre"])


def test_unsupported_function_is_refused_at_load(tmp_path):
    if not shutil.which("opa"):
        pytest.skip("OPA is not installed")
    (tmp_path / "x.rego").write_text('package x\n\ny := sprintf("%s", [input.z])\n')
    command = ["opa", "build", "-t", "wasm", "-e", "x/y", "--revision", "1", "x.rego"]
    subprocess.run(command, cwd=tmp_path, check=True)
    with pytest.raises(PolicyError, match="sprintf"):
        PolicyBundle(tmp_path / "bundle.tar.gz", ["x/y"])


def test_runaway_policy_is_stopped(bundle_path, policies):
    strict = PolicyBundle(bundle_path, [])
    strict._fuel = 1000
    agent, case, request = EVERY[0]
    with pytest.raises(PolicyError):
        strict.decide(f"ace/agents/{agent}/pre", request)
    strict._fuel = 50_000_000
    strict._start()
    assert strict.decide(f"ace/agents/{agent}/pre", request)["allow"] is True


def test_many_decisions_do_not_use_up_memory(policies):
    agent, _, request = EVERY[0]
    policies.decide(f"ace/agents/{agent}/pre", request)
    before = policies._memory.size(policies._store)
    for _ in range(3000):
        policies.decide(f"ace/agents/{agent}/pre", request)
    assert policies._memory.size(policies._store) == before


# The guard: no clear yes means no


def test_no_bundle_blocks_every_agent_without_a_call(no_engine, tmp_path):
    model = FakeModel()
    results = analyze(model, Cache(None), Guard(tmp_path / "none.tar.gz"))
    assert model.asked == []
    assert {name: r.denied for name, r in results.items()} == {
        a: [NO_BUNDLE] for group in CORE for a in GROUPS[group]
    }


def test_damaged_bundle_blocks(tmp_path):
    path = tmp_path / "bundle.tar.gz"
    path.write_bytes(b"not a bundle")
    assert Guard(path).revision is None
    with tarfile.open(path, "w:gz") as made:
        for name, data in {
            ".manifest": b'{"revision": "1"}',
            "data.json": b"{}",
            "policy.wasm": b"x",
        }.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            made.addfile(info, io.BytesIO(data))
    assert Guard(path).revision is None


@pytest.mark.parametrize(
    "answer",
    [None, {}, True, {"allow": "true"}, {"allow": 1, "reasons": []}, PolicyError("broken")],
)
def test_odd_answers_are_a_no(guard, monkeypatch, answer):
    def decide(*_):
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(guard._policies, "decide", decide)
    decision = guard.before("time", settings().connection(), build(chess.Board())["time"])
    assert (decision.allow, decision.reasons) == (False, [NO_DECISION])


# What Python tells the policies


def section(**changes) -> Section:
    return Section.model_validate(SECTION | changes)


SCHOLAR = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 4")


@pytest.mark.parametrize(
    ("line", "legal", "check", "capture"),
    [
        (["Qxf7#"], True, True, True),
        (["Bxf7+", "Ke7"], True, True, True),
        (["a4", "g6"], True, False, False),
        (["g6"], False, False, False),
        (["a4", "a4"], False, False, False),
        (["Qxf7#", "Kxf7"], False, True, True),
        (["--"], False, False, False),
        (["nonsense"], False, False, False),
    ],
)
def test_lines_are_replayed(line, legal, check, capture):
    found = describe(SCHOLAR, {}, section(lines=[line]))["lines"][0]
    assert (found["legal"], found["starts_with_check"], found["starts_with_capture"]) == (
        legal,
        check,
        capture,
    )


@pytest.mark.parametrize(
    ("text", "unknown"),
    [
        ("Play Qxf7# at once.", []),
        ("After Bxf7+ the king moves.", []),
        ("Black may answer 4...g6, then Qf3.", []),
        ("The Nc6 guards e5.", []),
        ("Try Rh4, or exd5, or O-O-O.", ["Rh4", "exd5", "O-O-O"]),
        ("Then O\u2011O\u2011O is next.", ["O-O-O"]),
        ("The queen on h5 eyes f7.", []),
        ("Black threatens Nd4.", ["Nd4"]),
    ],
)
def test_moves_in_prose_are_found(text, unknown):
    facts = build(SCHOLAR)
    found = describe(SCHOLAR, facts, section(summary=text))["moves"]
    assert [move["text"] for move in found if not move["known"]] == unknown


def test_moves_stated_by_a_fact_are_known():
    facts = build(chess.Board("6k1/5ppp/8/1N6/8/8/5PPP/r3R1K1 w - - 0 30"))
    text = "Black threatens Rxe1#."
    board = chess.Board("6k1/5ppp/8/1N6/8/8/5PPP/r3R1K1 w - - 0 30")
    assert describe(board, facts, section(summary=text))["moves"][0]["known"]


# Through the graph


def test_illegal_line_is_blocked_with_a_reason_and_the_rest_shown(no_engine, guard):
    cache = Cache(None)
    reply = {a: SECTION for a in GROUPS["tps"]}
    reply["plans"] = SECTION | {"lines": [["e4", "Ke2"]]}
    model = FakeModel({"tps": json.dumps(reply)})
    results = analyze(model, cache, guard)
    assert results["plans"].section is None
    assert results["plans"].denied == ["It cites a line that cannot be played here: e4 Ke2."]
    assert results["tactics"].section and results["strategies"].section
    analyze(model, cache, guard)
    assert len(model.asked) == 3, "a denial should be remembered, not paid for again"


def test_agent_denied_before_the_call_is_left_out(no_engine, guard, monkeypatch):
    decide = guard._policies.decide

    def without_time(entrypoint, request):
        if entrypoint == "ace/agents/time/pre":
            return {"allow": False, "reasons": ["Not today."]}
        return decide(entrypoint, request)

    monkeypatch.setattr(guard._policies, "decide", without_time)
    reply = json.dumps({a: SECTION for a in ("material", "position")})
    model = FakeModel({"mpt": reply})
    results = analyze(model, Cache(None), guard)
    assert results["time"].denied == ["Not today."]
    assert results["material"].section
    _, system, user = next(call for call in model.asked if call[0] == "mpt")
    assert 'Topic "time"' not in system and "time.1" not in user


def test_fast_group_is_shown_before_a_slow_one(no_engine, guard):
    import asyncio

    from ace.engine import Engine
    from ace.graph.analysis import Analysis

    released = asyncio.Event()

    class Slow(FakeModel):
        async def reply(self, system, user, name, schema):
            if name != "cca":
                await released.wait()
            return await super().reply(system, user, name, schema)

    async def work():
        cache, model = Cache(None), Slow()
        analysis = Analysis(Engine(cache), cache, guard, lambda _: model)
        async for results in analysis.run(chess.Board(), [], settings().connection()):
            if not released.is_set():
                assert set(results) == set(GROUPS["cca"])
                released.set()
        return len(model.asked)

    assert asyncio.run(asyncio.wait_for(work(), 10)) == 3
