from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


def test_request_progress_is_persisted_and_cleared_on_terminal(tmp_path):
    manager = RequestStateManager(RequestStore(str(tmp_path)))
    request_id = "progress-test"

    manager.create(request_id, "auto", "test task")
    assert manager.update_status(request_id, "queued") is True
    assert manager.update_status(request_id, "running") is True

    assert manager.set_progress(
        request_id,
        "task-a",
        "در حال ساخت پروژه...",
    ) is True
    assert manager.set_progress(
        request_id,
        "task-b",
        "در حال اجرای تست‌ها...",
    ) is True

    state = manager.get(request_id)
    assert state["progress"] == [
        {"id": "task-a", "label": "در حال ساخت پروژه..."},
        {"id": "task-b", "label": "در حال اجرای تست‌ها..."},
    ]

    assert manager.set_progress(
        request_id,
        "task-a",
        "در حال ساخت پروژه...",
        active=False,
    ) is True
    assert manager.get(request_id)["progress"] == [
        {"id": "task-b", "label": "در حال اجرای تست‌ها..."},
    ]

    assert manager.set_response(
        request_id,
        {"success": True, "status": "completed"},
    ) is True
    assert manager.get(request_id)["progress"] == []
