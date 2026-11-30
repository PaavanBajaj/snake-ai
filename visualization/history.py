"""Completed episode scores shared by the live and saved charts."""

import csv
from os import PathLike

WINDOW = 20


class ScoreHistory:
    """Keep apples and their trailing mean at the episode numbers recorded in the CSV."""

    def __init__(self) -> None:
        self.scores: list[tuple[int, int]] = []
        self.means: list[tuple[int, float]] = []

    def add(self, episode: int, apples: int) -> None:
        """Add one completion. Abandoned episodes have no score or weight in the mean."""
        self.scores.append((episode, apples))
        if len(self.scores) >= WINDOW:
            # The first mean belongs to the 20th completion, including its own apples.
            total = sum(score for _, score in self.scores[-WINDOW:])
            self.means.append((episode, total / WINDOW))

    @classmethod
    def from_csv(cls, path: str | PathLike[str], *, agent: str | None = None) -> "ScoreHistory":
        """Read a monitor or trainer log, or one agent's episodes from a benchmark."""
        history = cls()
        with open(path, newline="", encoding="utf-8") as source:
            rows = csv.DictReader(source)
            columns = rows.fieldnames or []
            score = "apples" if "apples" in columns else "score"
            if "episode" not in columns or score not in columns:
                raise ValueError("Expected an episode CSV with episode and apples or score columns")
            if agent is not None and "agent" not in columns:
                raise ValueError("--agent selects a policy from a benchmark episode CSV")
            agents_seen: set[str] = set()
            for row in rows:
                if "agent" in row:
                    agents_seen.add(row["agent"])
                    if agent is not None and row["agent"] != agent:
                        continue
                history.add(int(row["episode"]), int(row[score]))
            if agent is None and len(agents_seen) > 1:
                raise ValueError("Choose one policy with --agent: " + ", ".join(sorted(agents_seen)))
            if agent is not None and agent not in agents_seen:
                raise ValueError(f"No episodes for {agent!r} in this benchmark")
        return history
