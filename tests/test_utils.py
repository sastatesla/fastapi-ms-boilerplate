import pytest

from app.utils.generators import generate_code, generate_otp, generate_referral_id
from app.utils.pagination import PaginationParams, paginate


def test_generate_otp() -> None:
    otp = generate_otp(6)
    assert len(otp) == 6
    assert otp.isdigit()


def test_generate_otp_invalid_length() -> None:
    with pytest.raises(ValueError):
        generate_otp(0)


def test_generate_code_and_referral() -> None:
    sku = generate_code("sku", length=6)
    assert sku.startswith("SKU-")
    assert len(sku) == 10

    ref = generate_referral_id(8)
    assert ref.startswith("REF-")
    assert len(ref) == 12


def test_paginate() -> None:
    result = paginate([1, 2, 3, 4, 5], PaginationParams(page=2, limit=2))
    assert result.items == [3, 4]
    assert result.total == 5
    assert result.total_pages == 3
