from collections import Counter

from witness_solver.util import apply_vector, PriorityQueue
from witness_solver.polyomino import region_fits_polyominoes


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


class ValidationError(ValueError):
    pass


def get_distance(a, b):
    return sum(abs(b[i] - a[i]) for i in range(len(a)))


def get_path_segments(path):
    return tuple(
            frozenset({path[i - 1], path[i]})
            for i in range(1, len(path)))


def get_border_segments(cell):
    return {get_border(cell, v) for v in BORDERS.values()}


def get_border(cell, vectors):
    return frozenset({apply_vector(cell, v) for v in vectors})


class Puzzle:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.starts = set()
        self.ends = set()
        self.triangles = dict()
        self.segregators = dict()
        self.hexagons = dict()
        self.stars = dict()
        self.polyominoes = dict()
        self.breaks = set()

    @classmethod
    def create_from_json(cls, data):
        size = data.get('size', None)
        if not size or len(size) != 2:
            raise ValidationError(
                    "Invalid 'size' attribute. Expected a list "
                    f"of two integers, got `{size}`.")
        width, height = map(int, size)
        puzzle = cls(width, height)

        starts = data.get('starts', None)
        if not isinstance(starts, list) or len(starts) < 1:
            raise ValidationError(
                    "Invalid 'starts' attribute. Expected a list "
                    f"of at least one point, got `{starts}`.")
        for p in starts:
            if not isinstance(p, list) or len(p) != 2:
                raise ValidationError(
                        "Invalid start point. Expected a list "
                        f"of two integers, got `{p}`.")
            puzzle.starts.add(tuple(map(int, p)))

        ends = data.get('ends', None)
        if not isinstance(ends, list) or len(ends) < 1:
            raise ValidationError(
                    "Invalid 'ends' attribute. Expected a list "
                    f"of at least one point, got `{ends}`.")
        for p in ends:
            if not isinstance(p, list) or len(p) != 2:
                raise ValidationError(
                        "Invalid end point. Expected a list "
                        f"of two integers, got `{p}`.")
            puzzle.ends.add(tuple(map(int, p)))

        for item in data.get('breaks', []):
            if not isinstance(item, list) or len(item) != 4:
                raise ValidationError(
                        "Invalid break specification. Expected a list "
                        f"of four integers, got `{item}`.")
            x1, y1, x2, y2 = map(int, item)
            puzzle.breaks.add(frozenset({(x1, y1), (x2, y2)}))

        for t in data.get('triangles', []):
            if not isinstance(t, list) or len(t) != 3:
                raise ValidationError(
                        "Invalid triangle rule. Expected a list "
                        f"of three integers, got `{t}`.")
            x, y, c = map(int, t)
            puzzle.triangles[(x, y)] = c

        for item in data.get('segregators', []):
            if not isinstance(item, list) or len(item) != 3:
                raise ValidationError(
                        "Invalid segregator rule. Expected a list "
                        f"of two integers and a string, got `{item}`.")
            x, y = map(int, item[:2])
            puzzle.segregators[(x, y)] = item[2]

        for item in data.get('stars', []):
            if not isinstance(item, list) or len(item) != 3:
                raise ValidationError(
                        "Invalid star rule. Expected a list "
                        f"of two integers and a string, got `{item}`.")
            x, y = map(int, item[:2])
            puzzle.stars[(x, y)] = item[2]

        for item in data.get('hexagons', []):
            if not isinstance(item, list) or len(item) not in {3, 5}:
                raise ValidationError(
                        "Invalid hexagon rule. Expected a list of "
                        f"two or four integers and a string, got `{item}`.")
            if len(item) == 5:
                a = tuple(map(int, item[:2]))
                b = tuple(map(int, item[2:4]))
                location = frozenset({a, b})
            else:
                location = tuple(map(int, item[:-1]))
            colour = item[-1]
            puzzle.hexagons[location] = colour
        return puzzle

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
        segregators = [v for k, v in self.segregators.items() if k in region]
        # If the region has segregators, it may not have more than one colour
        # of them.
        if len(set(segregators)) > 1:
            return False

        # For every star in the region, the region must contain exactly two
        # symbols of that star's colour.
        if self.stars:
            colours = [v for k, v in self.stars.items() if k in region]
            counter = Counter(colours)
            counter.update(segregators)
            for colour in colours:
                if counter[colour] != 2:
                    return False

        # The region must exactly fit all of the polyominoes in the region
        polys = [v for k, v in self.polyominoes.items() if k in region]
        if polys and not region_fits_polyominoes(region, polys):
            return False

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
        for region in regions:
            if not self.is_region_valid(region):
                return False

        if is_complete and self.hexagons:
            # Hexagons can be located either on intersections, or along line
            # segments.
            unfilled = set(self.hexagons.keys()) - set(path) - segment_set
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
