import re

from app.tracking import generate_tracking_number


def test_tracking_number_format():
    assert re.fullmatch(r"TH[23456789A-HJ-NP-Z]{12}", generate_tracking_number())


def test_tracking_numbers_are_random():
    assert len({generate_tracking_number() for _ in range(1000)}) == 1000
