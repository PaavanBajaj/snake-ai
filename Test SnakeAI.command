#!/bin/zsh
# Run the club demo from this checkout, including when opened from Finder.
set -u
cd "${0:A:h}" || exit 1
py="${VIRTUAL_ENV:-$PWD/.venv}/bin/python"
if [[ ! -x "$py" ]]; then
    py=python3
fi
run_root="$PWD/results/demo-runs"
export PYGAME_HIDE_SUPPORT_PROMPT=1

new_run() {
    mkdir -p "$run_root" && mktemp -d "$run_root/$1-XXXXXX"
}

watch_agent() (
    local run
    run=$(new_run "$1") || return 1
    "$py" - "$1" "$PWD" "$run/episodes.csv" <<'PY'
import sys
from pathlib import Path
from agents import make_agent
from environment import SnakeEnv
from visualization import EpisodeMonitor

name, repo, csv_path = sys.argv[1:]
models = {"dqn": "dqn/agent.pt", "qlearning": "qlearning/agent.json"}
checkpoint = Path(repo) / "checkpoints/club" / models[name] if name in models else None
agent = make_agent(name, checkpoint=checkpoint, seed=15)
print(f"Running {name}. The dashboard will show game 20 and its score history.", flush=True)
with EpisodeMonitor(SnakeEnv(), csv_path, watch_every=20, hold_on_loss=True) as game:
    for seed in range(15, 35):
        game.reset(seed=seed)
        agent.reset()
        while True:
            action = agent.get_action(game.unwrapped.state)
            _, _, terminated, truncated, _ = game.step(action)
            if terminated or truncated:
                break
print(f"Scores saved to {csv_path}")
PY
)

run_choice() {
    case "$1" in
        1) "$py" -m visualization.keyboard --speed 5 --seed 15 --hold-on-loss ;;
        2) watch_agent random ;;
        3) watch_agent astar ;;
        4) watch_agent qlearning ;;
        5) watch_agent dqn ;;
        6) (
            local run
            run=$(new_run benchmark) || return 1
            "$py" main.py --benchmark --episodes 100 --json --output "$run" \
                --q-checkpoint checkpoints/club/qlearning/agent.json \
                --dqn-checkpoint checkpoints/club/dqn/agent.pt &&
                print "Benchmark CSV and JSON saved to $run"
            ) ;;
        7) "$py" -m pytest -q ;;
        8) (
            local run
            run=$(new_run training) || return 1
            "$py" -m training.train_q --episodes 20 --run-dir "$run/qlearning" &&
            "$py" -m training.train_dqn --episodes 20 --run-dir "$run/dqn" &&
                print "Short-run checkpoints and training logs saved to $run"
            ) ;;
        *) print -u2 "Choose a number from 1 to 8."; return 2 ;;
    esac
}

if (( $# )); then
    run_choice "$1"
    exit $?
fi
while true; do
    print
    print "SnakeAI"
    print "  1  Play Snake yourself (arrows or WASD, Space pauses, Esc exits)"
    print "  2  Watch the random agent"
    print "  3  Watch A*"
    print "  4  Watch trained Q-learning"
    print "  5  Watch the trained DQN"
    print "  6  Benchmark all four agents"
    print "  7  Run the automated tests"
    print "  8  Train both learners for 20 episodes"
    print "  q  Quit"
    read -r 'choice?Choose an option: ' || exit 0
    [[ "$choice" == [qQ] ]] && exit 0
    run_choice "$choice"
done
