"""Breadth-first search on the map grid. Finds the shortest path between two cells.
Used by the monster so it can walk around walls and furniture."""
from collections import deque

NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def find_path(level, start, goal):
    """Return [start, ..., goal] as (col,row) cells, or [] if there is no route."""
    if start == goal:
        return [start]
    previous = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for dc, dr in NEIGHBOURS:
            cell = (current[0] + dc, current[1] + dr)
            if cell in previous:
                continue
            if cell != goal and not level.is_walkable(*cell):
                continue                       # the goal itself is always allowed
            previous[cell] = current
            if cell == goal:
                path = []
                while cell is not None:
                    path.append(cell)
                    cell = previous[cell]
                path.reverse()
                if not level.is_walkable(*goal):
                    path.pop()                 # don't walk into furniture
                return path
            queue.append(cell)
    return []
