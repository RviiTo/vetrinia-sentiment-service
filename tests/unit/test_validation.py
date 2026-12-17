import pytest
from pydantic import ValidationError

from app.config import MAX_REVIEW_LENGTH
from app.schemas import ReviewRequest


def test_valid_review_is_accepted():
    assert ReviewRequest(review="Great product").review == "Great product"


@pytest.mark.parametrize("value", ["", "   "])
def test_blank_review_is_rejected(value):
    with pytest.raises(ValidationError):
        ReviewRequest(review=value)


def test_missing_review_is_rejected():
    with pytest.raises(ValidationError):
        ReviewRequest()


def test_too_long_review_is_rejected():
    with pytest.raises(ValidationError):
        ReviewRequest(review="a" * (MAX_REVIEW_LENGTH + 1))
