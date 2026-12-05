from uuid import UUID

import pytest

from dbresilience.transfers import MAX_BIGINT, Rejected, validate

KEY = "12345678-1234-5678-1234-567812345678"


@pytest.mark.parametrize(
    "source,destination,amount",
    [
        (0, 2, 10),
        (-1, 2, 10),
        (True, 2, 10),
        (1.0, 2, 10),
        (MAX_BIGINT + 1, 2, 10),
        (1, 0, 10),
        (1, -2, 10),
        (1, False, 10),
        (1, 1, 10),
        (1, 2, 0),
        (1, 2, -1),
        (1, 2, True),
        (1, 2, 1.5),
        (1, 2, "10"),
        (1, 2, MAX_BIGINT + 1),
    ],
)
def test_reject_invalid_inputs(source, destination, amount):
    with pytest.raises(Rejected):
        validate(source, destination, amount, KEY)


@pytest.mark.parametrize("key", ["", "not-a-uuid", None, 42, b"invalid"])
def test_reject_invalid_uuid(key):
    with pytest.raises(Rejected):
        validate(1, 2, 1, key)


@pytest.mark.parametrize("amount", [1, MAX_BIGINT])
def test_exact_bigint_boundary(amount):
    assert validate(1, 2, amount, KEY) == UUID(KEY)


def test_uuid_object_is_supported():
    assert validate(1, 2, 1, UUID(KEY)) == UUID(KEY)
