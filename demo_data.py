from datetime import datetime, timedelta, timezone
from sqlmodel import Session, select, delete
from models import Shop, Product, Customer, Sale, SaleItem, CustomerPayment, Expense, Purchase


def seed_demo_data(session: Session) -> bool:
    """Seeds rich demo data for Nepali retail store only on fresh database initialization."""
    existing_shop = session.exec(select(Shop)).first()
    if existing_shop:
        return False

    now = datetime.now(timezone.utc)

    # 1. Shop Setup
    shop = Shop(
        name="पसल साथी किराना तथा जनरल स्टोर",
        name_en="Pasal Sathi Grocery & General Store",
        pan_vat="304892110",
        phone="9841234567",
        address="न्यू रोड, काठमाडौँ, नेपाल",
        currency="NPR",
        receipt_footer="हाम्रो पसलमा पाल्नुभएकोमा धन्यवाद! फेरि आउनुहोला।",
        created_at=now
    )
    session.add(shop)
    session.commit()

    # 2. Products (no category needed; automatic product_number + optional barcode)
    products = [
        Product(
            product_number="PRD-0001",
            barcode="8901234567890",
            name="Wai Wai Chicken Noodles 70g",
            name_ne="वाइवाइ चिकेन चाउचाउ ७० ग्राम",
            cost_price=21.5,
            selling_price=25.0,
            stock_quantity=140.0,
            min_stock_alert=25.0,
            unit="packet",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0002",
            barcode="8901234567891",
            name="DDC Pure Cow Milk 500ml",
            name_ne="डीडीसी गाईको दूध ५०० मिलि",
            cost_price=48.0,
            selling_price=55.0,
            stock_quantity=28.0,
            min_stock_alert=10.0,
            unit="packet",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0003",
            barcode="8901234567892",
            name="Taichin Rice 25kg Bag",
            name_ne="ताइचिन चामल २५ केजी बोरा",
            cost_price=2100.0,
            selling_price=2350.0,
            stock_quantity=18.0,
            min_stock_alert=5.0,
            unit="sack",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0004",
            barcode="8901234567893",
            name="Tokla Special CTC Tea 500g",
            name_ne="तोक्ला स्पेसल सिटिसि चिया ५०० ग्राम",
            cost_price=275.0,
            selling_price=320.0,
            stock_quantity=32.0,
            min_stock_alert=10.0,
            unit="packet",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0005",
            barcode="8901234567894",
            name="Sunflow Pure Sunflower Oil 1L",
            name_ne="सनफ्लो शुद्ध सूर्यमुखी तेल १ लिटर",
            cost_price=235.0,
            selling_price=265.0,
            stock_quantity=45.0,
            min_stock_alert=12.0,
            unit="liter",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0006",
            barcode=None,  # Example without barcode
            name="White Sugar 1kg",
            name_ne="सेतो चिनी १ केजी",
            cost_price=94.0,
            selling_price=105.0,
            stock_quantity=8.0,  # Low stock trigger!
            min_stock_alert=20.0,
            unit="kg",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0007",
            barcode="8901234567896",
            name="Aayo Pure Iodized Salt 1kg",
            name_ne="आयो नुन १ केजी",
            cost_price=22.0,
            selling_price=26.0,
            stock_quantity=65.0,
            min_stock_alert=15.0,
            unit="packet",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0008",
            barcode="8901234567897",
            name="Dettol Original Soap 75g",
            name_ne="डेटोल साबुन ७५ ग्राम",
            cost_price=42.0,
            selling_price=50.0,
            stock_quantity=6.0,  # Low stock trigger!
            min_stock_alert=15.0,
            unit="pcs",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0009",
            barcode="8901234567898",
            name="Real Mixed Fruit Juice 1L",
            name_ne="रियल मिक्स फ्रुट जुस १ लिटर",
            cost_price=230.0,
            selling_price=275.0,
            stock_quantity=22.0,
            min_stock_alert=8.0,
            unit="packet",
            is_demo=True,
            created_at=now
        ),
        Product(
            product_number="PRD-0010",
            barcode=None,  # Example without barcode
            name="Chyakhla Makai (Cracked Corn) 5kg",
            name_ne="च्याँख्ला मकै ५ केजी",
            cost_price=370.0,
            selling_price=430.0,
            stock_quantity=14.0,
            min_stock_alert=5.0,
            unit="packet",
            is_demo=True,
            created_at=now
        ),
    ]
    session.add_all(products)
    session.commit()

    # 3. Customers with Udharo (Credit) records
    customers = [
        Customer(
            name="राम बहादुर थापा",
            phone="9841234567",
            address="असन, काठमाडौँ",
            credit_limit=15000.0,
            current_balance=3250.0,
            notes="नियमित किराना ग्राहक",
            is_demo=True,
            created_at=now
        ),
        Customer(
            name="सिता शर्मा",
            phone="9851098765",
            address="बानेश्वर, काठमाडौँ",
            credit_limit=10000.0,
            current_balance=1450.0,
            notes="महिनाको अन्त्यमा तिर्ने",
            is_demo=True,
            created_at=now
        ),
        Customer(
            name="कृष्ण श्रेष्ठ",
            phone="9801122334",
            address="पाटन, ललितपुर",
            credit_limit=8000.0,
            current_balance=0.0,
            notes="सधैँ नगद वा क्युआर गर्ने",
            is_demo=True,
            created_at=now
        ),
        Customer(
            name="हरि प्रसाद दाहाल",
            phone="9812345678",
            address="भक्तपुर",
            credit_limit=20000.0,
            current_balance=5800.0,
            notes="होटेल सञ्चालक",
            is_demo=True,
            created_at=now
        )
    ]
    session.add_all(customers)
    session.commit()

    # 4. Seed Initial Demo Sales
    p1 = products[0]
    p2 = products[1]
    p3 = products[2]
    p4 = products[3]

    sale1 = Sale(
        invoice_number="PS-2026-0001",
        customer_name="खुद्रा ग्राहक (Walk-in)",
        subtotal=420.0,
        discount=0.0,
        tax=0.0,
        total_amount=420.0,
        payment_method="cash",
        amount_paid=500.0,
        change_due=80.0,
        is_demo=True,
        created_at=now - timedelta(hours=3)
    )
    session.add(sale1)
    session.commit()
    session.add_all([
        SaleItem(sale_id=sale1.id, product_id=p1.id, product_name=p1.name_ne, quantity=4, unit_price=25.0, cost_price=21.5, total_price=100.0),
        SaleItem(sale_id=sale1.id, product_id=p4.id, product_name=p4.name_ne, quantity=1, unit_price=320.0, cost_price=275.0, total_price=320.0),
    ])

    sale2 = Sale(
        invoice_number="PS-2026-0002",
        customer_name="खुद्रा ग्राहक (Walk-in)",
        subtotal=2405.0,
        discount=55.0,
        tax=0.0,
        total_amount=2350.0,
        payment_method="fonepay",
        amount_paid=2350.0,
        change_due=0.0,
        is_demo=True,
        created_at=now - timedelta(hours=2)
    )
    session.add(sale2)
    session.commit()
    session.add_all([
        SaleItem(sale_id=sale2.id, product_id=p3.id, product_name=p3.name_ne, quantity=1, unit_price=2350.0, cost_price=2100.0, total_price=2350.0),
        SaleItem(sale_id=sale2.id, product_id=p2.id, product_name=p2.name_ne, quantity=1, unit_price=55.0, cost_price=48.0, total_price=55.0),
    ])

    sale3 = Sale(
        invoice_number="PS-2026-0003",
        customer_id=customers[0].id,
        customer_name=customers[0].name,
        subtotal=735.0,
        discount=0.0,
        tax=0.0,
        total_amount=735.0,
        payment_method="udharo",
        amount_paid=0.0,
        change_due=0.0,
        is_demo=True,
        created_at=now - timedelta(hours=1)
    )
    session.add(sale3)
    session.commit()
    session.add_all([
        SaleItem(sale_id=sale3.id, product_id=p4.id, product_name=p4.name_ne, quantity=1, unit_price=320.0, cost_price=275.0, total_price=320.0),
        SaleItem(sale_id=sale3.id, product_id=products[4].id, product_name=products[4].name_ne, quantity=1, unit_price=265.0, cost_price=235.0, total_price=265.0),
        SaleItem(sale_id=sale3.id, product_id=products[7].id, product_name=products[7].name_ne, quantity=3, unit_price=50.0, cost_price=42.0, total_price=150.0),
    ])

    # 5. Expenses
    expenses = [
        Expense(title="पसलको सटर भाडा (अग्रिम)", category="rent", amount=15000.0, payment_method="bank", is_demo=True, created_at=now - timedelta(days=2)),
        Expense(title="बिजुली महसुल (महिनाको बिल)", category="electricity", amount=2450.0, payment_method="fonepay", is_demo=True, created_at=now - timedelta(days=1)),
        Expense(title="चिया तथा खाजा खर्च", category="tea_food", amount=180.0, payment_method="cash", is_demo=True, created_at=now - timedelta(hours=4)),
        Expense(title="लोडिङ / ढुवानी भाडा", category="transport", amount=450.0, payment_method="cash", is_demo=True, created_at=now - timedelta(hours=6)),
    ]
    session.add_all(expenses)

    # 6. Purchases
    purchases = [
        Purchase(invoice_number="PUR-0981", supplier_name="नेपाल खाद्य सप्लायर्स", supplier_phone="9851122334", total_amount=45000.0, paid_amount=45000.0, payment_status="paid", is_demo=True, created_at=now - timedelta(days=3)),
        Purchase(invoice_number="PUR-0982", supplier_name="सिजी फुड्स प्रा.लि.", supplier_phone="01-4422331", total_amount=12500.0, paid_amount=10000.0, payment_status="partial", is_demo=True, created_at=now - timedelta(days=1))
    ]
    session.add_all(purchases)

    session.commit()
    return True


def clear_demo_data(session: Session) -> dict:
    """Safely deletes all demo records AND any sales made against demo products/customers so dashboard is completely clean."""
    demo_prods = session.exec(select(Product).where(Product.is_demo == True)).all()
    demo_prod_ids = [p.id for p in demo_prods if p.id is not None]

    demo_custs = session.exec(select(Customer).where(Customer.is_demo == True)).all()
    demo_cust_ids = [c.id for c in demo_custs if c.id is not None]

    # Find all sales that are demo, OR used demo products, OR belong to demo customers
    affected_sale_ids = set()
    for s in session.exec(select(Sale).where(Sale.is_demo == True)).all():
        if s.id is not None:
            affected_sale_ids.add(s.id)

    if demo_prod_ids:
        for si in session.exec(select(SaleItem).where(SaleItem.product_id.in_(demo_prod_ids))).all():
            affected_sale_ids.add(si.sale_id)

    if demo_cust_ids:
        for s in session.exec(select(Sale).where(Sale.customer_id.in_(demo_cust_ids))).all():
            if s.id is not None:
                affected_sale_ids.add(s.id)

    if affected_sale_ids:
        sale_id_list = list(affected_sale_ids)
        session.exec(delete(SaleItem).where(SaleItem.sale_id.in_(sale_id_list)))
        session.exec(delete(Sale).where(Sale.id.in_(sale_id_list)))

    session.exec(delete(CustomerPayment).where(CustomerPayment.is_demo == True))
    if demo_cust_ids:
        session.exec(delete(CustomerPayment).where(CustomerPayment.customer_id.in_(demo_cust_ids)))

    session.exec(delete(Customer).where(Customer.is_demo == True))
    session.exec(delete(Product).where(Product.is_demo == True))
    session.exec(delete(Purchase).where(Purchase.is_demo == True))
    session.exec(delete(Expense).where(Expense.is_demo == True))

    session.commit()
    return {"status": "success", "message": "डेमो डाटा सफलतापूर्वक हटाइयो (Demo data successfully deleted)"}


def reset_all_business_data(session: Session) -> dict:
    """Deletes all business transactions, products, customers, purchases, and expenses while preserving Shop settings."""
    session.exec(delete(SaleItem))
    session.exec(delete(Sale))
    session.exec(delete(CustomerPayment))
    session.exec(delete(Customer))
    session.exec(delete(Product))
    session.exec(delete(Purchase))
    session.exec(delete(Expense))
    session.commit()
    return {"status": "success", "message": "सबै डाटा सफा गरियो (All business data cleared)"}


def is_demo_data_present(session: Session) -> bool:
    """Checks if any demo records are currently in the database."""
    return any([
        session.exec(select(Product).where(Product.is_demo == True)).first() is not None,
        session.exec(select(Customer).where(Customer.is_demo == True)).first() is not None,
        session.exec(select(Sale).where(Sale.is_demo == True)).first() is not None,
        session.exec(select(Purchase).where(Purchase.is_demo == True)).first() is not None,
        session.exec(select(Expense).where(Expense.is_demo == True)).first() is not None,
    ])
