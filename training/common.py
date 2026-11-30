import argparse
import signal
from collections import deque
from dataclasses import asdict, fields
from pathlib import Path
from statistics import fmean
from time import perf_counter

from filelock import FileLock

from agents import make_agent
from agents.config import (
    AVERAGE_WINDOW,
    CHECKPOINTS,
    EPISODES,
    SAVE_EVERY,
    SEED,
    DQNConfig,
    GameConfig,
    QConfig,
    checkpoint_name,
)
from agents.episode import play_episode
from agents.files import write_csv
from environment import SnakeEnv


def parser_for(kind):
    parser = argparse.ArgumentParser(description=f"Train {kind} on SnakeEnv")
    parser.add_argument("--episodes", type=int, default=EPISODES, help="total completed episodes")
    parser.add_argument("--run-dir", type=Path, default=CHECKPOINTS / kind)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--save-every", type=int, default=SAVE_EVERY)
    parser.add_argument("--watch-every", type=int, metavar="N", help="show every Nth training episode in Pygame")
    parser.add_argument("--seed", type=int)
    if kind == "dqn":
        parser.add_argument("--device", choices=("cpu", "mps", "cuda", "auto"), default="cpu")
    config_type = DQNConfig if kind == "dqn" else QConfig
    for field in (*fields(GameConfig), *fields(config_type)):
        parser.add_argument(
            "--" + field.name.replace("_", "-"), type=field.type, help=f"default: {field.default}"
        )
    return parser


def settings(cls, args, saved):
    values = asdict(cls()) if saved is None else saved
    for name in values:
        value = getattr(args, name)
        if value is not None:
            if saved is not None and value != saved[name]:
                raise ValueError(f"Cannot change {name} in a resumed run")
            values[name] = value
    return cls(**values)


def train(kind, argv=None):
    args = parser_for(kind).parse_args(argv)
    if args.episodes < 1 or args.save_every < 1:
        raise ValueError("episodes and save-every must be positive")
    if args.watch_every is not None and args.watch_every < 1:
        raise ValueError("watch-every must be positive")
    args.run_dir.mkdir(parents=True, exist_ok=True)
    with FileLock(args.run_dir / ".snake-run.lock", timeout=0):
        return train_run(kind, args)


def train_run(kind, args):
    device = getattr(args, "device", "cpu")
    if kind == "dqn":
        import torch

        torch.set_num_threads(1)
    checkpoint = args.run_dir / checkpoint_name(kind)
    log = args.run_dir / "training.csv"
    config_type = DQNConfig if kind == "dqn" else QConfig
    if args.resume:
        agent = make_agent(kind, checkpoint=checkpoint, training=True, device=device)
        run = agent.run
        game = settings(GameConfig, args, run["game"])
        settings(config_type, args, asdict(agent.config))
        if args.seed is not None and args.seed != run["seed"]:
            raise ValueError("Use the original seed to resume")
    else:
        if checkpoint.exists() or log.exists():
            raise FileExistsError(f"Use --resume or choose a fresh --run-dir: {args.run_dir}")
        game = settings(GameConfig, args, None)
        config = settings(config_type, args, None)
        seed = SEED if args.seed is None else args.seed
        agent = make_agent(kind, seed=seed, config=config, training=True, device=device)
        run = {"game": asdict(game), "seed": seed, "history": [], "training_seconds": 0.0}
        agent.run = run

    history = run["history"]
    if args.episodes < len(history):
        raise ValueError("episodes must be at least the completed episode count")
    recent = deque((row["score"] for row in history[-AVERAGE_WINDOW:]), maxlen=AVERAGE_WINDOW)
    best = history[-1]["best_score"] if history else 0
    env = SnakeEnv(game.width, game.height)
    if args.watch_every is not None:
        from visualization import EpisodeMonitor

        # The trainer already owns training.csv. Seed the viewer with completed
        # scores so resuming keeps the chart and watch interval on the same episode.
        env = EpisodeMonitor(
            env,
            watch_every=args.watch_every,
            previous_scores=((row["episode"], row["score"]) for row in history),
        )
    interrupted = False

    def stop_after_episode(signum, frame):
        nonlocal interrupted
        interrupted = True

    previous_handler = signal.signal(signal.SIGINT, stop_after_episode)
    try:
        if history:
            write_csv(log, history)
        for episode in range(len(history) + 1, args.episodes + 1):
            before = perf_counter()
            epsilon = agent.epsilon
            result = play_episode(env, agent, run["seed"] + episode - 1, game.max_steps, learn=True)
            agent.end_episode()
            run["training_seconds"] += perf_counter() - before
            score = result["score"]
            best = max(best, score)
            recent.append(score)
            row = {k: result[k] for k in ("seed", "score", "total_reward", "steps", "end_reason")}
            history.append(
                {
                    "episode": episode,
                    **row,
                    "moving_avg_score": fmean(recent),
                    "best_score": best,
                    "epsilon": epsilon,
                    "training_seconds": run["training_seconds"],
                }
            )
            if interrupted or episode == args.episodes:
                break
            if episode % args.save_every == 0:
                agent.save(checkpoint)
                write_csv(log, history)
                print(
                    f"{kind} episode {episode}: mean {fmean(recent):.2f}, best {best}", flush=True
                )
        if history:
            agent.save(checkpoint)
            write_csv(log, history)
            print(f"{kind}: saved {len(history)} episodes to {checkpoint}", flush=True)
    finally:
        signal.signal(signal.SIGINT, previous_handler)
        env.close()
    return checkpoint
