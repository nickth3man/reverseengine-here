import pytest

from branddna.validate import ValidationError, validate_report


def test_validate_rejects_missing_required_key() -> None:
    with pytest.raises(ValidationError):
        validate_report({"brand": {"name": "x", "domain": "x.test"}})
