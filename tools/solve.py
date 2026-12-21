#!/usr/bin/env python
import argparse
import json
import logging
import sys

from witness_solver.puzzle import Puzzle, get_path_directions


def main(args):
    if args.input_file == '-':
        data = json.load(sys.stdin)
    else:
        with open(args.input_file, 'r') as stream:
            data = json.load(stream)
    puzzle = Puzzle.create_from_json(data)
    path = puzzle.solve()
    if path is None:
        logging.info("No solution found!")
        return 1
    print(path[0])
    print(get_path_directions(path))
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
            '-f', '--input-file', default='-',
            help="Path to input puzzle file, or `-` for STDIN")
    args = parser.parse_args()
    try:
        exitcode = main(args)
    except Exception as e:
        logging.error(e)
        exitcode = 2
    sys.exit(exitcode)
