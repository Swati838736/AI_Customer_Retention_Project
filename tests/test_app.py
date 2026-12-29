"""Interface smoke tests using Streamlit's AppTest harness.

These tests execute the real ``app.py`` script, so they catch import errors,
page-level exceptions and navigation regressions without a browser.
"""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"

PAGES = [
    "Overview Dashboard",
    "Customer Insights",
    "Predict Churn Risk",
    "Model Evaluation",
    "Model Card",
    "Dataset Explorer",
]


def _run_app():
    return AppTest.from_file(str(APP_PATH), default_timeout=120).run()


def test_app_starts_without_exception():
    at = _run_app()
    assert not at.exception
    assert at.title[0].value.startswith("AI-Powered Customer Intelligence")


def test_navigation_contains_all_pages():
    at = _run_app()
    assert at.sidebar.radio[0].options == PAGES


def test_every_page_renders_without_exception():
    at = _run_app()
    for page in PAGES:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, f"{page} raised: {at.exception}"


def test_prediction_form_returns_a_probability():
    at = _run_app()
    at.sidebar.radio[0].set_value("Predict Churn Risk").run()
    submit = [button for button in at.button if "Predict" in button.label][0]
    submit.click().run()
    assert not at.exception
    assert any("churn probability" in metric.label.lower() for metric in at.metric)
