from src.windows_mcp.executors.fake import FakeWindowsExecutor
from src.windows_mcp.executors.operations import WindowsOperation


def test_benign_profile_has_no_suspicious_artifacts():
    executor = FakeWindowsExecutor(profile="benign")

    tasks = executor.execute(
        "LAB-PC",
        WindowsOperation.SCHEDULED_TASKS,
        {},
    )
    startup = executor.execute(
        "LAB-PC",
        WindowsOperation.STARTUP_ENTRIES,
        {},
    )
    network = executor.execute(
        "LAB-PC",
        WindowsOperation.NETWORK_CONNECTIONS,
        {},
    )

    assert tasks.tasks == []
    assert startup.entries == []
    assert network.connections == []


def test_default_profile_remains_suspicious():
    executor = FakeWindowsExecutor()

    tasks = executor.execute(
        "LAB-PC",
        WindowsOperation.SCHEDULED_TASKS,
        {},
    )
    startup = executor.execute(
        "LAB-PC",
        WindowsOperation.STARTUP_ENTRIES,
        {},
    )
    network = executor.execute(
        "LAB-PC",
        WindowsOperation.NETWORK_CONNECTIONS,
        {},
    )

    assert len(tasks.tasks) == 1
    assert len(startup.entries) == 1
    assert len(network.connections) == 1