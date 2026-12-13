import re

DIGIT_RUN = re.compile(r"[0-9]+")
ONES_AND_TEENS = (
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
)
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def expand_spoken_numbers(word: str) -> str:
    """Expand simple numbers for acoustic matching while keeping display text intact."""
    return DIGIT_RUN.sub(spoken_number, word)


def spoken_number(match: re.Match[str]) -> str:
    digits = match.group()
    if len(digits) > 2:
        return digits
    if len(digits) == 2 and digits.startswith("0"):
        return ONES_AND_TEENS[0] + ONES_AND_TEENS[int(digits[1])]
    value = int(digits)
    if value < len(ONES_AND_TEENS):
        return ONES_AND_TEENS[value]
    tens, ones = divmod(value, 10)
    return TENS[tens] + (ONES_AND_TEENS[ones] if ones else "")
