import unittest

from witness_solver.polyomino import (
        Polyomino, RotatingPolyomino, region_fits_polyominoes)


class TestPolyomino(unittest.TestCase):
    def test_init(self):
        poly = Polyomino(((0, 0),))
        assert len(poly) == 1
        assert bool(poly) is True

    def test_fits_single(self):
        poly = Polyomino(((0, 0),))
        region = {(1, 1), (2, 1), (2, 2)}
        fits = poly.get_region_fits(region)

        assert len(fits) == 3
        assert fits == {
                frozenset({(1, 1)}),
                frozenset({(2, 1)}),
                frozenset({(2, 2)}),
                }

    def test_fits_double(self):
        poly = Polyomino(((0, 0), (1, 0)))
        region = {(1, 1), (2, 1), (2, 2)}
        fits = poly.get_region_fits(region)

        assert len(fits) == 1
        assert fits == {
                frozenset({(1, 1), (2, 1)}),
                }

        region = {(3, 3)}
        fits = poly.get_region_fits(region)
        assert len(fits) == 0

    def test_fits_quad(self):
        # O..
        # OOO
        poly = Polyomino(((0, 0), (1, 0), (2, 0), (1, 0)))
        region = {(1, 1), (2, 1), (2, 2)}
        fits = poly.get_region_fits(region)

        assert len(fits) == 0

        region = {(3, 3), (3, 2), (4, 2), (5, 2), (4, 3)}
        fits = poly.get_region_fits(region)
        assert len(fits) == 1

    def test_region_fits_polyominoes(self):
        # Returns True for no polys.
        region = set()
        polys = []
        assert region_fits_polyominoes(region, polys) is True

        # Region is larger than polys.
        region = {(0, 0), (1, 0)}
        polys = [Polyomino(((0, 0),))]
        assert region_fits_polyominoes(region, polys) is False

        region = {(0, 0), (1, 0), (0, 1), (1, 1)}
        polys = [Polyomino(((0, 0),)), Polyomino(((0, 0), (1, 0)))]
        assert region_fits_polyominoes(region, polys) is False

        # Polys are larger than region.
        region = {(0, 0), (1, 0)}
        polys = [Polyomino(((0, 0),)), Polyomino(((0, 0), (1, 0)))]
        assert region_fits_polyominoes(region, polys) is False

        # Region correctly sized but polys cannot fit
        region = {(0, 0), (0, 1), (0, 2)}
        polys = [Polyomino(((0, 0),)), Polyomino(((0, 0), (1, 0)))]
        assert region_fits_polyominoes(region, polys) is False

        # Fit is possible
        region = {(1, 1)}
        polys = [Polyomino(((0, 0),))]
        assert region_fits_polyominoes(region, polys) is True

        region = {(0, 0), (1, 0), (1, 1)}
        polys = [Polyomino(((0, 0),)), Polyomino(((0, 0), (1, 0)))]
        assert region_fits_polyominoes(region, polys) is True

    def test_get_region_fits(self):
        region = {(1, 0), (2, 0), (1, 1), (2, 1)}
        poly = Polyomino(((0, 0), (1, 1)))
        fits = poly.get_region_fits(region)
        assert len(fits) == 1

    def test_region_fits_noncontinguous_polyominoes(self):
        region = {(1, 0), (2, 0), (1, 1), (2, 1)}
        polys = [
                Polyomino(((0, 0), (1, 1))),
                Polyomino(((0, 0), (-1, 1))),
                ]
        assert region_fits_polyominoes(region, polys) is True


class TestRotatingPolyomino(unittest.TestCase):
    def test_rotation(self):
        poly = RotatingPolyomino(((0, 0),))

        # The rotation of a single cell is just itself
        assert poly.get_rotated_cells() == {(0, 0)}

        # L-shape tetromino
        poly = RotatingPolyomino(((0, 2), (0, 1), (0, 0), (1, 0)))
        cells = poly.get_rotated_cells()
        assert cells == {(0, 0), (0, -1), (1, 0), (2, 0)}

    def test_iter_rotations(self):
        poly = RotatingPolyomino(((0, 0), (1, 0), (0, 1)))
        rotations = [x for x in poly.iter_rotations()]
        assert len(rotations) == 4
        assert rotations[0] == {(0, 0), (1, 0), (0, 1)}
        assert rotations[1] == {(0, 0), (1, 0), (0, -1)}
        assert rotations[2] == {(0, 0), (-1, 0), (0, -1)}
        assert rotations[3] == {(0, 0), (-1, 0), (0, 1)}

        # L-shape tetromino
        poly = RotatingPolyomino(((0, 2), (0, 1), (0, 0), (1, 0)))
        rotations = [x for x in poly.iter_rotations()]
        assert len(rotations) == 4
        assert rotations[0] == {(0, 2), (0, 1), (0, 0), (1, 0)}
        assert rotations[1] == {(0, 0), (0, -1), (1, 0), (2, 0)}
        assert rotations[2] == {(0, 0), (-1, 0), (0, -1), (0, -2)}
        assert rotations[3] == {(0, 0), (0, 1), (-1, 0), (-2, 0)}

    def test_get_region_fits(self):
        poly = RotatingPolyomino(((0, 0), (1, 0), (0, 1)))
        region = {(1, 1), (2, 1), (2, 2), (3, 2)}
        fits = poly.get_region_fits(region)
        assert len(fits) == 2
        assert fits == {
                frozenset({(1, 1), (2, 1), (2, 2)}),
                frozenset({(2, 1), (2, 2), (3, 2)}),
                }

        # Square tetromino -- although it fits in the region in all four
        # rotations, this should be returned as a single fit result.
        poly = RotatingPolyomino(((0, 0), (1, 0), (0, 1), (1, 1)))
        region = {(1, 1), (2, 1), (1, 2), (2, 2)}
        fits = poly.get_region_fits(region)
        assert len(fits) == 1
        assert fits == {frozenset({(1, 1), (2, 1), (1, 2), (2, 2)})}
