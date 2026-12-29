"""Capture app screenshots for the project workbook evidence.

Requires the Streamlit app to be running, for example:

    streamlit run app.py --server.port 8503

Then run:

    python tools/capture_screenshots.py
"""

from __future__ import annotations

import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "docs" / "screenshots"
URL = "http://localhost:8503"
WAIT_SECONDS = 60


def wait_for_text(driver, text, timeout=WAIT_SECONDS):
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, f"//*[contains(text(), '{text}')]"))
    )


def click_page(driver, page_name):
    def find_label(d):
        for label in d.find_elements(By.TAG_NAME, "label"):
            if label.text.strip() == page_name:
                return label
        return False

    label = WebDriverWait(driver, WAIT_SECONDS).until(find_label)
    driver.execute_script("arguments[0].click();", label)


def click_button(driver, button_text):
    def find_button(d):
        for button in d.find_elements(By.TAG_NAME, "button"):
            if button.text.strip() == button_text:
                return button
        return False

    button = WebDriverWait(driver, WAIT_SECONDS).until(find_button)
    driver.execute_script("arguments[0].click();", button)


def save(driver, name):
    path = OUTPUT_DIR / name
    driver.save_screenshot(str(path))
    print(f"saved {path.name}")


def scroll_main(driver, pixels):
    driver.execute_script(
        "const el = document.querySelector('[data-testid=\"stMain\"]');"
        "if (el) { el.scrollTop = arguments[0]; }",
        pixels,
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1500,1300")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--hide-scrollbars")

    driver = webdriver.Chrome(options=options)
    try:
        driver.get(URL)
        wait_for_text(driver, "Customer KPI Dashboard")
        wait_for_text(driver, "29.23%")
        wait_for_text(driver, "Growth")
        time.sleep(2.0)
        save(driver, "01_overview_dashboard.png")

        click_page(driver, "Customer Insights")
        wait_for_text(driver, "Customer-level and segment-level insights")
        wait_for_text(driver, "Churn rate by")
        time.sleep(2.0)
        save(driver, "02_customer_insights_segment.png")

        scroll_main(driver, 900)
        time.sleep(2.0)
        save(driver, "03_customer_insights_risk_indicator.png")

        click_page(driver, "Predict Churn Risk")
        wait_for_text(driver, "Predict churn risk for a customer")
        time.sleep(2.0)
        save(driver, "04_predict_form.png")

        click_button(driver, "Predict churn risk")
        wait_for_text(driver, "Estimated churn probability")
        time.sleep(2.0)
        save(driver, "05_predict_result.png")

        click_page(driver, "Model Evaluation")
        wait_for_text(driver, "Held-out test-set evaluation")
        wait_for_text(driver, "0.690")
        wait_for_text(driver, "Threshold trade-off")
        time.sleep(2.0)
        save(driver, "06_model_evaluation_metrics.png")

        scroll_main(driver, 900)
        time.sleep(2.0)
        save(driver, "07_model_evaluation_threshold_and_importance.png")

        click_page(driver, "Model Card")
        wait_for_text(driver, "Known limitations")
        time.sleep(2.0)
        save(driver, "08_model_card.png")

        click_page(driver, "Dataset Explorer")
        wait_for_text(driver, "Data dictionary")
        wait_for_text(driver, "Missing values by column")
        time.sleep(2.0)
        save(driver, "09_dataset_explorer.png")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
