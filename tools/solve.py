#!/usr/bin/env python
import argparse
import json
import logging
import sys

from witness_solver.puzzle import Puzzle


def main(args):
    if args.input_file == '-':
        data = json.load(sys.stdin)
    else:
        with open(args.input_file, 'r') as stream:
            data = json.load(stream)
    puzzle = Puzzle.create_from_json(data)
    path = puzzle.solve()
    print(path)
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
        exitcode = 1
    sys.exit(exitcode)
