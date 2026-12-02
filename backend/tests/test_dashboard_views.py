import pytest
from pydantic import ValidationError

from app.api.dashboard import DashboardViewInput


def test_dashboard_layout_accepts_known_unique_widgets():
    view = DashboardViewInput(name="Operations", widgets=["kpis", "pipeline"])
    assert view.widgets == ["kpis", "pipeline"]
    assert view.is_shared is False


@pytest.mark.parametrize("widgets", [["unknown"], ["kpis", "kpis"]])
def test_dashboard_layout_rejects_unknown_or_duplicate_widgets(widgets):
    with pytest.raises(ValidationError):
        DashboardViewInput(name="Invalid", widgets=widgets)
