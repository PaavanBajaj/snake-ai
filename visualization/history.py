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
    def from_csv(cls, path: str | PathLike[str]) -> "ScoreHistory":
        """Read the episode number and apple count from every completed row."""
        history = cls()
        with open(path, newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                history.add(int(row["episode"]), int(row["apples"]))
        return history
