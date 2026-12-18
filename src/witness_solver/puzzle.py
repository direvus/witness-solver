import heapq
from operator import add


VECTORS = {
        (0, 1),
        (1, 0),
        (0, -1),
        (-1, 0),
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
    x, y = cell
    return {
            frozenset({(x, y), (x + 1, y)}),
            frozenset({(x, y), (x, y + 1)}),
            frozenset({(x, y + 1), (x + 1, y + 1)}),
            frozenset({(x + 1, y), (x + 1, y + 1)}),
            }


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
        self.breaks = set()

    def find_regions(self, path):
        """Group cells into regions separated by `path`."""
        raise NotImplementedError()

    def in_bounds(self, position):
        x, y = position
        return (x >= 0 and x <= self.width and y >= 0 and y <= self.height)

    def is_valid(self, path):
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
            if p in visited or not (p in self.ends or self.in_bounds(p)):
                return False
            visited.add(p)

        segments = get_path_segments(path)
        segment_set = set()
        for segment in segments:
            if len(segment) != 2 or get_distance(*segment) != 1:
                # Invalid structure or length of segment
                return False
            segment_set.add(segment)

        #regions = self.find_regions(path)

        is_complete = path[-1] in self.ends

        for cell, required in self.triangles.items():
            borders = get_border_segments(cell)
            count = len(segment_set & borders)

            # If the path is complete, the number of borders must be exactly
            # equal to the number of triangles. If the path is incomplete, it
            # is a violation to have more than the target number of borders.
            if count > required or is_complete and count != required:
                return False
        return True

    def add_breaks(self, breaks):
        for segment in breaks:
            self.breaks.add(frozenset(segment))

    def get_path_options(self, path):
        last = path[-1]
        visited = set(path)
        result = set()
        for v in VECTORS:
            n = apply_vector(last, v)
            # End nodes are exempt from grid bounds checking
            if not (n in self.ends or self.in_bounds(n)):
                continue

            if n in visited:
                # Path cannot self-intersect
                continue

            segment = frozenset({last, n})
            if segment in self.breaks:
                continue

            candidate = tuple((*path, n))
            if self.is_valid(candidate):
                result.add(n)
        return result

    def solve_path(self, start, end):
        """Attempt to find a valid path from `start` to `end`."""
        queue = PriorityQueue()
        path = (start,)
        queue.set_priority(path, get_distance(start, end))

        while queue:
            priority, path = queue.pop()
            if path[-1] == end and self.is_valid(path):
                return path
            options = self.get_path_options(path)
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
