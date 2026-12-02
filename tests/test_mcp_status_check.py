import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/mcp_status_check.py"


def check(*command, timeout="30"):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--timeout", timeout, "--", *command], capture_output=True, text=True, timeout=60
    )


def test_a_real_server_answers_with_the_index_state(sample_repo):
    result = check(sys.executable, "-m", "converse_map", "serve", "--repo", str(sample_repo))
    assert result.returncode == 0, result.stderr
    assert result.stdout == "state: missing\n"


def test_a_server_that_exits_at_once_fails():
    result = check(sys.executable, "-c", "pass")
    assert result.returncode == 1 and "closed" in result.stderr


def test_a_line_that_is_not_json_fails_and_quotes_only_that_line():
    result = check(sys.executable, "-c", "import sys; sys.stdin.readline(); print('hello there'); print('second line')")
    assert result.returncode == 1 and "not JSON: hello there" in result.stderr and "second line" not in result.stderr


def test_a_server_that_never_answers_stops_at_the_time_limit():
    result = check(sys.executable, "-c", "import time; time.sleep(30)", timeout="1")
    assert result.returncode == 1 and "did not answer in 1.0 seconds" in result.stderr


def test_notifications_do_not_reset_the_time_limit():
    server = "import time\nwhile True:\n    print('{\"jsonrpc\": \"2.0\", \"method\": \"notifications/message\"}', flush=True)\n    time.sleep(0.2)"
    result = check(sys.executable, "-c", server, timeout="1")
    assert result.returncode == 1 and "did not answer in 1.0 seconds" in result.stderr
