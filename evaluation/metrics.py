from statistics import fmean, median, pstdev


def summarize(rows, runtime):
    scores = [row["score"] for row in rows]
    steps = [row["steps"] for row in rows]
    return {
        "episodes": len(rows),
        "mean_score": fmean(scores),
        "median_score": median(scores),
        "highest_score": max(scores),
        "score_std": pstdev(scores),
        "mean_survival_seconds": fmean(row["survival_seconds"] for row in rows),
        "mean_steps": fmean(steps),
        "mean_decision_us": 1e6 * sum(row["decision_seconds"] for row in rows) / sum(steps),
        "evaluation_seconds": runtime,
    }
