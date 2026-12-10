"""Provide sort keys that order transport line codes."""

import re
import sys


def metro_line_key(line: str) -> tuple[int, int, str]:
    """Build the sort key of a Metro line.

    Numeric lines sort first by value, then the rest alphabetically.

    Args:
        line: Metro line name.

    Returns:
        Tuple usable as a sort key.
    """
    if line.isdecimal():
        return (0, int(line), "")
    return (1, 0, line)


def cercanias_line_key(line: str) -> tuple[int, str]:
    """Build the sort key of a Cercanias line.

    The numeric part sorts first by value and the remaining suffix breaks
    ties, so 'C4' sorts before 'C4a' and 'C4b'. Lines without digits sort
    last.

    Args:
        line: Cercanias line name, a letter followed by digits and an
            optional suffix.

    Returns:
        Tuple of the numeric part and the suffix that follows it.
    """
    match = re.search(r"[0-9]+", line)
    if match is None:
        return (sys.maxsize, line)
    return (int(match.group()), line[match.end() :])


def bus_line_key(line: str) -> tuple[int, int, str]:
    """Build a sort key placing numeric line codes first.

    Args:
        line: Line code, such as '1', '10' or 'C3'.

    Returns:
        Tuple ordering numeric codes by value before alphabetic ones.
    """
    digits = "".join(char for char in line if char.isdigit())
    letters = "".join(char for char in line if char.isalpha())
    if digits:
        return (0, int(digits), letters)
    return (1, 0, letters)
