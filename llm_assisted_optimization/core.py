"""Core utilities for llm_assisted_optimization.

This module contains a tiny example function `optimize` that demonstrates
how consumers of the library can call into the package. Replace the body
with your real optimization logic.
"""
from typing import Callable, Iterable, Any


def optimize(data: Iterable[Any], scorer: Callable[[Any], float]) -> Any:
    """Return the item from `data` with the highest `scorer` value.

    This is a simple, well-documented example and a common pattern for
    optimization helpers.

    Args:
        data: An iterable of candidates.
        scorer: A function that maps a candidate to a numeric score.

    Returns:
        The candidate with the highest score. If `data` is empty, raises
        `ValueError`.
    """
    best = None
    best_score = None
    for item in data:
        score = scorer(item)
        if best is None or score > best_score:
            best = item
            best_score = score
    if best is None:
        raise ValueError("optimize() called with empty data")
    return best



# consider simple example, 
# cars from a web page

# cheapest car
# secondary criteria 
# must have constraints
# error bars later

# mine to extract parameters


# why do we need this

# can always search

# but assume we cant trust the outputs of llms

# ask what do you want to do

# create a function you can evaluate 

# generate a loss function # assume output
# or define a loss function


# search options you can plug into it


# if there are missing arguments


# ask the llm to fill them in

# score results into a table with sources


