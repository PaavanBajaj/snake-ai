import argparse
import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from agents import make_agent
from agents.config import (
    CHECKPOINTS,
    EVAL_EPISODES,
    EVAL_SEED,
    RESULTS,
    GameConfig,
    checkpoint_name,
)
from agents.episode import play_episode
from agents.files import atomic_output, write_csv
from environment import SnakeEnv

from .metrics import summarize

NAMES = ("random", "astar", "qlearning", "dqn")


def resolve_checkpoint(kind, explicit, untrained):
    if kind not in ("qlearning", "dqn") or untrained:
        return None
    if explicit is not None:
        if not explicit.is_file():
            raise FileNotFoundError(explicit)
        return explicit
    for root in (CHECKPOINTS, CHECKPOINTS / "club"):
        path = root / kind / checkpoint_name(kind)
        if path.is_file():
            return path
    return None


def evaluate(names, *, episodes, seed, game, checkpoints, device="cpu", untrained=False):
    if episodes < 1 or seed < 0:
        raise ValueError("Use a positive episode count and a nonnegative seed")
    summaries, details = [], []
    for name in names:
        path = resolve_checkpoint(name, checkpoints.get(name), untrained)
        agent = make_agent(name, seed=seed, checkpoint=path, device=device)
        stats = agent.stats()
        status = "baseline"
        if name in ("qlearning", "dqn"):
            status = "trained" if stats["updates"] else "untrained"
        metadata = {
            "agent": name,
            "status": status,
            "checkpoint": str(path) if path else "",
            **asdict(game),
        }
        rows = []
        env = SnakeEnv(game.width, game.height)
        start = perf_counter()
        try:
            for episode in range(episodes):
                episode_seed = seed + episode
                if name == "random":
                    # A single game with this seed reproduces its benchmark row.
                    agent = make_agent(name, seed=episode_seed)
                row = play_episode(env, agent, episode_seed, game.max_steps)
                rows.append({**metadata, "episode": episode + 1, **row})
        finally:
            env.close()
        runtime = perf_counter() - start
        summaries.append(
            {
                **metadata,
                "first_seed": seed,
                "last_seed": seed + episodes - 1,
                "training_seconds": stats.get("training_seconds"),
                **summarize(rows, runtime),
            }
        )
        details.extend(rows)
    return summaries, details


def main(argv=None, *, launcher=False):
    defaults = GameConfig()
    parser = argparse.ArgumentParser(
        description="Run headless Snake agents or benchmark them on shared seeds"
    )
    if launcher:
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--agent", choices=NAMES)
        group.add_argument("--benchmark", action="store_true")
    parser.add_argument("--episodes", type=int)
    parser.add_argument("--seed", type=int, default=EVAL_SEED, help="first evaluation seed")
    parser.add_argument("--width", type=int, default=defaults.width)
    parser.add_argument("--height", type=int, default=defaults.height)
    parser.add_argument("--max-steps", type=int, default=defaults.max_steps)
    parser.add_argument("--q-checkpoint", type=Path)
    parser.add_argument("--dqn-checkpoint", type=Path)
    parser.add_argument("--untrained", action="store_true", help="use fresh learner weights")
    parser.add_argument("--device", choices=("cpu", "cuda", "mps", "auto"), default="cpu")
    parser.add_argument("--output", type=Path, help="directory for summary.csv and episodes.csv")
    parser.add_argument("--json", action="store_true", help="also write summary.json")
    args = parser.parse_args(argv)
    if args.untrained and (args.q_checkpoint or args.dqn_checkpoint):
        parser.error("Choose --untrained or explicit checkpoints")
    single = getattr(args, "agent", None)
    names = [single] if single else NAMES
    if "dqn" in names:
        import torch

        torch.set_num_threads(1)
    episodes = args.episodes if args.episodes is not None else (1 if single else EVAL_EPISODES)
    summary, rows = evaluate(
        names,
        episodes=episodes,
        seed=args.seed,
        game=GameConfig(args.width, args.height, args.max_steps),
        checkpoints={"qlearning": args.q_checkpoint, "dqn": args.dqn_checkpoint},
        device=args.device,
        untrained=args.untrained,
    )
    output = args.output
    if output is None and (not single or args.json):
        output = RESULTS / "benchmark"
    if output is not None:
        from filelock import FileLock

        output.mkdir(parents=True, exist_ok=True)
        with FileLock(output / ".snake-run.lock", timeout=0):
            write_csv(output / "episodes.csv", rows)
            write_csv(output / "summary.csv", summary)
            if args.json or (output / "summary.json").is_file():
                with atomic_output(output / "summary.json") as temp:
                    temp.write_text(json.dumps(summary, indent=2) + "\n")
    for row in rows if single else summary:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
