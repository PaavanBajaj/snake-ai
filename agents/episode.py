from time import perf_counter

from .astar_agent import AStarAgent


def play_episode(env, agent, seed, max_steps, *, learn=False):
    if max_steps < 1:
        raise ValueError("max_steps must be positive")
    observation, _ = env.reset(seed=seed, options={"max_steps": max_steps})
    agent.reset()
    initial_length = len(env.unwrapped.state.body)
    total_reward = 0.0
    decision_seconds = 0.0
    started = perf_counter()
    for step in range(1, max_steps + 1):
        state = env.unwrapped.state if isinstance(agent, AStarAgent) else observation
        before = perf_counter()
        action = agent.get_action(state)
        decision_seconds += perf_counter() - before
        next_observation, reward, terminated, truncated, info = env.step(action)
        if learn:
            # Time limits cut off sampling. The last live board still has a future value.
            agent.learn(observation, action, reward, next_observation, terminated)
        total_reward += reward
        observation = next_observation
        if terminated or truncated:
            break
    return {
        "seed": seed,
        "score": len(env.unwrapped.state.body) - initial_length,
        "steps": step,
        "total_reward": total_reward,
        "end_reason": info["end_reason"] or "step_limit",
        "survival_seconds": perf_counter() - started,
        "decision_seconds": decision_seconds,
    }
