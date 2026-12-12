"""Unit tests for the activity log."""

from gymshop.services.activity_logger import WARNING, ActivityLogger


def test_log_writes_one_line_per_action(tmp_path):
    logger = ActivityLogger(tmp_path / "logs" / "activity.log")
    logger.log("login", user="client@gymshop.test (#2)", ip="127.0.0.1")
    logger.log("cart_add", user="client@gymshop.test (#2)", ip="127.0.0.1", details={"product_id": 5})

    lines = (tmp_path / "logs" / "activity.log").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2


def test_entries_are_read_newest_first(tmp_path):
    logger = ActivityLogger(tmp_path / "activity.log")
    logger.log("LOGIN", user="admin@gymshop.test (#1)", ip="10.0.0.1")
    logger.log("ORDER_PLACED", user="admin@gymshop.test (#1)", ip="10.0.0.1", details={"order_id": 3})

    entries = logger.read_entries()

    assert [entry["action"] for entry in entries] == ["ORDER_PLACED", "LOGIN"]
    assert entries[0]["ip"] == "10.0.0.1"
    assert entries[0]["details"] == '{"order_id": 3}'


def test_new_lines_and_separators_are_removed(tmp_path):
    logger = ActivityLogger(tmp_path / "activity.log")
    logger.log("LOGIN\nFAKE", user="evil\nuser | admin")

    entry = logger.read_entries()[0]
    assert entry["user"] == "evil user / admin"
    assert entry["action"] == "LOGIN FAKE"


def test_entries_can_be_filtered(tmp_path):
    logger = ActivityLogger(tmp_path / "activity.log")
    logger.log("LOGIN")
    logger.log("LOGIN_FAILED", level=WARNING)
    logger.log("CART_ADD")

    assert len(logger.read_entries(level="warning")) == 1
    assert len(logger.read_entries(search="cart_add")) == 1
    assert len(logger.read_entries(limit=1)) == 1


def test_missing_file_returns_no_entries(tmp_path):
    assert ActivityLogger(tmp_path / "missing.log").read_entries() == []
