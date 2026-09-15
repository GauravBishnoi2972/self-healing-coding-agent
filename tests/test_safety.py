from app.safety import validate_code


def test_allows_plain_function() -> None:
    assert validate_code("def add(a, b):\n    return a + b\n").allowed


def test_blocks_subprocess() -> None:
    decision = validate_code("import subprocess\nsubprocess.run(['whoami'])")
    assert not decision.allowed
    assert "Blocked import" in decision.reason


def test_blocks_file_write() -> None:
    decision = validate_code("open('secret.txt', 'w')")
    assert not decision.allowed
    assert "Blocked call" in decision.reason

