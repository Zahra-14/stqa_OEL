import time
import requests
import pytest

BASE_URL = "https://automationexercise.com/api"


def check_response_time(response):
    """Verify that the API responds within 10 seconds."""
    assert response.elapsed.total_seconds() < 10, (
        f"Response took {response.elapsed.total_seconds():.2f} seconds"
    )


# TC-API-01: Get all products
def test_get_all_products():
    response = requests.get(f"{BASE_URL}/productsList", timeout=20)

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 200
    assert isinstance(data["products"], list)
    assert len(data["products"]) > 0


# TC-API-02: Get all brands
def test_get_all_brands():
    response = requests.get(f"{BASE_URL}/brandsList", timeout=20)

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 200
    assert isinstance(data["brands"], list)
    assert len(data["brands"]) > 0


# TC-API-03: Search for an existing product
def test_search_existing_product():
    response = requests.post(
        f"{BASE_URL}/searchProduct",
        data={"search_product": "top"},
        timeout=20
    )

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 200
    assert isinstance(data["products"], list)
    assert len(data["products"]) > 0


# TC-API-04: Verify login with invalid credentials
def test_login_invalid_credentials():
    response = requests.post(
        f"{BASE_URL}/verifyLogin",
        data={
            "email": "invalid_user_12345@example.com",
            "password": "wrong_password"
        },
        timeout=20
    )

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 404
    assert "message" in data


# TC-API-05: Verify login without email parameter
def test_login_without_email():
    response = requests.post(
        f"{BASE_URL}/verifyLogin",
        data={"password": "test123"},
        timeout=20
    )

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 400
    assert "message" in data


# TC-API-06: Verify unsupported POST method for products list
def test_products_list_unsupported_method():
    response = requests.post(
        f"{BASE_URL}/productsList",
        timeout=20
    )

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 405


# TC-API-07: Verify unsupported PUT method for brands list
def test_brands_list_unsupported_method():
    response = requests.put(
        f"{BASE_URL}/brandsList",
        timeout=20
    )

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 405


# TC-API-08: Verify unsupported DELETE method for login verification
def test_verify_login_unsupported_method():
    response = requests.delete(
        f"{BASE_URL}/verifyLogin",
        timeout=20
    )

    assert response.status_code == 200
    check_response_time(response)

    data = response.json()
    assert data["responseCode"] == 405
