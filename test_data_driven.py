import csv
import os
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


BASE_URL = "https://automationexercise.com"


# Read test data from CSV file
def read_login_data():

    csv_path = (
        Path(__file__).resolve().parent
        / "test_data"
        / "login_data.csv"
    )

    with open(csv_path, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return list(reader)


# Set up Chrome browser
@pytest.fixture
def driver():

    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    # GitHub Actions (Linux)
    if os.getenv("GITHUB_ACTIONS") == "true":

        browser = webdriver.Chrome(options=options)

    # Local Windows system
    else:

        driver_path = (
            Path(__file__).resolve().parent
            / "drivers"
            / "chromedriver.exe"
        )

        service = Service(str(driver_path))

        browser = webdriver.Chrome(
            service=service,
            options=options
        )

    yield browser

    browser.quit()


# Data-driven login test
@pytest.mark.parametrize("test_data", read_login_data())
def test_login_with_csv_data(driver, test_data):

    # Open login page
    driver.get(BASE_URL + "/login")

    wait = WebDriverWait(driver, 30)

    # Enter email from CSV
    email_field = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "input[data-qa='login-email']")
        )
    )

    email_field.send_keys(test_data["email"])

    # Enter password from CSV
    password_field = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "input[data-qa='login-password']")
        )
    )

    password_field.send_keys(test_data["password"])

    # Click login button
    login_button = wait.until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "button[data-qa='login-button']")
        )
    )

    driver.execute_script(
        "arguments[0].click();",
        login_button
    )

    # Verify expected error message
    error_message = wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[contains(text(), 'Your email or password')]")
        )
    )

    assert test_data["expected_message"] in error_message.text
