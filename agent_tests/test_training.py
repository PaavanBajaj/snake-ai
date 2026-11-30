import csv
import json
import signal
from dataclasses import asdict

import numpy as np
import pytest
import torch

from agents import make_agent
from agents.config import GameConfig
from agents.episode import play_episode
from environment import SnakeEnv
from evaluation.benchmark import main as benchmark
from evaluation.metrics import summarize
from training import common


@pytest.mark.parametrize("kind", ["qlearning", "dqn"])
def test_resuming_matches_uninterrupted_training(tmp_path, kind):
    args = ["--seed", "7", "--width", "5", "--height", "4", "--max-steps", "12"]
    if kind == "dqn":
        args += ["--batch-size", "2", "--capacity", "12", "--hidden-size", "8"]
    full = common.train(kind, ["--run-dir", str(tmp_path / "full"), "--episodes", "8", *args])
    split = tmp_path / "split"
    common.train(kind, ["--run-dir", str(split), "--episodes", "3", *args])
    path = common.train(kind, ["--run-dir", str(split), "--resume", "--episodes", "8"])
    a, b = [make_agent(kind, checkpoint=p, training=True) for p in (full, path)]
    assert a.updates == b.updates > 0 and a.epsilon == b.epsilon < 1
    assert b.run["game"] == asdict(GameConfig(5, 4, 12))
    for x, y in zip(a.run["history"], b.run["history"]):
        assert {k: v for k, v in x.items() if k != "training_seconds"} == {
            k: v for k, v in y.items() if k != "training_seconds"
        }
    if kind == "qlearning":
        np.testing.assert_array_equal(a.table, b.table)
    else:
        for x, y in zip(a.online.parameters(), b.online.parameters()):
            torch.testing.assert_close(x, y, rtol=0, atol=0)
    with (split / "training.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert [int(row["episode"]) for row in rows] == list(range(1, 9))
    assert int(rows[-1]["best_score"]) == max(int(row["score"]) for row in rows)
    with pytest.raises(FileExistsError):
        common.train(kind, ["--run-dir", str(split)])
    with pytest.raises(ValueError, match="width"):
        common.train(kind, ["--run-dir", str(split), "--resume", "--width", "8"])


def test_interrupt_saves_complete_episode(monkeypatch, tmp_path):
    original = common.play_episode

    def interrupt(*args, **kwargs):
        signal.raise_signal(signal.SIGINT)
        return original(*args, **kwargs)

    monkeypatch.setattr(common, "play_episode", interrupt)
    path = common.train("qlearning", ["--run-dir", str(tmp_path), "--episodes", "9"])
    assert len(make_agent("qlearning", checkpoint=path).run["history"]) == 1


def test_time_limit_bootstraps_the_live_board():
    class Collector:
        def reset(self):
            self.terminals = []

        def get_action(self, state):
            return 0

        def learn(self, state, action, reward, next_state, done):
            self.terminals.append(done)

    agent = Collector()
    row = play_episode(SnakeEnv(), agent, 123, 1, learn=True)
    assert row["end_reason"] == "step_limit" and agent.terminals == [False]
    row = play_episode(SnakeEnv(max_moves_without_food=1), agent, 123, 2, learn=True)
    assert row["end_reason"] == "no_food" and agent.terminals == [False]


def test_benchmark_csv_json_and_seed_pairing(tmp_path):
    q = common.train("qlearning", ["--run-dir", str(tmp_path / "q"), "--episodes", "3"])
    dqn = common.train(
        "dqn",
        [
            "--run-dir",
            str(tmp_path / "dqn"),
            "--episodes",
            "3",
            "--batch-size",
            "2",
            "--capacity",
            "6",
            "--hidden-size",
            "8",
        ],
    )
    output = tmp_path / "results"
    args = [
        "--episodes",
        "3",
        "--width",
        "4",
        "--height",
        "3",
        "--seed",
        "1000",
        "--max-steps",
        "18",
        "--output",
        str(output),
        "--json",
    ]
    benchmark([*args, "--q-checkpoint", str(q), "--dqn-checkpoint", str(dqn)])
    with (output / "episodes.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (output / "summary.csv").open() as f:
        summary_csv = list(csv.DictReader(f))
    summary = json.loads((output / "summary.json").read_text())
    assert len(rows) == 12 and len(summary) == len(summary_csv) == 4
    for item in summary:
        group = [r for r in rows if r["agent"] == item["agent"]]
        assert [int(r["seed"]) for r in group] == [1000, 1001, 1002]
        assert item["mean_score"] == pytest.approx(np.mean([int(r["score"]) for r in group]))
        assert item["mean_decision_us"] >= 0 and item["evaluation_seconds"] > 0
        learned = item["agent"] in ("qlearning", "dqn")
        assert item["status"] == ("trained" if learned else "baseline")
        assert (item["training_seconds"] is not None) == learned
    benchmark(["--benchmark", *args, "--untrained"], launcher=True)
    summary = json.loads((output / "summary.json").read_text())
    assert {r["status"] for r in summary} == {"baseline", "untrained"}


def test_known_metrics():
    rows = [
        {"steps": 1, "score": 0, "survival_seconds": 0.1, "decision_seconds": 0.01},
        {"steps": 3, "score": 2, "survival_seconds": 0.5, "decision_seconds": 0.03},
    ]
    assert summarize(rows, 1) == {
        "episodes": 2,
        "mean_score": 1,
        "median_score": 1,
        "highest_score": 2,
        "score_std": 1,
        "mean_survival_seconds": 0.3,
        "mean_steps": 2,
        "mean_decision_us": 10000,
        "evaluation_seconds": 1,
    }


@pytest.mark.parametrize("name", ["random", "astar", "qlearning", "dqn"])
def test_monitor_and_policy_agree_on_score_and_steps(tmp_path, name):
    from visualization import EpisodeMonitor

    log = tmp_path / "viewer.csv"
    agent = make_agent(name, seed=15)
    with EpisodeMonitor(SnakeEnv(4, 2), log) as monitor:
        result = play_episode(monitor, agent, seed=15, max_steps=500)
    with log.open() as stream:
        (row,) = csv.DictReader(stream)
    assert int(row["apples"]) == result["score"]
    assert int(row["moves"]) == result["steps"]
    assert float(row["episode_return"]) == result["total_reward"]
    assert row["end_reason"] == result["end_reason"]
