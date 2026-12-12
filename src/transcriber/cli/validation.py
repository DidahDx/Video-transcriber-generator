import argparse
import math


def positive_number(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Enter a positive number.") from exc
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Enter a finite number greater than zero.")
    return number


def nonnegative_number(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Enter a nonnegative number.") from exc
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("Enter a finite number of zero or more.")
    return number


def nonnegative_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Enter a whole number of zero or more.") from exc
    if number < 0:
        raise argparse.ArgumentTypeError("Enter a whole number of zero or more.")
    return number
