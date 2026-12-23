# Witness Solver

A small set of utility programs to analyse and solve the grid-based puzzles in
the 2016 video game *The Witness*.

After solving (almost) all of the puzzles in the game, I thought it would be a
fun little exercise to build a program that can solve the puzzles
automatically.

## Requirements

* Python 3.10 - 3.13
* Standard library only -- no external packages required.

## Quick Start

Clone the repository:

```bash
git clone https://github.com/direvus/witness-solver.git
cd witness-solver
```

Create a virtual environment and install the package:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

Run the `tools/solve.py` program with a puzzle specified using the JSON format,
either supplied to the program on STDIN, or as a file with the
`-f/--input-file` argument.

```bash
tools/solve.py -f my-puzzle.json

(0, 0)
E3,N2,W,N,E
```

If the solver is successful, it will exit with a return code of `0`, and write
on STDOUT the starting point of the solution on the first line, and the
solution path on the second line.

## Coordinate system

All coordinates use a Cartesian system with the origin (0, 0) at the lower left
corner of the puzzle.

Coordinates are given as (x, y) pairs, where `x` is the horizontal distance
between the coordinate and the origin, increasing to the right, and `y` is the
vertical distance, increasing upwards.

Grid cells and grid line intersections both have their own coordinates. So the
origin corner itself is grid intersection (0, 0), and the space it touches is
grid cell (0, 0).

## JSON format

The format for puzzles specified via JSON follows the following schema. This is
an annotated snippet using YAML syntax, it is not valid JSON.

```yaml
{
  # The only required entries are size, starts and ends.
  "size": [3, 4],   # puzzle is 3 cells wide and 4 high
  "starts": [0, 0], # puzzle has one start point at (0, 0)
  "ends": [4, 4, 4, 0], # puzzle has two end points, at (4, 4) and (4, 0)

  # All remaining entries are optional

  # Breaks are line segments that are not traversable
  "breaks": [
    [1, 0, 1, 1]    # this means line segment (1, 0) -> (1, 1) is broken
  ],

  # This puzzle has a black segregator symbol at (2, 2) and a white one at
  # (2, 3)
  "segregators": [
    [2, 2, "black"],
    [2, 3, "white"]
  ],

  # This puzzle has a black star symbol at (0, 0)
  "stars": [
    [0, 0, "black"]
  ],

  # This puzzle has a triomino at (3, 3) with this shape:
  #
  # OO
  # .O
  #
  "polyominoes": [
    [3, 3, 0, 0, -1, 1, 0, 1]
  ]
}
```

## License

MIT

## AI Usage

No
