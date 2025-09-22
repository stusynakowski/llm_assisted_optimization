"""A tiny CLI for the package.

This CLI demonstrates a small entrypoint `llm-opt` that picks the best
item from a hard-coded list using a simple numeric scorer. Replace or
extend as needed.
"""
import argparse
from .core import optimize


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="llm-opt")
    p.add_argument("--items", nargs="*", default=["a", "bb", "ccc"],
                   help="List of items to choose from")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    def scorer(x: str) -> float:
        return float(len(x))

    winner = optimize(args.items, scorer)
    print(winner)


if __name__ == "__main__":
    main()
