"""Mapa em grade: ruas, prédios com paredes e uma porta cada, linha de visão e rotas."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

WIDTH, HEIGHT = 48, 32
BUILDING_W, BUILDING_H = 8, 6

# (nome, tipo). As 6 casas são residências; os outros são locais de trabalho.
BUILDING_SPECS = [
    ("Casa Azul", "casa"), ("Casa Verde", "casa"), ("Padaria São Jorge", "trabalho"),
    ("Mercado Central", "trabalho"), ("Casa Amarela", "casa"), ("Escola Municipal", "trabalho"),
    ("Clínica Bem-Estar", "trabalho"), ("Casa Branca", "casa"), ("Igreja Matriz", "trabalho"),
    ("Casa Rosa", "casa"), ("Prefeitura", "trabalho"), ("Casa Cinza", "casa"),
]

NEIGHBORS8 = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
DIR_VEC = {"N": (0, -1), "S": (0, 1), "L": (1, 0), "O": (-1, 0),
           "NE": (1, -1), "NO": (-1, -1), "SE": (1, 1), "SO": (-1, 1)}


@dataclass
class Building:
    bid: str
    name: str
    kind: str
    x0: int
    y0: int
    door: tuple[int, int]
    locked: bool = False
    broken: bool = False
    door_hp: int = 0
    barricades: int = 0
    key_holders: set[str] = field(default_factory=set)

    def interior(self) -> list[tuple[int, int]]:
        return [(x, y) for y in range(self.y0 + 1, self.y0 + BUILDING_H - 1)
                for x in range(self.x0 + 1, self.x0 + BUILDING_W - 1)]

    def contains(self, pos: tuple[int, int]) -> bool:
        x, y = pos
        return self.x0 < x < self.x0 + BUILDING_W - 1 and self.y0 < y < self.y0 + BUILDING_H - 1

    def inside_door(self) -> tuple[int, int]:
        return (self.door[0], self.door[1] - 1)

    def outside_door(self) -> tuple[int, int]:
        return (self.door[0], self.door[1] + 1)

    def door_closed(self) -> bool:
        return (self.locked or self.barricades > 0) and not self.broken


class World:
    def __init__(self) -> None:
        self.walls: set[tuple[int, int]] = set()
        self.buildings: dict[str, Building] = {}
        self.door_at: dict[tuple[int, int], str] = {}
        for i, (name, kind) in enumerate(BUILDING_SPECS):
            col, row = i % 4, i // 4
            x0, y0 = 2 + col * 11, 2 + row * 10
            door = (x0 + BUILDING_W // 2, y0 + BUILDING_H - 1)
            b = Building(bid=f"b{i:02d}", name=name, kind=kind, x0=x0, y0=y0, door=door)
            self.buildings[b.bid] = b
            self.door_at[door] = b.bid
            for x in range(x0, x0 + BUILDING_W):
                for y in range(y0, y0 + BUILDING_H):
                    edge = x in (x0, x0 + BUILDING_W - 1) or y in (y0, y0 + BUILDING_H - 1)
                    if edge and (x, y) != door:
                        self.walls.add((x, y))

    # --- geometria -------------------------------------------------------
    @staticmethod
    def in_bounds(p: tuple[int, int]) -> bool:
        return 0 <= p[0] < WIDTH and 0 <= p[1] < HEIGHT

    def passable(self, p: tuple[int, int]) -> bool:
        if not self.in_bounds(p) or p in self.walls:
            return False
        bid = self.door_at.get(p)
        if bid is not None and self.buildings[bid].door_closed():
            return False
        return True

    def building_of(self, p: tuple[int, int]) -> Building | None:
        for b in self.buildings.values():
            if b.contains(p):
                return b
        return None

    def place_name(self, p: tuple[int, int]) -> str:
        b = self.building_of(p)
        if b:
            return b.name
        if p in self.door_at:
            return f"porta da {self.buildings[self.door_at[p]].name}"
        near = min(self.buildings.values(), key=lambda b: abs(b.door[0] - p[0]) + abs(b.door[1] - p[1]))
        return f"rua, perto da {near.name}"

    def blocks_sight(self, p: tuple[int, int]) -> bool:
        if p in self.walls:
            return True
        bid = self.door_at.get(p)
        return bid is not None and self.buildings[bid].door_closed()

    def line_of_sight(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        """Bresenham: paredes e portas fechadas bloqueiam (exceto as pontas)."""
        x0, y0 = a
        x1, y1 = b
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while (x0, y0) != (x1, y1):
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
            if (x0, y0) != (x1, y1) and self.blocks_sight((x0, y0)):
                return False
        return True

    @staticmethod
    def dist(a: tuple[int, int], b: tuple[int, int]) -> int:
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def adjacent_open(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        """Vizinhos de 8 sem parede entre eles (diagonal não corta quina)."""
        if self.dist(a, b) != 1:
            return False
        if a[0] != b[0] and a[1] != b[1]:
            if not self.passable((a[0], b[1])) and not self.passable((b[0], a[1])):
                return False
        return self.passable(b) or b in self.door_at

    def next_step(self, start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int] | None:
        """BFS determinístico; devolve o próximo passo ou None se não houver rota."""
        if start == goal:
            return start
        prev: dict[tuple[int, int], tuple[int, int]] = {start: start}
        q = deque([start])
        while q:
            cur = q.popleft()
            if cur == goal:
                break
            for dx, dy in NEIGHBORS8:
                nxt = (cur[0] + dx, cur[1] + dy)
                if nxt in prev or not self.passable(nxt):
                    continue
                if dx and dy and not (self.passable((cur[0] + dx, cur[1])) and self.passable((cur[0], cur[1] + dy))):
                    continue
                prev[nxt] = cur
                q.append(nxt)
        if goal not in prev:
            return None
        step = goal
        while prev[step] != start:
            step = prev[step]
        return step

    def step_away(self, start: tuple[int, int], threat: tuple[int, int]) -> tuple[int, int]:
        best, best_d = start, self.dist(start, threat)
        for dx, dy in NEIGHBORS8:
            nxt = (start[0] + dx, start[1] + dy)
            if self.passable(nxt) and self.dist(nxt, threat) > best_d:
                best, best_d = nxt, self.dist(nxt, threat)
        return best

    def street_cells(self) -> list[tuple[int, int]]:
        return [(x, y) for y in range(HEIGHT) for x in range(WIDTH)
                if self.passable((x, y)) and self.building_of((x, y)) is None and (x, y) not in self.door_at]
