import os
import csv
import io
from datetime import datetime, date, timezone
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Request, Form, HTTPException, Query, status
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlmodel import Session, select, desc

from database import engine, create_db_and_tables, get_session, DATABASE_FILE
from models import Shop, Product, Customer, Sale, SaleItem, CustomerPayment, Expense, Purchase
from demo_data import seed_demo_data, clear_demo_data, reset_all_business_data, is_demo_data_present
from i18n import get_translation


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite database and seed initial demo data
    create_db_and_tables()
    with Session(engine) as session:
        seed_demo_data(session)
    yield


app = FastAPI(title="Pasal Sathi (पसल साथी)", version="1.0.0", lifespan=lifespan)

# Mount Static Files and Jinja2 Templates
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("static/icons", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# Helper: Common template context
def get_template_context(request: Request, session: Session, active_page: str):
    lang = request.query_params.get("lang") or request.cookies.get("pref_lang") or "ne"
    if lang not in ["ne", "en"]:
        lang = "ne"
    t = get_translation(lang)
    shop = session.exec(select(Shop)).first()
    is_demo = is_demo_data_present(session)

    def format_unit(unit_code: str):
        return t.get("units", {}).get(unit_code, unit_code)

    return {
        "request": request,
        "lang": lang,
        "t": t,
        "shop": shop,
        "is_demo": is_demo,
        "active_page": active_page,
        "format_unit": format_unit
    }


@app.get("/set-language")
def set_language_preference(lang: str = Query("ne"), next: str = Query("/app")):
    if lang not in ["ne", "en"]:
        lang = "ne"
    # Ensure next URL is safe relative path
    redirect_url = next if next.startswith("/") else "/app"
    response = RedirectResponse(url=redirect_url, status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="pref_lang", value=lang, max_age=60 * 60 * 24 * 365, path="/")
    return response


# ==========================================
# UI WEB PAGES (DESKTOP & MOBILE VIEWS)
# ==========================================

@app.get("/", response_class=RedirectResponse)
def root():
    return RedirectResponse(url="/app")


def to_local_date(dt: datetime) -> date:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().date()


def generate_next_product_number(session: Session) -> str:
    products = session.exec(select(Product)).all()
    max_num = 0
    for p in products:
        if p.product_number and p.product_number.startswith("PRD-"):
            suffix = p.product_number[4:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f"PRD-{max_num + 1:04d}"


@app.get("/app", response_class=HTMLResponse)
def dashboard_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "dashboard")

    # Metrics (use local date so Nepal time matches accurately)
    today_local = datetime.now().astimezone().date()
    sales = session.exec(select(Sale)).all()
    today_sales_records = [s for s in sales if to_local_date(s.created_at) == today_local]
    
    today_sales_total = sum(s.total_amount for s in today_sales_records)
    today_sales_count = len(today_sales_records)
    # Net cash collected (exclude change returned to customer)
    cash_collected = sum(
        max(0.0, s.amount_paid - s.change_due)
        for s in today_sales_records
        if s.payment_method in ["cash", "fonepay"]
    )

    # Customers Udharo
    customers = session.exec(select(Customer)).all()
    total_udharo = sum(c.current_balance for c in customers if c.current_balance > 0)
    udharo_customers = [c for c in customers if c.current_balance > 0]

    # Estimated Gross Profit from today's sales
    sale_ids = [s.id for s in today_sales_records]
    estimated_profit = 0.0
    if sale_ids:
        items = session.exec(select(SaleItem).where(SaleItem.sale_id.in_(sale_ids))).all()
        for i in items:
            estimated_profit += (i.unit_price - i.cost_price) * i.quantity

    # Low Stock Items (only active products)
    all_products = session.exec(select(Product).where(Product.is_active == True)).all()
    low_stock_items = [p for p in all_products if p.stock_quantity <= p.min_stock_alert]

    # Recent Sales
    recent_sales = session.exec(select(Sale).order_by(desc(Sale.created_at)).limit(8)).all()

    ctx.update({
        "metrics": {
            "today_sales": today_sales_total,
            "today_sales_count": today_sales_count,
            "cash_collected": cash_collected,
            "total_udharo": total_udharo,
            "udharo_customer_count": len(udharo_customers),
            "estimated_profit": estimated_profit,
        },
        "low_stock_items": low_stock_items,
        "recent_sales": recent_sales
    })
    return templates.TemplateResponse(request=request, name="dashboard.html", context=ctx)


@app.get("/app/pos", response_class=HTMLResponse)
def pos_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "pos")
    products = session.exec(select(Product).where(Product.is_active == True).order_by(Product.product_number)).all()
    customers = session.exec(select(Customer)).all()

    ctx.update({
        "products": products,
        "customers": customers
    })
    return templates.TemplateResponse(request=request, name="pos.html", context=ctx)


@app.get("/app/products", response_class=HTMLResponse)
def products_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "products")
    products = session.exec(select(Product).where(Product.is_active == True).order_by(Product.product_number)).all()

    ctx.update({
        "products": products
    })
    return templates.TemplateResponse(request=request, name="products.html", context=ctx)


@app.get("/app/inventory", response_class=HTMLResponse)
def inventory_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "inventory")
    products = session.exec(select(Product).where(Product.is_active == True).order_by(Product.stock_quantity)).all()
    
    total_cost_val = sum(p.cost_price * p.stock_quantity for p in products)
    total_sell_val = sum(p.selling_price * p.stock_quantity for p in products)

    ctx.update({
        "products": products,
        "total_cost_value": total_cost_val,
        "total_sell_value": total_sell_val
    })
    return templates.TemplateResponse(request=request, name="inventory.html", context=ctx)


@app.get("/app/customers", response_class=HTMLResponse)
def customers_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "customers")
    customers = session.exec(select(Customer).order_by(desc(Customer.current_balance))).all()
    total_udharo = sum(c.current_balance for c in customers if c.current_balance > 0)

    ctx.update({
        "customers": customers,
        "total_udharo": total_udharo
    })
    return templates.TemplateResponse(request=request, name="customers.html", context=ctx)


@app.get("/app/purchases", response_class=HTMLResponse)
def purchases_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "purchases")
    purchases = session.exec(select(Purchase).order_by(desc(Purchase.created_at))).all()

    ctx.update({"purchases": purchases})
    return templates.TemplateResponse(request=request, name="purchases.html", context=ctx)


@app.get("/app/expenses", response_class=HTMLResponse)
def expenses_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "expenses")
    expenses = session.exec(select(Expense).order_by(desc(Expense.created_at))).all()
    total_expense = sum(e.amount for e in expenses)

    ctx.update({
        "expenses": expenses,
        "total_expense": total_expense
    })
    return templates.TemplateResponse(request=request, name="expenses.html", context=ctx)


@app.get("/app/reports", response_class=HTMLResponse)
def reports_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "reports")
    
    sales = session.exec(select(Sale)).all()
    total_sales = sum(s.total_amount for s in sales)
    
    items = session.exec(select(SaleItem)).all()
    total_cost = sum(i.cost_price * i.quantity for i in items)

    expenses = session.exec(select(Expense)).all()
    total_expenses = sum(e.amount for e in expenses)

    gross_profit = total_sales - total_cost
    net_profit = gross_profit - total_expenses

    ctx.update({
        "sales": sorted(sales, key=lambda s: s.created_at, reverse=True),
        "total_sales": total_sales,
        "total_cost": total_cost,
        "total_expenses": total_expenses,
        "gross_profit": gross_profit,
        "net_profit": net_profit
    })
    return templates.TemplateResponse(request=request, name="reports.html", context=ctx)


@app.get("/app/storage", response_class=HTMLResponse)
def storage_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "storage")
    
    db_size = "0 KB"
    if os.path.exists(DATABASE_FILE):
        size_bytes = os.path.getsize(DATABASE_FILE)
        db_size = f"{size_bytes / 1024:.1f} KB" if size_bytes < 1024 * 1024 else f"{size_bytes / (1024 * 1024):.2f} MB"

    ctx.update({"db_size": db_size})
    return templates.TemplateResponse(request=request, name="storage.html", context=ctx)


@app.get("/app/settings", response_class=HTMLResponse)
def settings_view(request: Request, session: Session = Depends(get_session)):
    ctx = get_template_context(request, session, "settings")
    return templates.TemplateResponse(request=request, name="settings.html", context=ctx)


# ==========================================
# REST API ENDPOINTS
# ==========================================

class CartItemPayload(BaseModel):
    product_id: int
    product_name: str
    quantity: float
    unit_price: float
    cost_price: float
    total_price: float


class CheckoutPayload(BaseModel):
    customer_id: Optional[int] = None
    customer_name: str = "खुद्रा ग्राहक (Walk-in)"
    payment_method: str = "cash"
    subtotal: float
    discount: float = 0.0
    total_amount: float
    amount_paid: float = 0.0
    change_due: float = 0.0
    items: List[CartItemPayload]


@app.post("/api/pos/checkout")
def checkout_sale(payload: CheckoutPayload, session: Session = Depends(get_session)):
    if not payload.items:
        raise HTTPException(status_code=400, detail="कार्ट खाली छ (Cart is empty)")

    # Generate sequential invoice number
    now = datetime.now(timezone.utc)
    count = len(session.exec(select(Sale)).all()) + 1
    invoice_number = f"PS-{now.year}-{count:04d}"

    sale = Sale(
        invoice_number=invoice_number,
        customer_id=payload.customer_id,
        customer_name=payload.customer_name,
        subtotal=payload.subtotal,
        discount=payload.discount,
        tax=0.0,
        total_amount=payload.total_amount,
        payment_method=payload.payment_method,
        amount_paid=payload.amount_paid,
        change_due=payload.change_due,
        is_demo=False,
        created_at=now
    )
    session.add(sale)
    session.commit()
    session.refresh(sale)

    # Process items and deduct inventory
    for item in payload.items:
        sale_item = SaleItem(
            sale_id=sale.id,
            product_id=item.product_id,
            product_name=item.product_name,
            quantity=item.quantity,
            unit_price=item.unit_price,
            cost_price=item.cost_price,
            total_price=item.total_price
        )
        session.add(sale_item)

        # Deduct stock
        product = session.get(Product, item.product_id)
        if product:
            product.stock_quantity = max(0.0, product.stock_quantity - item.quantity)
            session.add(product)

    # If Udharo, add to customer balance
    if payload.payment_method == "udharo" and payload.customer_id:
        customer = session.get(Customer, payload.customer_id)
        if customer:
            customer.current_balance += payload.total_amount
            session.add(customer)

    session.commit()

    return {
        "invoice_number": sale.invoice_number,
        "customer_name": sale.customer_name,
        "subtotal": sale.subtotal,
        "discount": sale.discount,
        "total_amount": sale.total_amount,
        "payment_method": sale.payment_method,
        "amount_paid": sale.amount_paid,
        "change_due": sale.change_due,
        "created_at": sale.created_at.isoformat(),
        "items": [
            {
                "product_name": i.product_name,
                "quantity": i.quantity,
                "unit_price": i.unit_price,
                "total_price": i.total_price
            } for i in payload.items
        ]
    }


@app.post("/api/products/add")
def add_product(
    name: str = Form(""),
    name_ne: str = Form(""),
    barcode: Optional[str] = Form(None),
    cost_price: float = Form(...),
    selling_price: float = Form(...),
    stock_quantity: float = Form(...),
    unit: str = Form(...),
    session: Session = Depends(get_session)
):
    clean_name_en = name.strip()
    clean_name_ne = name_ne.strip()
    if not clean_name_en and not clean_name_ne:
        raise HTTPException(status_code=400, detail="सामानको नाम आवश्यक छ (Product name is required)")
    if not clean_name_en:
        clean_name_en = clean_name_ne
    if not clean_name_ne:
        clean_name_ne = clean_name_en

    clean_barcode = barcode.strip() if barcode and barcode.strip() else None
    product_number = generate_next_product_number(session)

    prod = Product(
        product_number=product_number,
        name=clean_name_en,
        name_ne=clean_name_ne,
        barcode=clean_barcode,
        cost_price=cost_price,
        selling_price=selling_price,
        stock_quantity=stock_quantity,
        unit=unit,
        is_demo=False
    )
    session.add(prod)
    session.commit()
    return RedirectResponse(url="/app/products", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/products/{product_id}/delete")
def delete_product(product_id: int, session: Session = Depends(get_session)):
    prod = session.get(Product, product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")

    # Preserve historical sales integrity if this product has been sold before
    has_sales = session.exec(select(SaleItem).where(SaleItem.product_id == product_id)).first()
    if has_sales:
        prod.is_active = False
        session.add(prod)
    else:
        session.delete(prod)

    session.commit()
    return RedirectResponse(url="/app/products", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/inventory/adjust")
def adjust_inventory(
    product_id: int = Form(...),
    new_quantity: float = Form(...),
    reason: str = Form(...),
    session: Session = Depends(get_session)
):
    prod = session.get(Product, product_id)
    if prod:
        prod.stock_quantity = new_quantity
        session.add(prod)
        session.commit()
    return RedirectResponse(url="/app/inventory", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/customers/add")
def add_customer(
    name: str = Form(...),
    phone: str = Form(...),
    address: Optional[str] = Form(None),
    credit_limit: float = Form(10000.0),
    session: Session = Depends(get_session)
):
    cust = Customer(
        name=name,
        phone=phone,
        address=address,
        credit_limit=credit_limit,
        current_balance=0.0,
        is_demo=False
    )
    session.add(cust)
    session.commit()
    return RedirectResponse(url="/app/customers", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/customers/payment")
def receive_customer_payment(
    customer_id: int = Form(...),
    amount: float = Form(...),
    payment_method: str = Form("cash"),
    notes: Optional[str] = Form(None),
    session: Session = Depends(get_session)
):
    cust = session.get(Customer, customer_id)
    if cust:
        cust.current_balance = max(0.0, cust.current_balance - amount)
        payment = CustomerPayment(
            customer_id=customer_id,
            amount=amount,
            payment_method=payment_method,
            notes=notes,
            is_demo=False
        )
        session.add(cust)
        session.add(payment)
        session.commit()
    return RedirectResponse(url="/app/customers", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/purchases/add")
def add_purchase(
    invoice_number: str = Form(...),
    supplier_name: str = Form(...),
    supplier_phone: Optional[str] = Form(None),
    total_amount: float = Form(...),
    payment_status: str = Form("paid"),
    session: Session = Depends(get_session)
):
    purch = Purchase(
        invoice_number=invoice_number,
        supplier_name=supplier_name,
        supplier_phone=supplier_phone,
        total_amount=total_amount,
        paid_amount=total_amount if payment_status == "paid" else 0.0,
        payment_status=payment_status,
        is_demo=False
    )
    session.add(purch)
    session.commit()
    return RedirectResponse(url="/app/purchases", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/expenses/add")
def add_expense(
    title: str = Form(...),
    category: str = Form("other"),
    amount: float = Form(...),
    payment_method: str = Form("cash"),
    session: Session = Depends(get_session)
):
    exp = Expense(
        title=title,
        category=category,
        amount=amount,
        payment_method=payment_method,
        is_demo=False
    )
    session.add(exp)
    session.commit()
    return RedirectResponse(url="/app/expenses", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/settings/update")
def update_settings(
    name: str = Form(...),
    name_en: str = Form(...),
    pan_vat: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
    receipt_footer: str = Form(...),
    session: Session = Depends(get_session)
):
    shop = session.exec(select(Shop)).first()
    if shop:
        shop.name = name
        shop.name_en = name_en
        shop.pan_vat = pan_vat
        shop.phone = phone
        shop.address = address
        shop.receipt_footer = receipt_footer
        session.add(shop)
        session.commit()
    return RedirectResponse(url="/app/settings", status_code=status.HTTP_303_SEE_OTHER)


# ==========================================
# 1-CLICK DEMO DATA CLEAR & BACKUP
# ==========================================

@app.post("/api/demo/clear")
def clear_all_demo(session: Session = Depends(get_session)):
    result = clear_demo_data(session)
    return result


@app.post("/api/storage/reset")
def reset_all_data(session: Session = Depends(get_session)):
    result = reset_all_business_data(session)
    return result


@app.get("/api/storage/backup/download")
def download_backup():
    if not os.path.exists(DATABASE_FILE):
        raise HTTPException(status_code=404, detail="डाटाबेस भेटिएन")
    filename = f"pasal_sathi_backup_{date.today().strftime('%Y%m%d')}.db"
    return FileResponse(path=DATABASE_FILE, filename=filename, media_type="application/octet-stream")


@app.get("/api/reports/export/sales")
def export_sales_csv(session: Session = Depends(get_session)):
    sales = session.exec(select(Sale).order_by(desc(Sale.created_at))).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Invoice Number", "Customer Name", "Subtotal", "Discount", "Total Amount", "Payment Method", "Date"])

    for s in sales:
        writer.writerow([s.invoice_number, s.customer_name, s.subtotal, s.discount, s.total_amount, s.payment_method, s.created_at.strftime('%Y-%m-%d %H:%M')])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=sales_report_{date.today().strftime('%Y%m%d')}.csv"}
    )


@app.get("/api/reports/export/products")
def export_products_csv(session: Session = Depends(get_session)):
    products = session.exec(select(Product).where(Product.is_active == True).order_by(Product.product_number)).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Product Number", "Barcode", "Name (NE)", "Name (EN)", "Cost Price", "Selling Price", "Stock Quantity", "Unit"])

    for p in products:
        writer.writerow([p.product_number, p.barcode or "", p.name_ne, p.name, p.cost_price, p.selling_price, p.stock_quantity, p.unit])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=inventory_report_{date.today().strftime('%Y%m%d')}.csv"}
    )
