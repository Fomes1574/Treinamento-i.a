"""Mapa em grade: ruas, prédios com paredes e uma porta cada, linha de visão e rotas."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

WIDTH, HEIGHT = 48, 32
BUILDING_W, BUILDING_H = 8, 6

# (nome, tipo). As 6 casas são residências; os outros são locais de trabalho.
BUILDING_SPECS = [
    ("Casa Azul", "casa"), ("Casa Verde", "casa"), ("Padaria São Jorge", "trabalho"),
    ("Mercearia Central", "trabalho"), ("Casa Amarela", "casa"), ("Escola Municipal", "trabalho"),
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


@dataclass
class Gate:
    """Portão num muro: fechado, só passa quem tem autorização (key_holders)."""
    gid: str
    name: str
    pos: tuple[int, int]
    locked: bool = True
    broken: bool = False
    door_hp: int = 60
    hp_max: int = 60
    barricades: int = 0
    key_holders: set[str] = field(default_factory=set)

    def door_closed(self) -> bool:
        return self.locked and not self.broken


class World:
    def __init__(self) -> None:
        self.walls: set[tuple[int, int]] = set()
        self.buildings: dict[str, Building] = {}
        self._interior: dict[tuple[int, int], Building] = {}
        self.gates: dict[str, Gate] = {}
        self.gate_at: dict[tuple[int, int], str] = {}
        self.extra_walls: set[tuple[int, int]] = set()      # muros do cenário (para desenhar)
        # estado físico dos muros do cenário: resistência, altura (1 = normal) e buracos
        self.wall_hp: dict[tuple[int, int], float] = {}
        self.wall_max: dict[tuple[int, int], float] = {}
        self.wall_height: dict[tuple[int, int], int] = {}
        self.holes: set[tuple[int, int]] = set()
        # objetos no chão (célula -> {item: quantidade}) e esconderijos ((prédio, dono) -> {item: qtd})
        self.ground: dict[tuple[int, int], dict[str, float]] = {}
        self.stash: dict[tuple[str, str], dict[str, float]] = {}
        self.districts: dict[str, str] = {}                  # bid -> distrito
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
            for cell in b.interior():
                self._interior[cell] = b
        self._route_cache: dict = {}
        self._grid_cache: bytes | None = None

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
        gid = self.gate_at.get(p)
        if gid is not None and self.gates[gid].door_closed():
            return False
        return True

    # --- muros e portões (cenários) --------------------------------------
    def add_wall(self, cells, gates: list[tuple[str, str, tuple[int, int]]] = (), hp: float = 40.0) -> None:
        gate_cells = {g[2] for g in gates}
        for c in cells:
            if c not in gate_cells and self.in_bounds(c):
                self.walls.add(c)
                self.extra_walls.add(c)
                self.wall_hp[c] = self.wall_max[c] = float(hp)
                self.wall_height[c] = 1
        for gid, name, pos in gates:
            self.gates[gid] = Gate(gid, name, pos)
            self.gate_at[pos] = gid
            self.walls.discard(pos)
        self._walls_changed()

    def _walls_changed(self) -> None:
        self._grid_cache = None
        self._route_cache.clear()

    def open_hole(self, c: tuple[int, int]) -> None:
        """O trecho de muro cedeu: vira passagem (continua sendo desenhado como muro quebrado)."""
        self.walls.discard(c)
        self.holes.add(c)
        self.wall_hp[c] = 0.0
        self._walls_changed()

    def close_hole(self, c: tuple[int, int], hp: float) -> None:
        self.holes.discard(c)
        self.walls.add(c)
        self.wall_hp[c] = hp
        self._walls_changed()

    def wall_cells_near(self, p: tuple[int, int], radius: int = 1, holes: bool = False) -> list[tuple[int, int]]:
        """Trechos de muro do cenário (inteiros, ou buracos se holes=True) a até `radius` células."""
        pool = self.holes if holes else (self.extra_walls - self.holes)
        return sorted((c for c in pool if self.dist(p, c) <= radius), key=lambda c: (self.dist(p, c), c))

    def add_ground(self, c: tuple[int, int], item: str, qty: float) -> None:
        if qty <= 0:
            return
        cell = self.ground.setdefault(c, {})
        cell[item] = round(cell.get(item, 0.0) + qty, 4)

    def ground_total(self, item: str) -> float:
        return sum(v.get(item, 0.0) for v in self.ground.values())

    def gate_near(self, p: tuple[int, int]) -> Gate | None:
        for g in self.gates.values():
            if self.dist(p, g.pos) <= 1:
                return g
        return None

    def gates_open_for(self, pid: str) -> tuple[tuple[int, int], ...]:
        return tuple(g.pos for g in self.gates.values() if pid in g.key_holders and g.door_closed())

    def blocking_gate(self, start: tuple[int, int], goal: tuple[int, int]) -> Gate | None:
        """Se abrir algum portão fechado resolveria a rota, devolve esse portão."""
        closed = [g for g in self.gates.values() if g.door_closed()]
        if not closed:
            return None
        if self.next_step(start, goal, tuple(g.pos for g in closed)) is not None:
            return min(closed, key=lambda g: self.dist(start, g.pos))
        return None

    def building_of(self, p: tuple[int, int]) -> Building | None:
        return self._interior.get(p)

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
        if bid is not None and self.buildings[bid].door_closed():
            return True
        gid = self.gate_at.get(p)
        return gid is not None and self.gates[gid].door_closed()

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

    def next_step(self, start: tuple[int, int], goal: tuple[int, int],
                  opened: tuple[tuple[int, int], ...] = ()) -> tuple[int, int] | None:
        """BFS determinístico; devolve o próximo passo ou None se não houver rota.

        Mesma ordem de vizinhos e mesmo resultado da BFS original; mais rápida porque
        (1) recusa de imediato rotas que atravessariam uma porta fechada,
        (2) consulta um conjunto de células bloqueadas montado uma vez por chamada e
        (3) guarda o resultado por (início, destino, estado das portas)."""
        if start == goal:
            return start
        closed = tuple(b.door for b in self.buildings.values() if b.door_closed())
        if self.gates:
            closed += tuple(g.pos for g in self.gates.values() if g.door_closed() and g.pos not in opened)
        bs, bg = self._interior.get(start), self._interior.get(goal)
        if bs is not bg:
            for b in (bs, bg):
                if b is not None and b.door in closed:
                    return None
        key = (start, goal, closed)
        cache = self._route_cache
        if key in cache:
            return cache[key]
        # grade com moldura: índice = (y+1)*(W+2) + (x+1); 1 = bloqueado
        PW = WIDTH + 2
        grid = bytearray(self._static_grid())
        for (x, y) in closed:
            grid[(y + 1) * PW + x + 1] = 1
        s_i, g_i = (start[1] + 1) * PW + start[0] + 1, (goal[1] + 1) * PW + goal[0] + 1
        offs = [(dy * PW + dx, dx, dy) for dx, dy in NEIGHBORS8]
        prev = {s_i: s_i}
        q = deque([s_i])
        pop, push = q.popleft, q.append
        while q:
            cur = pop()
            if cur == g_i:
                break
            for off, dx, dy in offs:
                nxt = cur + off
                if nxt in prev or grid[nxt]:
                    continue
                if dx and dy and (grid[cur + dx] or grid[cur + dy * PW]):
                    continue
                prev[nxt] = cur
                push(nxt)
        if g_i not in prev:
            result = None
        else:
            step = g_i
            while prev[step] != s_i:
                step = prev[step]
            result = (step % PW - 1, step // PW - 1)
        if len(cache) > 200_000:
            cache.clear()
        cache[key] = result
        return result

    def _static_grid(self) -> bytes:
        g = self._grid_cache
        if g is None:
            PW, PH = WIDTH + 2, HEIGHT + 2
            arr = bytearray(b"\x01" * (PW * PH))
            for y in range(HEIGHT):
                for x in range(WIDTH):
                    if (x, y) not in self.walls:
                        arr[(y + 1) * PW + x + 1] = 0
            g = self._grid_cache = bytes(arr)
        return g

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
