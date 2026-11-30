from collections import deque
from dataclasses import replace
from heapq import heappop, heappush
from itertools import count

from environment import SnakeState

from .base_agent import BaseAgent


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def successors(state):
    for action, heading in enumerate(state.relative_headings()):
        cell, collision = state.attempt(heading)
        if collision is None:
            body = state.body if cell == state.food else state.body[:-1]
            yield action, replace(state, heading=heading, body=(cell,) + body)


def reachable_space(state):
    head = state.body[0]
    seen = set(state.body[1:])
    seen.add(head)
    pending = [head]
    size = 0
    while pending:
        x, y = pending.pop()
        size += 1
        for cell in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= cell[0] < state.width and 0 <= cell[1] < state.height and cell not in seen:
                seen.add(cell)
                pending.append(cell)
    return size


class AStarAgent(BaseAgent):
    def __init__(self, max_expansions=600):
        if max_expansions < 1:
            raise ValueError("max_expansions must be positive")
        self.max_expansions = max_expansions
        self.reset()

    def reset(self):
        self.path = deque()
        self.expected = None
        self.recent = deque(maxlen=32)
        self.last_food = None

    def find_path(self, state):
        """Return future head cells. Each search node tracks the ordered moving body."""
        if state.food is None:
            return []
        serial = count()
        h = distance(state.body[0], state.food)
        queue = [(h, h, next(serial), 0, state)]
        costs = {state: 0}
        parent = {}
        expanded = 0
        while queue:
            _, _, _, cost, node = heappop(queue)
            if cost != costs[node]:
                continue
            if node.body[0] == state.food:
                path = []
                while node != state:
                    path.append(node.body[0])
                    node = parent[node]
                return path[::-1]
            if expanded >= self.max_expansions:
                break
            expanded += 1
            for _, child in successors(node):
                new_cost = cost + 1
                if new_cost < costs.get(child, float("inf")):
                    costs[child] = new_cost
                    parent[child] = node
                    h = distance(child.body[0], state.food)
                    heappush(queue, (new_cost + h, h, next(serial), new_cost, child))
        return []

    def get_action(self, state):
        if not isinstance(state, SnakeState):
            raise TypeError("A* needs env.state, the full board snapshot")
        if self.last_food != state.food:
            self.recent.clear()
        self.last_food = state.food
        self.recent.append(state.body[0])
        moves = list(successors(state))
        if not moves or state.food is None:
            return 0
        if self.expected != state or not self.path:
            self.path = deque(self.find_path(state))
        if self.path:
            cell = self.path.popleft()
            for action, child in moves:
                if child.body[0] == cell:
                    self.expected = child
                    return action

        def rank(move):
            head = move[1].body[0]
            return reachable_space(move[1]), -self.recent.count(head), -distance(head, state.food)

        self.expected = None
        return max(moves, key=rank)[0]
