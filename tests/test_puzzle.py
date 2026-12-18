import unittest

from witness_solver.puzzle import Puzzle


class TestPuzzle(unittest.TestCase):
    def test_path_options(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))

        options = puzzle.get_path_options([(0, 0)])
        assert options == {(0, 1), (1, 0)}

        options = puzzle.get_path_options([(0, 0), (0, 1), (1, 1)])
        assert options == {(1, 0), (1, 2), (2, 1)}

        path = [
                (0, 0),
                (0, 1),
                (0, 2),
                (0, 3),
                (1, 3),
                (2, 3),
                (3, 3),
                ]
        options = puzzle.get_path_options(path)
        assert options == {(3, 4), (3, 2)}

    def test_is_valid_rejects_broken_path(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))

        # Invalid path start position
        assert not puzzle.is_valid([(1, 0)])

        # Positions are not adjacent
        assert not puzzle.is_valid([(0, 0), (1, 1)])

        # Position repeats
        assert not puzzle.is_valid([(0, 0), (0, 0)])

        # Position repeats
        assert not puzzle.is_valid([(0, 0), (0, 0)])

        # Path self-intersects
        assert not puzzle.is_valid([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

    def test_is_valid_rejects_single_triangle_violation(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))
        puzzle.triangles[(2, 0)] = 1

        # Path does not contact the triangle cell at all
        path = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle cell at a corner, but not along any border
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle along two borders
        path = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle along three borders
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0), (3, 0), (3, 1), (3, 2),
                (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Valid path: contacts the triangle on exactly one border
        path = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (2, 3), (3, 3), (3, 4)]
        assert puzzle.is_valid(path)

    def test_is_valid_rejects_double_triangle_violation(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))
        puzzle.triangles[(1, 1)] = 2

        # Path does not contact the triangle cell at all
        path = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle cell at a corner, but not along any border
        path = [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle on one border
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle along three borders
        path = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2), (2, 1), (3, 1), (3, 2),
                (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Valid path: contacts the triangle along two borders
        path = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4)]
        assert puzzle.is_valid(path)

    def test_is_valid_rejects_triple_triangle_violation(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))
        puzzle.triangles[(1, 1)] = 3

        # Path does not contact the triangle cell at all
        path = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle cell at a corner, but not along any border
        path = [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle on one border
        path = [(0, 0), (0, 1), (1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Path contacts the triangle along two borders
        path = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4)]
        assert not puzzle.is_valid(path)

        # Valid path: contacts the triangle along exactly three borders
        path = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2), (2, 1), (3, 1), (3, 2),
                (3, 3), (3, 4)]
        assert puzzle.is_valid(path)

    def test_solves_unconstrained_puzzle(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))

        path = puzzle.solve()
        assert path is not None
        assert path[0] == (0, 0)
        assert path[-1] == (3, 4)

    def test_solves_triangle_puzzle(self):
        puzzle = Puzzle(4, 4)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((4, 5))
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
        assert path[-1] == (4, 5)

    def test_solves_triangle_puzzle_with_breaks(self):
        puzzle = Puzzle(3, 3)
        puzzle.starts.add((0, 0))
        puzzle.ends.add((3, 4))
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
                        (3, 2), (3, 3), (3, 4))
