import os
import uuid
from pathlib import Path

import pytest

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)


BASE_URL = "https://automationexercise.com"

EMAIL = "zahrakazmi827@gmail.com"
PASSWORD = "Ali"


# ==================================================
# COMMON SETUP AND REUSABLE FUNCTIONS
# ==================================================

@pytest.fixture
def driver():
    options = Options()
    options.page_load_strategy = "eager"
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-popup-blocking")

    if os.getenv("HEADLESS", "").lower() in {"1", "true", "yes"}:
        options.add_argument("--headless=new")

    project_dir = Path(__file__).resolve().parents[1]
    driver_path = project_dir / "drivers" / "chromedriver.exe"

    if driver_path.exists():
        service = Service(executable_path=str(driver_path))
        browser = webdriver.Chrome(service=service, options=options)
    else:
        browser = webdriver.Chrome(options=options)

    browser.maximize_window()
    browser.set_page_load_timeout(60)

    yield browser

    try:
        browser.quit()
    except WebDriverException:
        pass


def dismiss_ads(driver):
    """Remove ad iframes and overlays that intercept clicks on automationexercise.com."""
    try:
        driver.execute_script(
            """
            const selectors = [
                'iframe[id^="aswift_"]',
                'iframe[id^="google_ads_iframe"]',
                'ins.adsbygoogle',
                '#ad_position_box',
                '.grippy-host'
            ];
            for (const sel of selectors) {
                document.querySelectorAll(sel).forEach(el => el.remove());
            }
            """
        )
    except WebDriverException:
        pass


def wait_for(driver, locator, timeout=40):
    return WebDriverWait(
        driver,
        timeout,
        ignored_exceptions=(StaleElementReferenceException,),
    ).until(
        EC.visibility_of_element_located(locator)
    )


def wait_for_text(driver, text, timeout=30, case_insensitive=False):
    target = text.upper() if case_insensitive else text

    def _predicate(d):
        try:
            body = d.find_element(By.TAG_NAME, "body").text
            haystack = body.upper() if case_insensitive else body
            return target in haystack
        except StaleElementReferenceException:
            return False

    try:
        return WebDriverWait(driver, timeout).until(_predicate)
    except TimeoutException as exc:
        snippet = page_text(driver).replace("\n", " ")[:400]
        raise AssertionError(
            f"Timed out waiting for text {text!r} at {driver.current_url}. Body snippet: {snippet}"
        ) from exc


def page_text(driver):
    for _ in range(3):
        try:
            return driver.find_element(By.TAG_NAME, "body").text
        except StaleElementReferenceException:
            continue
    return ""


def _is_present_and_displayed(element):
    try:
        return element.is_displayed()
    except StaleElementReferenceException:
        return False


def safe_click(driver, element):
    """Scrolls an element into view, clears ad overlays, and clicks via JS."""
    dismiss_ads(driver)
    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        element,
    )
    WebDriverWait(driver, 15).until(
        lambda d: _is_present_and_displayed(element)
    )
    driver.execute_script("arguments[0].click();", element)


def wait_for_page(driver):
    WebDriverWait(driver, 45).until(
        lambda d: d.execute_script("return document.readyState") in ("interactive", "complete")
    )
    dismiss_ads(driver)


def login_user(driver, email=None, password=None):
    email = EMAIL if email is None else email
    password = PASSWORD if password is None else password

    driver.get(BASE_URL + "/login")
    wait_for_page(driver)

    email_field = WebDriverWait(driver, 40).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[data-qa='login-email']"))
    )
    password_field = WebDriverWait(driver, 40).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[data-qa='login-password']"))
    )

    email_field.clear()
    email_field.send_keys(email)

    password_field.clear()
    password_field.send_keys(password)

    login_button = WebDriverWait(driver, 40).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "button[data-qa='login-button']"))
    )
    safe_click(driver, login_button)
    wait_for_page(driver)


def open_products(driver):
    driver.get(BASE_URL + "/products")
    wait_for_page(driver)

    WebDriverWait(driver, 45).until(
        lambda d: "/products" in d.current_url
    )

    wait_for(driver, (By.CLASS_NAME, "features_items"), timeout=45)

    WebDriverWait(driver, 45).until(
        lambda d: len(
            d.find_elements(By.CSS_SELECTOR, ".features_items .product-image-wrapper")
        ) > 0
    )


def open_first_product_details(driver):
    open_products(driver)

    first_product = wait_for(
        driver,
        (By.CSS_SELECTOR, ".features_items .product-image-wrapper"),
    )
    product_link = first_product.find_element(
        By.CSS_SELECTOR,
        "a[href*='/product_details/']",
    )
    safe_click(driver, product_link)
    wait_for_page(driver)

    wait_for(driver, (By.CSS_SELECTOR, ".product-information"), timeout=40)


def add_first_product(driver):
    open_products(driver)

    product = wait_for(
        driver,
        (By.CSS_SELECTOR, ".features_items .product-image-wrapper"),
    )
    add_button = product.find_element(By.CSS_SELECTOR, ".add-to-cart")
    safe_click(driver, add_button)

    wait_for(driver, (By.CLASS_NAME, "modal-content"))

    cart_link = wait_for(
        driver,
        (By.CSS_SELECTOR, ".modal-content a[href='/view_cart']"),
    )
    safe_click(driver, cart_link)
    wait_for_page(driver)

    wait_for(driver, (By.CSS_SELECTOR, ".cart_info"))


# ==================================================
# AUTHENTICATION TEST CASES
# ==================================================

# TC01 - Verify Login with Valid Credentials

def test_TC01_verify_login_with_valid_credentials(driver):
    login_user(driver)
    assert wait_for_text(driver, "Logged in as", timeout=30)


# TC02 - Verify login with incorrect password

def test_TC02_verify_login_with_incorrect_password(driver):
    login_user(driver, EMAIL, "WrongPassword123")
    assert wait_for_text(driver, "Your email or password is incorrect!", timeout=30)


# TC03 - Verify login with unregistered email

def test_TC03_verify_login_with_unregistered_email(driver):
    login_user(driver, "unregistered_user_98765@example.com", "TestPassword123")
    assert wait_for_text(driver, "Your email or password is incorrect!", timeout=30)


# TC04 - Verify login with empty fields

def test_TC04_verify_login_with_empty_fields(driver):
    driver.get(BASE_URL + "/login")
    wait_for_page(driver)

    email_field = wait_for(driver, (By.CSS_SELECTOR, "[data-qa='login-email']"))
    password_field = wait_for(driver, (By.CSS_SELECTOR, "[data-qa='login-password']"))
    login_button = wait_for(driver, (By.CSS_SELECTOR, "[data-qa='login-button']"))

    safe_click(driver, login_button)

    assert email_field.get_attribute("value") == ""
    assert password_field.get_attribute("value") == ""
    assert "/login" in driver.current_url


# TC05 - Verify registration with valid information

def test_TC05_verify_registration_with_valid_information(driver):
    unique_email = f"test_{uuid.uuid4().hex[:10]}@example.com"

    driver.get(BASE_URL + "/login")
    wait_for_page(driver)

    wait_for(driver, (By.CSS_SELECTOR, "[data-qa='signup-name']")).send_keys("Test User")
    driver.find_element(By.CSS_SELECTOR, "[data-qa='signup-email']").send_keys(unique_email)

    signup_button = driver.find_element(By.CSS_SELECTOR, "[data-qa='signup-button']")
    safe_click(driver, signup_button)

    wait_for(driver, (By.NAME, "password"))

    safe_click(driver, driver.find_element(By.ID, "id_gender2"))
    driver.find_element(By.NAME, "password").send_keys("Test@12345")

    Select(driver.find_element(By.ID, "days")).select_by_value("10")
    Select(driver.find_element(By.ID, "months")).select_by_value("5")
    Select(driver.find_element(By.ID, "years")).select_by_value("2000")

    safe_click(driver, driver.find_element(By.ID, "newsletter"))
    safe_click(driver, driver.find_element(By.ID, "optin"))

    driver.find_element(By.ID, "first_name").send_keys("Test")
    driver.find_element(By.ID, "last_name").send_keys("User")
    driver.find_element(By.ID, "company").send_keys("Test Company")
    driver.find_element(By.ID, "address1").send_keys("Test Street")

    Select(driver.find_element(By.ID, "country")).select_by_visible_text("India")

    driver.find_element(By.ID, "state").send_keys("Punjab")
    driver.find_element(By.ID, "city").send_keys("Lahore")
    driver.find_element(By.ID, "zipcode").send_keys("54000")
    driver.find_element(By.ID, "mobile_number").send_keys("03001234567")

    create_button = driver.find_element(By.CSS_SELECTOR, "[data-qa='create-account']")
    safe_click(driver, create_button)

    assert wait_for_text(driver, "ACCOUNT CREATED!", timeout=30, case_insensitive=True)


# TC06 - Verify registration using an existing email

def test_TC06_verify_registration_using_existing_email(driver):
    driver.get(BASE_URL + "/login")
    wait_for_page(driver)

    wait_for(driver, (By.CSS_SELECTOR, "[data-qa='signup-name']")).send_keys("Test User")
    driver.find_element(By.CSS_SELECTOR, "[data-qa='signup-email']").send_keys(EMAIL)

    signup_button = driver.find_element(By.CSS_SELECTOR, "[data-qa='signup-button']")
    safe_click(driver, signup_button)

    assert wait_for_text(driver, "Email Address already exist!", timeout=30)


# TC07 - Verify user logout

def test_TC07_verify_user_logout(driver):
    login_user(driver)
    assert wait_for_text(driver, "Logged in as", timeout=30)

    logout_button = wait_for(driver, (By.CSS_SELECTOR, "a[href='/logout']"))
    safe_click(driver, logout_button)

    WebDriverWait(driver, 30).until(EC.url_contains("/login"))
    assert "Login to your account" in page_text(driver)


# ==================================================
# PRODUCTS TEST CASES
# ==================================================

# TC08 - Verify all products are displayed

def test_TC08_verify_all_products_are_displayed(driver):
    open_products(driver)
    products = driver.find_elements(By.CSS_SELECTOR, ".features_items .product-image-wrapper")
    assert len(products) > 0


# TC09 - Verify product details

def test_TC09_verify_product_details(driver):
    open_first_product_details(driver)

    details = wait_for(driver, (By.CSS_SELECTOR, ".product-information")).text
    assert "Rs." in details
    assert "Availability:" in details
    assert "Condition:" in details
    assert "Brand:" in details


# TC10 - Search for an existing product

def test_TC10_search_for_an_existing_product(driver):
    open_products(driver)

    search_box = wait_for(driver, (By.ID, "search_product"))
    search_box.clear()
    search_box.send_keys("Blue Top")

    search_button = driver.find_element(By.ID, "submit_search")
    safe_click(driver, search_button)

    assert wait_for_text(driver, "SEARCHED PRODUCTS", timeout=40, case_insensitive=True)
    assert "blue top" in page_text(driver).lower()


# TC11 - Search for a nonexistent product

def test_TC11_search_for_a_nonexistent_product(driver):
    open_products(driver)

    search_box = wait_for(driver, (By.ID, "search_product"))
    search_box.clear()
    search_box.send_keys("NonexistentProduct98765")

    search_button = driver.find_element(By.ID, "submit_search")
    safe_click(driver, search_button)

    assert wait_for_text(driver, "SEARCHED PRODUCTS", timeout=40, case_insensitive=True)

    WebDriverWait(driver, 20).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, ".features_items .product-image-wrapper")) == 0
    )


# ==================================================
# CART TEST CASES
# ==================================================

# TC12 - Verify adding a product to the cart

def test_TC12_verify_adding_a_product_to_the_cart(driver):
    add_first_product(driver)
    cart_products = driver.find_elements(By.CSS_SELECTOR, ".cart_info .cart_description")
    assert len(cart_products) > 0


# TC13 - Verify removing a product from the cart

def test_TC13_verify_removing_a_product_from_the_cart(driver):
    add_first_product(driver)

    delete_button = wait_for(driver, (By.CSS_SELECTOR, ".cart_quantity_delete"))
    safe_click(driver, delete_button)

    WebDriverWait(driver, 30).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "#cart_info_table tbody tr")) == 0
    )
    assert wait_for_text(driver, "Cart is empty!", timeout=30)


# TC14 - Verify product quantity in cart

def test_TC14_verify_product_quantity_in_cart(driver):
    open_first_product_details(driver)

    quantity = wait_for(driver, (By.ID, "quantity"))
    quantity.clear()
    quantity.send_keys("4")

    add_button = wait_for(driver, (By.CSS_SELECTOR, "button.cart"))
    safe_click(driver, add_button)

    wait_for(driver, (By.CLASS_NAME, "modal-content"))

    cart_link = wait_for(
        driver,
        (By.CSS_SELECTOR, ".modal-content a[href='/view_cart']"),
    )
    safe_click(driver, cart_link)
    wait_for_page(driver)

    cart_quantity = wait_for(driver, (By.CSS_SELECTOR, ".cart_quantity button"))
    assert cart_quantity.text.strip() == "4"


# ==================================================
# OTHER FUNCTIONALITY TEST CASES
# ==================================================

# TC15 - Verify Contact Us form submission

def test_TC15_verify_contact_us_form_submission(driver):
    driver.get(BASE_URL + "/contact_us")
    wait_for_page(driver)

    wait_for(driver, (By.CSS_SELECTOR, "[data-qa='name']")).send_keys("Test User")
    driver.find_element(By.CSS_SELECTOR, "[data-qa='email']").send_keys("testuser@example.com")
    driver.find_element(By.CSS_SELECTOR, "[data-qa='subject']").send_keys("Testing Contact Form")
    driver.find_element(By.CSS_SELECTOR, "[data-qa='message']").send_keys(
        "This is an automated test message."
    )

    submit_button = driver.find_element(By.CSS_SELECTOR, "[data-qa='submit-button']")
    safe_click(driver, submit_button)

    alert = WebDriverWait(driver, 15).until(EC.alert_is_present())
    alert.accept()

    success_message = wait_for(driver, (By.CSS_SELECTOR, ".status.alert-success"))
    assert "Success! Your details have been submitted successfully." in success_message.text


# TC16 - Verify subscription using a valid email

def test_TC16_verify_subscription_using_a_valid_email(driver):
    driver.get(BASE_URL)
    wait_for_page(driver)

    unique_email = f"subscriber_{uuid.uuid4().hex[:8]}@example.com"

    email_locators = [(By.ID, "susbscribe_email"), (By.ID, "subscribe_email")]
    email_field = None
    for loc in email_locators:
        try:
            email_field = wait_for(driver, loc, timeout=15)
            break
        except TimeoutException:
            continue

    assert email_field is not None, "Subscription email input was not found."

    email_field.clear()
    email_field.send_keys(unique_email)

    subscribe_button = wait_for(driver, (By.ID, "subscribe"))
    safe_click(driver, subscribe_button)

    success = wait_for(driver, (By.CSS_SELECTOR, ".alert-success"), timeout=30)
    assert "You have been successfully subscribed!" in success.text


# TC17 - Verify product category navigation

def test_TC17_verify_product_category_navigation(driver):
    driver.get(BASE_URL + "/products")
    wait_for_page(driver)
    wait_for(driver, (By.CLASS_NAME, "features_items"))

    women_category = WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.XPATH, "//a[@href='#Women']"))
    )
    safe_click(driver, women_category)

    wait_for(driver, (By.ID, "Women"), timeout=20)

    tops_category = WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.XPATH, "//a[@href='/category_products/2']"))
    )
    safe_click(driver, tops_category)

    WebDriverWait(driver, 40).until(EC.url_contains("/category_products/2"))
    assert wait_for_text(driver, "WOMEN - TOPS PRODUCTS", timeout=30, case_insensitive=True)


# TC18 - Verify product review submission

def test_TC18_verify_product_review_submission(driver):
    open_first_product_details(driver)

    name_field = wait_for(driver, (By.ID, "name"), timeout=40)
    name_field.send_keys("Test User")

    driver.find_element(By.ID, "email").send_keys("testuser@example.com")
    driver.find_element(By.ID, "review").send_keys("This product is good. Automated review test.")

    review_button = driver.find_element(By.ID, "button-review")
    safe_click(driver, review_button)

    success = wait_for(driver, (By.CSS_SELECTOR, ".alert-success"), timeout=30)
    assert "Thank you for your review." in success.text
