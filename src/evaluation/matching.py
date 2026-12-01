from typing import Any


def contains_expected(
    actual: Any,
    expected: Any,
) -> bool:
    """
    Returns True when actual data contains the expected structure.
    Extra fields and list items in actual data are allowed.
    """

    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False

        return all(
            key in actual
            and contains_expected(actual[key], expected_value)
            for key, expected_value in expected.items()
        )

    if isinstance(expected, list):
        if not isinstance(actual, list):
            return False

        return all(
            any(
                contains_expected(actual_item, expected_item)
                for actual_item in actual
            )
            for expected_item in expected
        )

    return actual == expected