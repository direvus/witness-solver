from collections import Counter
from itertools import chain
from operator import sub

from witness_solver.util import apply_vector, PriorityQueue
from witness_solver.polyomino import Polyomino, region_fits_polyominoes


VECTORS = {
        'N': (0, 1),
        'E': (1, 0),
        'S': (0, -1),
        'W': (-1, 0),
        }
DIRECTIONS = {v: k for k, v in VECTORS.items()}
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


def build_path(directions, start=(0, 0)):
    vector = None
    path = [start]
    pos = start
    for char in directions:
        if char.isdigit():
            if vector is None:
                raise ValidationError(
                        f"Invalid number {char} found before any direction"
                        f"in path sequence {directions}.")
            for _ in range(int(char) - 1):
                pos = apply_vector(pos, vector)
                path.append(pos)
        elif char in VECTORS:
            vector = VECTORS[char]
            pos = apply_vector(pos, vector)
            path.append(pos)
    return tuple(path)


def get_path_directions(path):
    directions = []
    count = 0
    prev_direction = None
    for i in range(1, len(path)):
        prev = path[i - 1]
        curr = path[i]
        vector = tuple(map(sub, curr, prev))
        direction = DIRECTIONS[vector]
        if prev_direction is None or direction == prev_direction:
            prev_direction = direction
            count += 1
        else:
            label = f"{prev_direction}{count if count > 1 else ''}"
            directions.append(label)
            prev_direction = direction
            count = 1
    if prev_direction is not None:
        label = f"{prev_direction}{count if count > 1 else ''}"
        directions.append(label)
    return ','.join(directions)


def get_border_segments(cell):
    return {get_border(cell, v) for v in BORDERS.values()}


def get_border(cell, vectors):
    return frozenset({apply_vector(cell, v) for v in vectors})


def points_to_json(points) -> list[int]:
    """Renders an iterable of points as a single flattened list.

    The points are always emitted in sorted order.
    """
    return list(chain.from_iterable(sorted(points)))


class Puzzle:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.starts = set()
        self.ends = set()
        self.triangles = dict()
        self.segregators = dict()
        self.negators = set()
        self.hexagons = dict()
        self.stars = dict()
        self.polyominoes = dict()
        self.breaks = set()
        self.symmetry = None
        self.symmetry_checked = False
        self.wrap = False

    def detect_symmetry(self):
        """Infer from start and end locations if this puzzle is symmetrical.

        Puzzles can have symmetrical paths horizontally, vertically, or both.
        If the puzzle has exactly two start points, and exactly two end points,
        and those points match in one of the three possible symmetry
        configurations, then we set that configuration on the object.
        """
        self.symmetry = None
        if len(self.starts) != 2 or len(self.ends) != 2:
            self.symmetry_checked = True
            return

        start1, start2 = self.starts
        end1, end2 = self.ends

        if (
                start1 == self.reflect_horizontal(start2) and
                end1 == self.reflect_horizontal(end2)):
            self.symmetry = self.reflect_horizontal
        elif (
                start1 == self.reflect_vertical(start2) and
                end1 == self.reflect_vertical(end2)):
            self.symmetry = self.reflect_vertical
        elif (
                start1 == self.reflect_both(start2) and
                end1 == self.reflect_both(end2)):
            self.symmetry = self.reflect_both

        self.symmetry_checked = True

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
        if (
                not isinstance(starts, list) or
                len(starts) < 2 or len(starts) % 2 != 0):
            raise ValidationError(
                    "Invalid 'starts' attribute. Expected an even-numbered "
                    f"list of at least two integers, got `{starts}`.")
        ints = tuple(map(int, starts))
        points = {(ints[i - 1], ints[i]) for i in range(1, len(ints), 2)}
        puzzle.starts = points

        ends = data.get('ends', None)
        if (
                not isinstance(ends, list) or
                len(ends) < 2 or len(ends) % 2 != 0):
            raise ValidationError(
                    "Invalid 'ends' attribute. Expected an even-numbered "
                    f"list of at least two integers, got `{ends}`.")
        ints = tuple(map(int, ends))
        points = {(ints[i - 1], ints[i]) for i in range(1, len(ints), 2)}
        puzzle.ends = points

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
            if c < 1 or c > 3:
                raise ValidationError(
                        "Invalid triangle rule. Count must be 1, 2 or 3, got "
                        f"`{c}`")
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

        for item in data.get('polyominoes', []):
            if (
                    not isinstance(item, list) or
                    len(item) < 4 or len(item) % 2 != 0):
                raise ValidationError(
                        "Invalid polyomino rule. Expected an even-length list "
                        f"of at least four integers, got `{item}`.")
            ints = tuple(map(int, item))
            location = ints[:2]
            ints = ints[2:]

            points = {(ints[i - 1], ints[i]) for i in range(1, len(ints), 2)}
            poly = Polyomino(points)
            puzzle.polyominoes[location] = poly

        puzzle.wrap = bool(data.get('wrap', False))
        return puzzle

    def to_json(self) -> dict:
        """Output this puzzle in its JSON data representation."""
        result = {
                'size': [self.width, self.height],
                'starts': list(chain.from_iterable(self.starts)),
                'ends': list(chain.from_iterable(self.ends)),
                }

        if self.breaks:
            breaks = [points_to_json(x) for x in self.breaks]
            result['breaks'] = breaks

        if self.triangles:
            result['triangles'] = [
                    [x, y, c] for (x, y), c in
                    self.triangles.items()]

        if self.segregators:
            result['segregators'] = [
                    [x, y, c] for (x, y), c in
                    self.segregators.items()]

        if self.stars:
            result['stars'] = [
                    [x, y, c] for (x, y), c in
                    self.stars.items()]

        if self.polyominoes:
            result['polyominoes'] = [
                    list(k) + points_to_json(v)
                    for k, v in self.polyominoes.items()]

        if self.hexagons:
            result['hexagons'] = []
            for location, colour in self.hexagons.items():
                if isinstance(location, frozenset):
                    item = [*points_to_json(location), colour]
                else:
                    item = [*location, colour]
                result['hexagons'].append(item)

        if self.wrap:
            result['wrap'] = True
        return result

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

    def has_region_rules(self) -> bool:
        """Return whether this puzzle has any region-based rules.

        If the puzzle has any polyomino, segregator, negator or star rules,
        then return True, otherwise return False.
        """
        return (self.segregators or self.negators or self.polyominoes or
                self.stars)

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

        if self.has_region_rules():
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

    def reflect_vertical(self, point):
        x, y = point
        return (x, self.height - y)

    def reflect_horizontal(self, point):
        x, y = point
        return (self.width - x, y)

    def reflect_both(self, point):
        x, y = point
        return (self.width - x, self.height - y)

    def add_breaks(self, breaks):
        for segment in breaks:
            self.breaks.add(frozenset(segment))

    def get_path_options(self, path, end):
        result = set()
        last = path[-1]
        if last == end:
            return result

        visited = set(path)
        if self.symmetry:
            visited |= {self.symmetry(x) for x in path}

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

            if self.symmetry:
                reflected_segment = frozenset({
                    self.symmetry(last),
                    self.symmetry(n),
                    })
                if reflected_segment in self.breaks:
                    continue

            candidate = tuple((*path, n))
            if self.is_path_valid(candidate, end):
                result.add(n)
        return result

    def solve_path(self, start, end):
        """Attempt to find a valid path from `start` to `end`."""
        if not self.symmetry_checked:
            self.detect_symmetry()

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
