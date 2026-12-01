from src.evaluation.matching import contains_expected


def test_contains_expected_matches_nested_partial_structure():
    actual = {
        "target": "LAB-PC",
        "tasks": [
            {
                "task_name": "UpdateTelemetry",
                "task_path": "\\",
                "state": "Ready",
                "enabled": True,
                "actions": [
                    {
                        "execute": r"C:\Program Files\Example\update-helper.exe",
                        "arguments": "--background",
                    }
                ],
            }
        ],
    }

    expected = {
        "tasks": [
            {
                "task_name": "UpdateTelemetry",
                "enabled": True,
                "actions": [
                    {
                        "execute": r"C:\Program Files\Example\update-helper.exe",
                    }
                ],
            }
        ],
    }

    assert contains_expected(actual, expected) is True


def test_contains_expected_matches_item_among_extra_list_items():
    actual = {
        "connections": [
            {
                "remote_address": "198.51.100.10",
                "remote_port": 80,
                "pid": 1000,
            },
            {
                "remote_address": "203.0.113.50",
                "remote_port": 443,
                "pid": 4820,
                "process_name": "update-helper.exe",
            },
        ]
    }

    expected = {
        "connections": [
            {
                "remote_address": "203.0.113.50",
                "remote_port": 443,
                "pid": 4820,
            }
        ]
    }

    assert contains_expected(actual, expected) is True


def test_contains_expected_rejects_missing_expected_field():
    actual = {
        "name": "update-helper.exe",
    }

    expected = {
        "name": "update-helper.exe",
        "pid": 4820,
    }

    assert contains_expected(actual, expected) is False


def test_contains_expected_rejects_different_scalar_value():
    actual = {
        "name": "update-helper.exe",
        "pid": 9999,
    }

    expected = {
        "name": "update-helper.exe",
        "pid": 4820,
    }

    assert contains_expected(actual, expected) is False