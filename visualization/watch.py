"""Sample actions in a reproducible run and watch every Nth episode."""

import argparse
from pathlib import Path

from environment import SnakeEnv
from .monitor import EpisodeMonitor


def main() -> None:
    """Run the sampled-action handoff with the requested interval and new CSV path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, type=Path, help="new CSV for the run, one row per completed episode")
    parser.add_argument("--episodes", type=int, default=6, help="number of episodes (default 6)")
    parser.add_argument("--watch-every", type=int, default=2, help="watch every Nth episode (default 2)")
    parser.add_argument("--seed", type=int, default=15, help="first episode seed (default 15)")
    args = parser.parse_args()
    if args.episodes < 1 or args.watch_every < 1 or args.seed < 0:
        parser.error("episodes and watch-every must be positive, and seed must be nonnegative")

    with EpisodeMonitor(SnakeEnv(), args.csv, watch_every=args.watch_every) as env:
        for seed in range(args.seed, args.seed + args.episodes):
            env.reset(seed=seed)
            env.action_space.seed(seed)
            while True:
                _, _, terminated, truncated, _ = env.step(env.action_space.sample())
                if terminated or truncated:
                    break
    print(f"Recorded {args.episodes} episodes in {args.csv}")


if __name__ == "__main__":
    main()
