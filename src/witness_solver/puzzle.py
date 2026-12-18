import heapq
from operator import add


VECTORS = {
        'N': (0, 1),
        'E': (1, 0),
        'S': (0, -1),
        'W': (-1, 0),
        }
BORDERS = {
        'N': frozenset({(0, 1), (1, 1)}),
        'E': frozenset({(1, 0), (1, 1)}),
        'S': frozenset({(0, 0), (1, 0)}),
        'W': frozenset({(0, 0), (0, 1)}),
        }


def get_distance(a, b):
    return sum(abs(b[i] - a[i]) for i in range(len(a)))


def apply_vector(p, v):
    return tuple(map(add, p, v))


def get_path_segments(path):
    return tuple(
            frozenset({path[i - 1], path[i]})
            for i in range(1, len(path)))


def get_border_segments(cell):
    return {get_border(cell, v) for v in BORDERS.values()}


def get_border(cell, vectors):
    return frozenset({apply_vector(cell, v) for v in vectors})


class PriorityQueue:
    def __init__(self):
        self.queue = []
        self.finder = {}
        self.deleted = set()

    def __len__(self):
        return len(self.queue)

    def __bool__(self):
        return bool(self.finder)

    def push(self, node, priority):
        entry = (priority, node)
        heapq.heappush(self.queue, entry)
        self.finder[node] = entry

    def has_node(self, node):
        return node in self.finder

    def has_position(self, position):
        return position in {(n.y, n.x) for n in self.finder.keys()}

    def set_priority(self, node, priority):
        if node in self.finder:
            self.deleted.add(id(self.finder[node]))
        self.push(node, priority)

    def pop(self):
        while self.queue:
            entry = heapq.heappop(self.queue)
            if id(entry) not in self.deleted:
                del self.finder[entry[1]]
                return entry
            self.deleted.discard(id(entry))
        raise KeyError('Cannot pop from empty priority queue')


class Puzzle:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.starts = set()
        self.ends = set()
        self.triangles = dict()
        self.segregators = dict()
        self.hexagons = set()
        self.breaks = set()

    def find_regions(self, path, end):
        """Group cells into regions separated by `path`.

        The result is a set of regions, where each region is a frozenset of
        cells.

        Only closed regions are returned. Cells that are in the unclosed region
        of an incomplete path are excluded.
        """
        result = set()
        cells = {(x, y) for x in range(self.width) for y in range(self.height)}
        path_segments = set(get_path_segments(path))
        complete = path[-1] == end
        while cells:
            unclosed = False
            cell = cells.pop()
            queue = [cell]
            region = {cell}
            while queue:
                cell = queue.pop()
                for direction, vectors in BORDERS.items():
                    border = get_border(cell, vectors)
                    if not complete and end in border:
                        unclosed = True
                    if border in path_segments:
                        continue
                    neighbour = apply_vector(cell, VECTORS[direction])
                    if neighbour not in cells:
                        continue
                    queue.append(neighbour)
                    region.add(neighbour)
                    cells.discard(neighbour)

            if unclosed and not complete:
                continue

            result.add(frozenset(region))
        return result

    def is_position_valid(self, position):
        x, y = position
        return (x >= 0 and x <= self.width and y >= 0 and y <= self.height)

    def is_cell_valid(self, cell):
        x, y = cell
        return (x >= 0 and x < self.width and y >= 0 and y < self.height)

    def is_region_valid(self, region):
        """Check a closed region for validity.

        `region` should be a set (although any iterable will do) of all the
        cells contained by the region.

        Return False if the region violates any of the puzzle rules, True
        otherwise.
        """
        return True

    def is_path_valid(self, path, end):
        """Check a path for validity.

        Return False if the path violates any of the rules in the puzzle, and
        False otherwise.

        Some rules can only be properly evaluated when the path is complete.
        For incomplete paths, a True result means that none of the rules that
        were able to be evaluated so far have been violated, whereas a False
        result means that no possible completion of this partial path could
        ever be valid.
        """
        if path[0] not in self.starts:
            return False

        visited = set()
        for p in path:
            if p in visited or not self.is_position_valid(p):
                return False
            visited.add(p)

        segments = get_path_segments(path)
        segment_set = set()
        for segment in segments:
            if len(segment) != 2 or get_distance(*segment) != 1:
                # Invalid structure or length of segment
                return False
            segment_set.add(segment)

        is_complete = path[-1] == end

        for cell, required in self.triangles.items():
            borders = get_border_segments(cell)
            count = len(segment_set & borders)

            # If the path is complete, the number of borders must be exactly
            # equal to the number of triangles. If the path is incomplete, it
            # is a violation to have more than the target number of borders,
            # but less than the target is permitted.
            if count > required or is_complete and count != required:
                return False

        regions = self.find_regions(path, end)
        if regions and self.segregators:
            for region in regions:
                colours = {v for k, v in self.segregators.items()
                           if k in region}
                if len(colours) > 1:
                    return False

        if is_complete and self.hexagons:
            # Hexagons can be located either on intersections, or along line
            # segments.
            unfilled = self.hexagons - (set(path) | segment_set)
            if unfilled:
                return False
        return True

    def add_breaks(self, breaks):
        for segment in breaks:
            self.breaks.add(frozenset(segment))

    def get_path_options(self, path, end):
        result = set()
        last = path[-1]
        if last == end:
            return result

        visited = set(path)
        for v in VECTORS.values():
            n = apply_vector(last, v)
            if not self.is_position_valid(n):
                continue

            if n in visited:
                # Path cannot self-intersect
                continue

            segment = frozenset({last, n})
            if segment in self.breaks:
                continue

            candidate = tuple((*path, n))
            if self.is_path_valid(candidate, end):
                result.add(n)
        return result

    def solve_path(self, start, end):
        """Attempt to find a valid path from `start` to `end`."""
        queue = PriorityQueue()
        path = (start,)
        queue.set_priority(path, get_distance(start, end))

        while queue:
            priority, path = queue.pop()
            if path[-1] == end and self.is_path_valid(path, end):
                return path
            options = self.get_path_options(path, end)
            length = len(path) + 1
            for option in options:
                new_path = tuple((*path, option))
                score = length + get_distance(option, end)
                queue.set_priority(new_path, score)
        return None

    def solve_start(self, start):
        for end in self.ends:
            path = self.solve_path(start, end)
            if path is not None:
                return path
        return None

    def solve(self):
        for start in self.starts:
            path = self.solve_start(start)
            if path is not None:
                return path
        return None
