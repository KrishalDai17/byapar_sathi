import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine, select
from sqlalchemy import event

import database
import main
from main import app
from database import get_session
from models import Product, Customer, Sale
from demo_data import seed_demo_data

# Use an isolated temporary SQLite database so tests never pollute real pasal_sathi.db
_test_db_fd, _test_db_path = tempfile.mkstemp(prefix="test_pasal_sathi_", suffix=".db")
os.close(_test_db_fd)

test_engine = create_engine(
    f"sqlite:///{_test_db_path}",
    echo=False,
    connect_args={"check_same_thread": False},
)


@event.listens_for(test_engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


database.engine = test_engine
main.engine = test_engine


def override_get_session():
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_session] = override_get_session
client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_and_teardown_test_db():
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        seed_demo_data(session)
    yield
    test_engine.dispose()
    for path in (_test_db_path, f"{_test_db_path}-wal", f"{_test_db_path}-shm"):
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


@pytest.fixture(autouse=True)
def ensure_seed():
    with Session(test_engine) as session:
        seed_demo_data(session)


def test_dashboard_renders_nepali():
    response = client.get("/app?lang=ne")
    assert response.status_code == 200
    assert "पसल साथी" in response.text
    assert "ड्यासबोर्ड" in response.text
    assert "आजको कुल बिक्री" in response.text
    assert "रु." in response.text


def test_dashboard_renders_english():
    response = client.get("/app?lang=en")
    assert response.status_code == 200
    assert "Pasal Sathi" in response.text
    assert "Dashboard" in response.text
    assert "Today's Total Sales" in response.text
    assert "Rs." in response.text


def test_pos_renders_nepali():
    response = client.get("/app/pos?lang=ne")
    assert response.status_code == 200
    assert "वाइवाइ" in response.text
    assert "PRD-0001" in response.text
    assert "द्रुत काउन्टर बिक्री" in response.text
    assert "F2" in response.text


def test_pos_renders_english():
    response = client.get("/app/pos?lang=en")
    assert response.status_code == 200
    assert "Wai Wai" in response.text
    assert "PRD-0001" in response.text
    assert "Fast Counter POS Checkout" in response.text


def test_products_renders_without_category():
    response = client.get("/app/products?lang=en")
    assert response.status_code == 200
    assert "Product Management" in response.text
    assert "Product #" in response.text
    assert "Category" not in response.text


def test_add_product_auto_number_and_optional_barcode():
    # Add product without barcode and without Nepali name
    res = client.post(
        "/api/products/add",
        data={
            "name": "Local Dairy Curd 500g",
            "name_ne": "",
            "barcode": "",
            "cost_price": "70",
            "selling_price": "90",
            "stock_quantity": "12",
            "unit": "pcs",
        },
        follow_redirects=False,
    )
    assert res.status_code == 303

    with Session(test_engine) as session:
        prod = session.exec(select(Product).where(Product.name == "Local Dairy Curd 500g")).first()
        assert prod is not None
        assert prod.product_number == "PRD-0011"
        assert prod.barcode is None
        assert prod.name_ne == "Local Dairy Curd 500g"


def test_delete_product_without_and_with_sales():
    # 1. Create a temporary product with no sales and hard-delete it
    client.post(
        "/api/products/add",
        data={
            "name": "Temp Delete Item",
            "name_ne": "",
            "barcode": "",
            "cost_price": "10",
            "selling_price": "15",
            "stock_quantity": "5",
            "unit": "pcs",
        },
        follow_redirects=False,
    )
    with Session(test_engine) as session:
        temp_prod = session.exec(select(Product).where(Product.name == "Temp Delete Item")).first()
        assert temp_prod is not None
        temp_id = temp_prod.id

    del_res = client.post(f"/api/products/{temp_id}/delete", follow_redirects=False)
    assert del_res.status_code == 303

    with Session(test_engine) as session:
        assert session.get(Product, temp_id) is None

    # 2. Delete a product that already has sales (soft-delete preserves sale history)
    with Session(test_engine) as session:
        sold_prod = session.exec(select(Product).where(Product.product_number == "PRD-0001")).first()
        assert sold_prod is not None
        sold_id = sold_prod.id

    del_sold = client.post(f"/api/products/{sold_id}/delete", follow_redirects=False)
    assert del_sold.status_code == 303

    with Session(test_engine) as session:
        archived = session.get(Product, sold_id)
        assert archived is not None
        assert archived.is_active is False

    products_page = client.get("/app/products?lang=en")
    assert "Wai Wai Chicken Noodles 70g" not in products_page.text
    pos_page = client.get("/app/pos?lang=en")
    assert "Wai Wai Chicken Noodles 70g" not in pos_page.text


def test_inventory_renders():
    response = client.get("/app/inventory")
    assert response.status_code == 200
    assert "स्टक तथा मौज्दात" in response.text


def test_customers_renders():
    response = client.get("/app/customers")
    assert response.status_code == 200
    assert "राम बहादुर थापा" in response.text


def test_reports_renders():
    response = client.get("/app/reports")
    assert response.status_code == 200
    assert "व्यापार नाफा-नोक्सान सारांश" in response.text


def test_storage_renders():
    response = client.get("/app/storage")
    assert response.status_code == 200
    assert "pasal_sathi.db" in response.text


def test_pos_checkout_flow_and_net_cash():
    with Session(test_engine) as session:
        product = session.exec(select(Product).where(Product.is_active == True)).first()
        assert product is not None
        initial_stock = product.stock_quantity

    checkout_data = {
        "customer_id": None,
        "customer_name": "Walk-in Customer",
        "payment_method": "cash",
        "subtotal": 50.0,
        "discount": 0.0,
        "total_amount": 50.0,
        "amount_paid": 100.0,
        "change_due": 50.0,
        "items": [
            {
                "product_id": product.id,
                "product_name": product.name_ne,
                "quantity": 2.0,
                "unit_price": 25.0,
                "cost_price": 20.0,
                "total_price": 50.0,
            }
        ],
    }

    response = client.post("/api/pos/checkout", json=checkout_data)
    assert response.status_code == 200
    data = response.json()
    assert "invoice_number" in data
    assert data["total_amount"] == 50.0

    # Verify inventory was decremented
    with Session(test_engine) as session:
        updated_prod = session.get(Product, product.id)
        assert updated_prod.stock_quantity == initial_stock - 2.0


def test_csv_exports():
    res1 = client.get("/api/reports/export/sales")
    assert res1.status_code == 200
    assert "text/csv" in res1.headers["content-type"]

    res2 = client.get("/api/reports/export/products")
    assert res2.status_code == 200
    assert "text/csv" in res2.headers["content-type"]
    assert "Product Number" in res2.text


def test_language_toggle():
    res_en = client.get("/set-language?lang=en&next=/app/pos", follow_redirects=False)
    assert res_en.status_code == 303
    assert "pref_lang=en" in res_en.headers["set-cookie"]

    res_ne = client.get("/set-language?lang=ne&next=/app", follow_redirects=False)
    assert res_ne.status_code == 303
    assert "pref_lang=ne" in res_ne.headers["set-cookie"]


def test_clear_demo_data_cleans_dashboard_completely():
    res = client.post("/api/demo/clear")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"

    with Session(test_engine) as session:
        assert len(session.exec(select(Product).where(Product.is_demo == True)).all()) == 0
        # Real products created by the shop owner are preserved
        real_prod = session.exec(select(Product).where(Product.product_number == "PRD-0011")).first()
        assert real_prod is not None
        # Sales created using demo products must also be removed cleanly
        assert len(session.exec(select(Sale)).all()) == 0

    dash = client.get("/app?lang=en")
    assert dash.status_code == 200
    assert "0 Sales Invoices" in dash.text
    assert "No sales transactions recorded yet." in dash.text
