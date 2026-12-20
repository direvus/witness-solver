from witness_solver.util import apply_vector


class Polyomino:
    def __init__(self, cells=None):
        self.cells = set()
        if cells:
            self.cells |= set(cells)
            if (0, 0) not in self.cells:
                raise ValueError(
                        "Polyomino must contain an origin cell `(0, 0)`")

    def __len__(self):
        return len(self.cells)

    def __bool__(self):
        return len(self.cells) > 0

    def get_relative_cells(self, position):
        return {apply_vector(position, x) for x in self.cells}

    def get_region_fits(self, region):
        """Return all the ways this polyomino can fit into `region`.

        `region` should be an iterable of cell coordinates. For each possible
        way that this polyomino can fit into the cells of the region, return
        those cells that are covered by the polyomino.

        The result is an iterable of sets of cells.
        """
        result = set()
        if len(region) < len(self):
            return result
        for position in region:
            cells = self.get_relative_cells(position)
            if cells.issubset(region):
                result.add(frozenset(cells))
        return result


def region_fits_polyominoes(region, polys):
    """Return whether `region` exactly fits all of the `polys` together.

    Return True if there is some configuration of all the polyominoes in
    `polys` that will fully occupy all of the cells in `region`.

    If there are no polyominoes in `polys`, always return True.
    """
    if polys is None or len(polys) < 1:
        return True

    # Shortcut check -- if the total size of the polys doesn't match the size
    # of the region, it can't possibly be a perfect fit.
    size = sum(len(x) for x in polys)
    if size != len(region):
        return False

    # Grab any one polyomino out of `polys` and find all the ways it can fit
    # into the region.
    polys = list(polys)
    polys.sort(key=len)
    poly = polys.pop()
    fits = poly.get_region_fits(region)
    if not fits:
        return False

    if not polys:
        # There are no more polyominoes to test, and the size check already
        # passed so this is an overall success.
        return True

    # OK so there is at least one way that this polyomino can fit in the
    # region, and there are other polyominoes to consider. For each possible
    # fit, recursively test the remaining region against the remaining
    # polyominoes.
    for fit in fits:
        if region_fits_polyominoes(region - fit, polys):
            return True

    # We've exhausted all the options and found no fits, so it's a no.
    return False
