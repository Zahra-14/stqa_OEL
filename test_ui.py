
import os
import uuid
from pathlib import Path

import pytest

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException


BASE_URL = "https://automationexercise.com"

EMAIL = os.getenv("AE_EMAIL")
PASSWORD = os.getenv("AE_PASSWORD")


# ==================================================
# COMMON SETUP AND REUSABLE FUNCTIONS
# ==================================================

@pytest.fixture
def driver():

    project_dir = Path(__file__).resolve().parents[1]
    driver_path = project_dir / "drivers" / "chromedriver.exe"

    service = Service(executable_path=str(driver_path))

    browser = webdriver.Chrome(service=service)
    browser.maximize_window()

    yield browser

    browser.quit()


def wait_for(driver, locator, timeout=30):

    return WebDriverWait(
        driver,
        timeout,
        ignored_exceptions=(StaleElementReferenceException,)
    ).until(
        EC.visibility_of_element_located(locator)
    )


def page_text(driver):

    return driver.find_element(By.TAG_NAME, "body").text



def login_user(driver, email=None, password=None):

    email = email or EMAIL
    password = password or PASSWORD

    assert email and password, (
        "Set AE_EMAIL and AE_PASSWORD environment variables."
    )

    driver.get(BASE_URL + "/login")

    wait = WebDriverWait(driver, 40)

    wait.until(
        lambda d: d.execute_script(
            "return document.readyState"
        ) == "complete"
    )

    email_field = wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[data-qa='login-email']")
        )
    )

    password_field = wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[data-qa='login-password']")
        )
    )

    email_field.clear()
    email_field.send_keys(email)

    password_field.clear()
    password_field.send_keys(password)

    login_button = wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "button[data-qa='login-button']")
        )
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        login_button
    )

    # Avoid an advertisement iframe intercepting the click.
    driver.execute_script(
        "arguments[0].click();",
        login_button
    )


def open_products(driver):

    driver.get(BASE_URL + "/products")

    WebDriverWait(driver, 30).until(
        lambda d: d.execute_script(
            "return document.readyState"
        ) == "complete"
    )

    wait_for(
        driver,
        (By.CLASS_NAME, "features_items")
    )

    WebDriverWait(driver, 30).until(
        lambda d: len(
            d.find_elements(
                By.CSS_SELECTOR,
                ".features_items .product-image-wrapper"
            )
        ) > 0
    )


def add_first_product(driver):

    open_products(driver)

    product = wait_for(
        driver,
        (
            By.CSS_SELECTOR,
            ".features_items .product-image-wrapper"
        )
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        product
    )

    add_button = product.find_element(
        By.CSS_SELECTOR,
        ".add-to-cart"
    )

    driver.execute_script(
        "arguments[0].click();",
        add_button
    )

    wait_for(
        driver,
        (By.CLASS_NAME, "modal-content")
    )

    cart_link = wait_for(
        driver,
        (
            By.CSS_SELECTOR,
            ".modal-content a[href='/view_cart']"
        )
    )

    cart_link.click()

    wait_for(
        driver,
        (By.CSS_SELECTOR, ".cart_info")
    )


# ==================================================
# AUTHENTICATION TEST CASES
# ==================================================

# TC01 - Verify Login with Valid Credentials

def test_TC01_verify_login_with_valid_credentials(driver):

    login_user(driver)

    assert WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"),
            "Logged in as"
        )
    )


# TC02 - Verify login with incorrect password

def test_TC02_verify_login_with_incorrect_password(driver):

    assert EMAIL, "Set AE_EMAIL environment variable first."

    login_user(
        driver,
        EMAIL,
        "WrongPassword123"
    )

    assert WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"),
            "Your email or password is incorrect!"
        )
    )


# TC03 - Verify login with unregistered email

def test_TC03_verify_login_with_unregistered_email(driver):

    login_user(
        driver,
        "unregistered_user_98765@example.com",
        "TestPassword123"
    )

    assert WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"),
            "Your email or password is incorrect!"
        )
    )


# TC04 - Verify login with empty fields

def test_TC04_verify_login_with_empty_fields(driver):

    driver.get(BASE_URL + "/login")

    WebDriverWait(driver, 30).until(
        lambda d: d.execute_script(
            "return document.readyState"
        ) == "complete"
    )

    email_field = wait_for(
        driver,
        (By.CSS_SELECTOR, "[data-qa='login-email']")
    )

    password_field = wait_for(
        driver,
        (By.CSS_SELECTOR, "[data-qa='login-password']")
    )

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='login-button']"
    ).click()

    assert email_field.get_attribute("value") == ""
    assert password_field.get_attribute("value") == ""

    assert "/login" in driver.current_url


# TC05 - Verify registration with valid information

def test_TC05_verify_registration_with_valid_information(driver):

    unique_email = (
        f"test_{uuid.uuid4().hex[:10]}@example.com"
    )

    driver.get(BASE_URL + "/login")

    wait_for(
        driver,
        (By.CSS_SELECTOR, "[data-qa='signup-name']")
    )

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='signup-name']"
    ).send_keys("Test User")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='signup-email']"
    ).send_keys(unique_email)

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='signup-button']"
    ).click()

    wait_for(
        driver,
        (By.NAME, "password")
    )

    driver.find_element(
        By.ID, "id_gender2"
    ).click()

    driver.find_element(
        By.NAME, "password"
    ).send_keys("Test@12345")

    Select(
        driver.find_element(By.ID, "days")
    ).select_by_value("10")

    Select(
        driver.find_element(By.ID, "months")
    ).select_by_value("5")

    Select(
        driver.find_element(By.ID, "years")
    ).select_by_value("2000")

    driver.find_element(
        By.ID, "newsletter"
    ).click()

    driver.find_element(
        By.ID, "optin"
    ).click()

    driver.find_element(
        By.ID, "first_name"
    ).send_keys("Test")

    driver.find_element(
        By.ID, "last_name"
    ).send_keys("User")

    driver.find_element(
        By.ID, "company"
    ).send_keys("Test Company")

    driver.find_element(
        By.ID, "address1"
    ).send_keys("Test Street")

    Select(
        driver.find_element(By.ID, "country")
    ).select_by_visible_text("India")

    driver.find_element(
        By.ID, "state"
    ).send_keys("Punjab")

    driver.find_element(
        By.ID, "city"
    ).send_keys("Lahore")

    driver.find_element(
        By.ID, "zipcode"
    ).send_keys("54000")

    driver.find_element(
        By.ID, "mobile_number"
    ).send_keys("03001234567")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='create-account']"
    ).click()

    assert WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"),
            "ACCOUNT CREATED!"
        )
    )


# TC06 - Verify registration using an existing email

def test_TC06_verify_registration_using_existing_email(driver):

    assert EMAIL, "Set AE_EMAIL environment variable first."

    driver.get(BASE_URL + "/login")

    wait_for(
        driver,
        (By.CSS_SELECTOR, "[data-qa='signup-name']")
    )

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='signup-name']"
    ).send_keys("Test User")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='signup-email']"
    ).send_keys(EMAIL)

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='signup-button']"
    ).click()

    assert WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"),
            "Email Address already exist!"
        )
    )


# TC07 - Verify user logout

def test_TC07_verify_user_logout(driver):

    login_user(driver)

    assert "Logged in as" in page_text(driver)

    driver.find_element(
        By.CSS_SELECTOR,
        "a[href='/logout']"
    ).click()

    assert "/login" in driver.current_url

    assert "Login to your account" in page_text(driver)


# ==================================================
# PRODUCTS TEST CASES
# ==================================================

# TC08 - Verify all products are displayed

def test_TC08_verify_all_products_are_displayed(driver):

    open_products(driver)

    products = driver.find_elements(
        By.CSS_SELECTOR,
        ".features_items .product-image-wrapper"
    )

    assert len(products) > 0


# TC09 - Verify product details

def test_TC09_verify_product_details(driver):

    open_products(driver)

    first_product = wait_for(
        driver,
        (
            By.CSS_SELECTOR,
            ".features_items .product-image-wrapper"
        )
    )

    first_product.find_element(
        By.CSS_SELECTOR,
        "a[href*='/product_details/']"
    ).click()

    details = wait_for(
        driver,
        (By.CSS_SELECTOR, ".product-information")
    ).text

    assert "Rs." in details
    assert "Availability:" in details
    assert "Condition:" in details
    assert "Brand:" in details


# TC10 - Search for an existing product

def test_TC10_search_for_an_existing_product(driver):

    open_products(driver)

    search_box = wait_for(
        driver,
        (By.ID, "search_product")
    )

    search_box.send_keys("Blue Top")

    driver.find_element(
        By.ID,
        "submit_search"
    ).click()

    wait_for(
        driver,
        (By.CLASS_NAME, "features_items")
    )

    assert "SEARCHED PRODUCTS" in page_text(driver)
    assert "Blue Top" in page_text(driver)


# TC11 - Search for a nonexistent product

def test_TC11_search_for_a_nonexistent_product(driver):

    open_products(driver)

    search_box = wait_for(
        driver,
        (By.ID, "search_product")
    )

    search_box.send_keys("NonexistentProduct98765")

    driver.find_element(
        By.ID,
        "submit_search"
    ).click()

    wait_for(
        driver,
        (By.CLASS_NAME, "features_items")
    )

    products = driver.find_elements(
        By.CSS_SELECTOR,
        ".features_items .product-image-wrapper"
    )

    assert "SEARCHED PRODUCTS" in page_text(driver)
    assert len(products) == 0


# ==================================================
# CART TEST CASES
# ==================================================

# TC12 - Verify adding a product to the cart

def test_TC12_verify_adding_a_product_to_the_cart(driver):

    add_first_product(driver)

    cart_products = driver.find_elements(
        By.CSS_SELECTOR,
        ".cart_info .cart_description"
    )

    assert len(cart_products) > 0


# TC13 - Verify removing a product from the cart

def test_TC13_verify_removing_a_product_from_the_cart(driver):

    add_first_product(driver)

    delete_button = wait_for(
        driver,
        (By.CSS_SELECTOR, ".cart_quantity_delete")
    )

    delete_button.click()

    assert WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"),
            "Cart is empty!"
        )
    )


# TC14 - Verify product quantity in cart

def test_TC14_verify_product_quantity_in_cart(driver):

    open_products(driver)

    first_product = wait_for(
        driver,
        (
            By.CSS_SELECTOR,
            ".features_items .product-image-wrapper"
        )
    )

    first_product.find_element(
        By.CSS_SELECTOR,
        "a[href*='/product_details/']"
    ).click()

    quantity = wait_for(
        driver,
        (By.ID, "quantity")
    )

    quantity.clear()
    quantity.send_keys("4")

    driver.find_element(
        By.CSS_SELECTOR,
        "button.cart"
    ).click()

    wait_for(
        driver,
        (By.CLASS_NAME, "modal-content")
    )

    driver.find_element(
        By.CSS_SELECTOR,
        ".modal-content a[href='/view_cart']"
    ).click()

    cart_quantity = wait_for(
        driver,
        (By.CSS_SELECTOR, ".cart_quantity button")
    )

    assert cart_quantity.text == "4"


# ==================================================
# OTHER FUNCTIONALITY TEST CASES
# ==================================================

# TC15 - Verify Contact Us form submission

def test_TC15_verify_contact_us_form_submission(driver):

    driver.get(BASE_URL + "/contact_us")

    wait_for(
        driver,
        (By.CSS_SELECTOR, "[data-qa='name']")
    )

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='name']"
    ).send_keys("Test User")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='email']"
    ).send_keys("testuser@example.com")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='subject']"
    ).send_keys("Testing Contact Form")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='message']"
    ).send_keys("This is an automated test message.")

    driver.find_element(
        By.CSS_SELECTOR,
        "[data-qa='submit-button']"
    ).click()

    alert = WebDriverWait(driver, 10).until(
        EC.alert_is_present()
    )

    alert.accept()

    success_message = wait_for(
        driver,
        (By.CSS_SELECTOR, ".status.alert-success")
    )

    assert (
        "Success! Your details have been submitted successfully."
        in success_message.text
    )


# TC16 - Verify subscription using a valid email

def test_TC16_verify_subscription_using_a_valid_email(driver):

    driver.get(BASE_URL)

    unique_email = (
        f"subscriber_{uuid.uuid4().hex[:8]}@example.com"
    )

    email_field = wait_for(
        driver,
        (By.ID, "susbscribe_email")
    )

    email_field.send_keys(unique_email)

    driver.find_element(
        By.ID,
        "subscribe"
    ).click()

    success = wait_for(
        driver,
        (By.CSS_SELECTOR, ".alert-success")
    )

    assert (
        "You have been successfully subscribed!"
        in success.text
    )


# TC17 - Verify product category navigation


def test_TC17_verify_product_category_navigation(driver):

    # Open the products page where categories are displayed.
    driver.get(BASE_URL + "/products")

    wait = WebDriverWait(driver, 30)

    wait.until(
        EC.presence_of_element_located(
            (By.CLASS_NAME, "features_items")
        )
    )

    # Find and expand the Women category.
    women_category = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//a[@href='#Women']")
        )
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        women_category
    )

    driver.execute_script(
        "arguments[0].click();",
        women_category
    )

    # Select the Tops subcategory.
    tops_category = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//a[@href='/category_products/2']")
        )
    )

    driver.execute_script(
        "arguments[0].click();",
        tops_category
    )

    # Verify the category page.
    wait.until(
        EC.url_contains("/category_products/2")
    )

    assert "WOMEN - TOPS PRODUCTS" in page_text(driver)


# TC18 - Verify product review submission

def test_TC18_verify_product_review_submission(driver):

    open_products(driver)

    first_product = wait_for(
        driver,
        (
            By.CSS_SELECTOR,
            ".features_items .product-image-wrapper"
        )
    )

    first_product.find_element(
        By.CSS_SELECTOR,
        "a[href*='/product_details/']"
    ).click()

    wait_for(
        driver,
        (By.ID, "name")
    )

    driver.find_element(
        By.ID,
        "name"
    ).send_keys("Test User")

    driver.find_element(
        By.ID,
        "email"
    ).send_keys("testuser@example.com")

    driver.find_element(
        By.ID,
        "review"
    ).send_keys(
        "This product is good. Automated review test."
    )

    driver.find_element(
        By.ID,
        "button-review"
    ).click()

    success = wait_for(
        driver,
        (By.CSS_SELECTOR, ".alert-success")
    )

    assert "Thank you for your review." in success.text
