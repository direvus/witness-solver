import unittest

from witness_solver.puzzle import (
        Puzzle, build_path, get_border, get_border_segments,
        get_path_directions)
from witness_solver.polyomino import Polyomino, RotatingPolyomino


class TestUtilities(unittest.TestCase):
    def test_border(self):
        assert get_border((0, 0), {(0, 1), (1, 1)}) == {(0, 1), (1, 1)}
        assert get_border((2, 1), {(0, 1), (1, 1)}) == {(2, 2), (3, 2)}
        assert get_border((2, 1), {(0, 0), (1, 0)}) == {(2, 1), (3, 1)}
        assert get_border((2, 1), {(1, 0), (1, 1)}) == {(3, 1), (3, 2)}
        assert get_border((2, 1), {(0, 0), (0, 1)}) == {(2, 1), (2, 2)}

    def test_border_segments(self):
        segments = get_border_segments((0, 0))
        assert len(segments) == 4
        assert frozenset({(0, 0), (0, 1)}) in segments
        assert frozenset({(0, 0), (1, 0)}) in segments
        assert frozenset({(1, 0), (1, 1)}) in segments
        assert frozenset({(0, 1), (1, 1)}) in segments

    def test_get_path_directions(self):
        path = ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3), (2, 3),
                (1, 3), (1, 2), (2, 2), (2, 1), (1, 1), (0, 1), (0, 2), (0, 3),
                (0, 4), (1, 4), (2, 4), (3, 4), (4, 4))
        dirs = get_path_directions(path)
        expect = "E3,N3,W2,S,E,S,W2,N3,E4"
        assert dirs == expect

    def test_build_path(self):
        path = build_path("E3,N3,W2,S,E,S,W2,N3,E4")
        expect = (
                (0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3), (2, 3),
                (1, 3), (1, 2), (2, 2), (2, 1), (1, 1), (0, 1), (0, 2), (0, 3),
                (0, 4), (1, 4), (2, 4), (3, 4), (4, 4))
        assert path == expect


class TestPuzzle(unittest.TestCase):
    def test_path_options(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        end = (3, 3)
        puzzle.ends.add(end)

        options = puzzle.get_path_options([(0, 0)], end)
        assert options == {(0, 1), (1, 0)}

        options = puzzle.get_path_options([(0, 0), (0, 1), (1, 1)], end)
        assert options == {(1, 0), (1, 2), (2, 1)}

        path = [
                (0, 0),
                (0, 1),
                (0, 2),
                (0, 3),
                (1, 3),
                (2, 3),
                ]
        options = puzzle.get_path_options(path, end)
        assert options == {(3, 3), (2, 2)}

    def test_is_path_valid_rejects_broken_path(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        end = (3, 2)
        puzzle.ends.add(end)

        # Invalid path start position
        assert not puzzle.is_path_valid([(1, 0)], end)

        # Positions are not adjacent
        assert not puzzle.is_path_valid([(0, 0), (1, 1)], end)

        # Position repeats
        assert not puzzle.is_path_valid([(0, 0), (0, 0)], end)

        # Position repeats
        assert not puzzle.is_path_valid([(0, 0), (0, 0)], end)

        # Path self-intersects
        assert not puzzle.is_path_valid([
            (0, 0), (0, 1), (1, 1), (1, 0), (0, 0)], end)

    def test_is_path_valid_rejects_single_triangle_violation(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        end = (3, 3)
        puzzle.ends.add(end)
        puzzle.triangles[(2, 0)] = 1

        # Path does not contact the triangle cell at all
        path = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle cell at a corner, but not along any border
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2), (3, 2), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle along two borders
        path = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle along three borders
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0), (3, 0), (3, 1), (3, 2),
                (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Valid path: contacts the triangle on exactly one border
        path = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (2, 3), (3, 3)]
        assert puzzle.is_path_valid(path, end)

    def test_is_path_valid_rejects_double_triangle_violation(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        end = (3, 3)
        puzzle.ends.add(end)
        puzzle.triangles[(1, 1)] = 2

        # Path does not contact the triangle cell at all
        path = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle cell at a corner, but not along any border
        path = [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle on one border
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (3, 1), (3, 2), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle along three borders
        path = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2), (2, 1), (3, 1), (3, 2),
                (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Valid path: contacts the triangle along two borders
        path = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)]
        assert puzzle.is_path_valid(path, end)

    def test_is_path_valid_rejects_triple_triangle_violation(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        end = (3, 3)
        puzzle.ends.add(end)
        puzzle.triangles[(1, 1)] = 3

        # Path does not contact the triangle cell at all
        path = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle cell at a corner, but not along any border
        path = [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle on one border
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (3, 1), (3, 2), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Path contacts the triangle along two borders
        path = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)]
        assert not puzzle.is_path_valid(path, end)

        # Valid path: contacts the triangle along exactly three borders
        path = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2), (2, 1), (3, 1), (3, 2),
                (3, 3)]
        assert puzzle.is_path_valid(path, end)

    def test_find_regions(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        end = (3, 3)
        puzzle.ends.add(end)

        # Single point path should return no closed regions
        path = [(0, 0)]
        assert len(puzzle.find_regions(path, end)) == 0

        # One enclosed single-cell region on an otherwise incomplete path
        path = [(0, 0), (0, 1), (1, 1), (1, 0)]
        regions = puzzle.find_regions(path, end)
        assert len(regions) == 1
        assert regions == {frozenset({(0, 0)})}

        # Two enclosed single-cell regions on an otherwise incomplete path
        path = [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0), (2, 1), (3, 1)]
        regions = puzzle.find_regions(path, end)
        assert len(regions) == 2
        assert {(0, 0)} in regions
        assert {(2, 0)} in regions

        # Three separate regions on a completed path
        path = [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2),
                (3, 3)]
        regions = puzzle.find_regions(path, end)
        assert len(regions) == 3
        assert {(0, 0)} in regions
        assert {(2, 0)} in regions
        assert {(1, 0), (0, 1), (1, 1), (2, 1),
                (0, 2), (1, 2), (2, 2)} in regions

        # Four separate regions on a completed path
        path = [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2),
                (2, 2), (1, 2), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3)]
        regions = puzzle.find_regions(path, end)
        assert len(regions) == 4
        assert {(0, 0)} in regions
        assert {(2, 0)} in regions
        assert {(1, 0), (0, 1), (1, 1), (2, 1)} in regions
        assert {(0, 2), (1, 2), (2, 2)} in regions

    def test_is_region_valid_allows_stars_with_segregators(self):
        puzzle = Puzzle(2, 2)
        puzzle.starts.add((1, 0))
        puzzle.ends.add((1, 2))
        puzzle.stars.update({
            (1, 0): 'white',
            })
        puzzle.segregators.update({
            (0, 1): 'white',
            (1, 1): 'black',
            })
        region1 = {(0, 0), (1, 0), (0, 1)}
        region2 = {(1, 1)}
        assert puzzle.is_region_valid(region1) is True
        assert puzzle.is_region_valid(region2) is True

    def test_is_region_valid_checks_polyominoes(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 3))
        puzzle.polyominoes.update({
            (1, 0): Polyomino(((0, 0), (1, 1))),
            (2, 0): Polyomino(((0, 0), (-1, 1))),
            })
        region = {(1, 0), (2, 0), (1, 1), (2, 1)}
        assert puzzle.is_region_valid(region) is True

        region = {(0, 0), (1, 0), (0, 1), (1, 1)}
        assert puzzle.is_region_valid(region) is False

    def test_solves_unconstrained_puzzle(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 3))

        path = puzzle.solve()
        assert path is not None
        assert path[0] == (0, 0)
        assert path[-1] == (3, 3)

    def test_solves_triangle_puzzle(self):
        puzzle = Puzzle(4, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((4, 4))
        puzzle.triangles.update({
            (0, 0): 1,
            (1, 0): 1,
            (2, 0): 1,
            (3, 0): 1,
            (0, 1): 2,
            (0, 2): 2,
            (0, 3): 2,
            })

        path = puzzle.solve()
        assert path is not None
        assert path[0] == (0, 0)
        assert path[-1] == (4, 4)

    def test_solves_triangle_puzzle_with_breaks(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 3))
        puzzle.triangles.update({(1, 1): 1})
        puzzle.add_breaks((
            {(0, 0), (1, 0)},
            {(1, 0), (2, 0)},
            {(3, 0), (3, 1)},
            {(0, 1), (0, 2)},
            {(2, 1), (3, 1)},
            {(1, 2), (2, 2)},
            {(2, 3), (3, 3)},
            ))

        path = puzzle.solve()
        assert path is not None
        assert path == ((0, 0), (0, 1), (1, 1), (1, 2), (1, 3), (2, 3), (2, 2),
                        (3, 2), (3, 3))

    def test_solves_segregators(self):
        puzzle = Puzzle(2, 2)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((2, 2))
        puzzle.segregators.update({
            (0, 0): 'black',
            (1, 0): 'white',
            (0, 1): 'black',
            (1, 1): 'black',
            })
        path = puzzle.solve()
        assert path == ((0, 0), (1, 0), (1, 1), (2, 1), (2, 2))

        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((0, 1))
        puzzle.segregators.update({
            (0, 0): 'white',
            (1, 0): 'white',
            (2, 0): 'white',
            (0, 1): 'black',
            (1, 1): 'white',
            (2, 1): 'black',
            (0, 2): 'black',
            (1, 2): 'black',
            (2, 2): 'black',
            })
        path = puzzle.solve()
        assert path == ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (2, 1), (2, 2),
                        (1, 2), (1, 1), (0, 1))

    def test_solves_hexagons(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 3))
        puzzle.add_breaks((
                {(1, 1), (2, 1)},
                {(1, 1), (1, 2)},
                {(0, 2), (1, 2)},
                {(2, 2), (2, 3)},
                ))
        puzzle.hexagons.update({
                frozenset({(0, 0), (1, 0)}): 'black',
                frozenset({(2, 1), (3, 1)}): 'black',
                (3, 0): 'black',
                (2, 3): 'black',
                })
        path = puzzle.solve()
        assert path is not None
        assert path == ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (2, 1), (2, 2),
                        (1, 2), (1, 3), (2, 3), (3, 3))

    def test_solves_stars(self):
        puzzle = Puzzle(3, 4)
        puzzle.starts.add((0, 2))
        puzzle.ends.add((3, 2))
        puzzle.stars.update({
            (0, 0): 'orange',
            (1, 0): 'orange',
            (2, 0): 'green',
            (0, 1): 'orange',
            (1, 1): 'orange',
            (2, 1): 'green',
            (0, 2): 'orange',
            (1, 2): 'pink',
            (2, 2): 'pink',
            (0, 3): 'orange',
            (1, 3): 'pink',
            (2, 3): 'pink',
            })
        path = puzzle.solve()
        assert path is not None
        assert path == ((0, 2), (1, 2), (1, 3), (1, 4), (2, 4), (2, 3), (2, 2),
                        (2, 1), (1, 1), (0, 1), (0, 0), (1, 0), (2, 0), (3, 0),
                        (3, 1), (3, 2))

    def test_solves_stars_with_segregators(self):
        puzzle = Puzzle(2, 2)
        puzzle.starts.add((1, 0))
        puzzle.ends.add((1, 2))
        puzzle.stars.update({
            (1, 0): 'white',
            })
        puzzle.segregators.update({
            (0, 1): 'white',
            (1, 1): 'black',
            })
        path = puzzle.solve()
        assert path is not None
        assert path == ((1, 0), (2, 0), (2, 1), (1, 1), (1, 2))

    def test_solves_rotating_polyominoes(self):
        puzzle = Puzzle(4, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((4, 4))
        puzzle.add_breaks((
            {(2, 1), (3, 1)},
            {(1, 2), (2, 2)},
            ))
        puzzle.polyominoes.update({
            (0, 3): RotatingPolyomino({(0, 0), (0, 1), (0, 2), (1, 2)}),
            (1, 3): RotatingPolyomino({(0, 0), (0, 1), (0, 2), (1, 2)}),
            })
        path = puzzle.solve()
        assert path == ((0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (2, 3), (2, 4),
                        (3, 4), (4, 4))

    def test_solves_symmetry_with_breaks(self):
        puzzle = Puzzle.create_from_json({
            "size": [3, 3],
            "starts": [0, 0, 3, 3],
            "ends": [1, 0, 2, 3],
            "breaks": [
                [0, 1, 1, 1],
                [2, 0, 3, 0],
                [2, 1, 2, 2],
                [2, 3, 3, 3],
                ]
            })
        path = puzzle.solve_start((0, 0))
        assert path is not None
        assert get_path_directions(path) in {'N2,E2,N', 'N2,E,N,E'}

    def test_to_json_basic(self):
        puzzle = Puzzle(3, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 3))

        # Required attributes only
        data = puzzle.to_json()
        expect = {
                'size': [3, 4],
                'starts': [0, 0],
                'ends': [3, 3],
                }
        assert data == expect

    def test_to_json_breaks_and_triangles(self):
        puzzle = Puzzle(3, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 3))

        puzzle.add_breaks((
            {(0, 0), (1, 0)},
            {(2, 3), (2, 4)},
            ))

        puzzle.triangles.update({
            (1, 1): 2,
            (2, 0): 1,
            })

        puzzle.triangles.update({
            (1, 1): 2,
            (2, 0): 1,
            })
        data = puzzle.to_json()
        expect = {
                'size': [3, 4],
                'starts': [0, 0],
                'ends': [3, 3],
                'breaks': [
                    [0, 0, 1, 0],
                    [2, 3, 2, 4],
                    ],
                'triangles': [
                    [1, 1, 2],
                    [2, 0, 1],
                    ],
                }
        assert data == expect

    def test_to_json_segregators(self):
        puzzle = Puzzle(4, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((4, 4))

        puzzle.segregators.update({
            (0, 0): 'black',
            (1, 0): 'black',
            (0, 1): 'black',
            (0, 2): 'yellow',
            (0, 3): 'yellow',
            (3, 3): 'white',
            })

        data = puzzle.to_json()
        expect = {
                'size': [4, 4],
                'starts': [0, 0],
                'ends': [4, 4],
                'segregators': [
                    [0, 0, 'black'],
                    [1, 0, 'black'],
                    [0, 1, 'black'],
                    [0, 2, 'yellow'],
                    [0, 3, 'yellow'],
                    [3, 3, 'white'],
                    ],
                }
        assert data == expect

    def test_to_json_stars_and_polys(self):
        puzzle = Puzzle(4, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((4, 4))

        puzzle.stars.update({
            (0, 0): 'black',
            (0, 3): 'black',
            })

        puzzle.polyominoes.update({
            (2, 0): {(0, 0), (0, 1), (0, 2)},
            (2, 1): {(0, 0), (0, 1), (-1, 1), (-1, 2)},
            })

        data = puzzle.to_json()
        expect = {
                'size': [4, 4],
                'starts': [0, 0],
                'ends': [4, 4],
                'stars': [
                    [0, 0, 'black'],
                    [0, 3, 'black'],
                    ],
                'polyominoes': [
                    [2, 0, 0, 0, 0, 1, 0, 2],
                    [2, 1, -1, 1, -1, 2, 0, 0, 0, 1],
                    ],
                }
        assert data == expect

    def test_to_json_hexagons_and_wrap(self):
        puzzle = Puzzle(4, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((0, 4))
        puzzle.wrap = True

        puzzle.hexagons.update({
            frozenset({(1, 0), (2, 0)}): 'black',
            (3, 3): 'black',
            })

        data = puzzle.to_json()
        expect = {
                'size': [4, 4],
                'starts': [0, 0],
                'ends': [0, 4],
                'hexagons': [
                    [1, 0, 2, 0, 'black'],
                    [3, 3, 'black'],
                    ],
                'wrap': True,
                }
        assert data == expect
