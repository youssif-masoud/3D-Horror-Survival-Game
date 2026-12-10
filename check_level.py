"""Checks that a level file is playable.  Usage:  python tools/check_level.py levels/level2.txt

Checks: one player start, a generator, an exit, enough keycards, doors sit in 1-cell gaps,
lockers touch a wall, every item and the generator can be reached BEFORE the power is on,
the exit can only be reached AFTER, the monster's patrol route works, lamp count fits."""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from game.level import Level
from game.pathfinding import find_path

MAX_LAMPS = 24          # must match MAX_LAMPS in shaders/basic.frag


def flood(level, start, power_on):
    seen, queue = {start}, deque([start])
    while queue:
        c, r = queue.popleft()
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cell = (c + dc, r + dr)
            if cell in seen or level.is_wall(*cell) or cell in level.static_blocked:
                continue
            door = level.door_at(*cell)
            if door is not None and door.locked and not power_on:
                continue
            seen.add(cell)
            queue.append(cell)
    return seen


def check(path):
    problems = []
    level = Level.from_file(path)
    text = "".join(level.rows)
    if text.count("P") != 1:
        problems.append(f"needs exactly one P (found {text.count('P')})")
    if level.generator is None:
        problems.append("no generator (G)")
    if level.exit_cell is None:
        problems.append("no exit (E)")
    if level.monster_start is None:
        problems.append("no monster start (M)")
    if level.keycards_total < 1:
        problems.append("no keycards (K)")
    if len(level.lamps) > MAX_LAMPS:
        problems.append(f"{len(level.lamps)} lamps, the shader supports {MAX_LAMPS}")
    for d in level.doors:
        ns = level.is_wall(d.col, d.row - 1) and level.is_wall(d.col, d.row + 1)
        ew = level.is_wall(d.col - 1, d.row) and level.is_wall(d.col + 1, d.row)
        if ns == ew:
            problems.append(f"door at ({d.col},{d.row}) is not in a 1-cell wall gap")
    start = level.cell_of(*level.player_start)
    before, after = flood(level, start, False), flood(level, start, True)
    for p in level.pickups:
        if level.cell_of(p.x, p.z) not in before:
            problems.append(f"{p.kind} at {level.cell_of(p.x, p.z)} can't be reached before the power is on")
    g = level.generator
    if g is not None and not any((g.col + dc, g.row + dr) in before for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))):
        problems.append("generator can't be reached before the power is on")
    for locker in level.lockers:
        if not any((locker.col + dc, locker.row + dr) in before for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            problems.append(f"locker at ({locker.col},{locker.row}) can't be reached")
    if level.exit_cell is not None:
        if level.exit_cell in before:
            problems.append("the exit can be reached WITHOUT starting the generator")
        if level.exit_cell not in after:
            problems.append("the exit can't be reached even with power")
    pts = level.patrol_points
    if len(pts) < 2:
        problems.append("the monster needs at least 2 patrol points (digits 1-9)")
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if not find_path(level, a, b):
            problems.append(f"monster can't walk from patrol point {a} to {b}")
    free = len(before)
    info = (f"{level.width}x{level.height}, {len(level.doors)} doors, {level.keycards_total} keycards, "
            f"{sum(p.kind == 'battery' for p in level.pickups)} batteries, {len(level.lockers)} lockers, "
            f"{len(level.lamps)} lamps, {len(pts)} patrol points, {free} reachable cells before power")
    return problems, info


if __name__ == "__main__":
    bad = False
    for p in sys.argv[1:] or ["levels/level1.txt"]:
        problems, info = check(p)
        print(f"{p}: {info}")
        for line in problems:
            print("   PROBLEM:", line)
        bad = bad or bool(problems)
        if not problems:
            print("   OK - playable")
    sys.exit(1 if bad else 0)
