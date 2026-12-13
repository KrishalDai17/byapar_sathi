from datetime import datetime, timezone
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship


def get_utc_now():
    return datetime.now(timezone.utc)


class Shop(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(default="पसल साथी किराना स्टोर")
    name_en: str = Field(default="Pasal Sathi Store")
    pan_vat: str = Field(default="304892110")
    phone: str = Field(default="9841000000")
    address: str = Field(default="काठमाडौँ, नेपाल")
    currency: str = Field(default="NPR")
    receipt_footer: str = Field(default="फेरि आउनुहोला! धन्यवाद।")
    created_at: datetime = Field(default_factory=get_utc_now)


class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_number: str = Field(index=True, unique=True)
    barcode: Optional[str] = Field(default=None, index=True)
    name: str
    name_ne: str
    cost_price: float = Field(default=0.0)
    selling_price: float = Field(default=0.0)
    stock_quantity: float = Field(default=0.0)
    min_stock_alert: float = Field(default=10.0)
    unit: str = Field(default="pcs")  # pcs, kg, packet, liter, carton
    is_active: bool = Field(default=True)
    is_demo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=get_utc_now)

    sale_items: List["SaleItem"] = Relationship(back_populates="product")


class Customer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    phone: str = Field(index=True)
    address: Optional[str] = None
    credit_limit: float = Field(default=10000.0)
    current_balance: float = Field(default=0.0)  # > 0 means customer owes money (Udharo)
    notes: Optional[str] = None
    is_demo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=get_utc_now)

    sales: List["Sale"] = Relationship(back_populates="customer")
    payments: List["CustomerPayment"] = Relationship(back_populates="customer")


class Sale(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    invoice_number: str = Field(index=True, unique=True)
    customer_id: Optional[int] = Field(default=None, foreign_key="customer.id")
    customer_name: str = Field(default="खुद्रा ग्राहक (Walk-in)")
    subtotal: float = Field(default=0.0)
    discount: float = Field(default=0.0)
    tax: float = Field(default=0.0)
    total_amount: float = Field(default=0.0)
    payment_method: str = Field(default="cash")  # cash, fonepay, udharo, split
    amount_paid: float = Field(default=0.0)
    change_due: float = Field(default=0.0)
    status: str = Field(default="completed")  # completed, refunded, cancelled
    is_demo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=get_utc_now)

    customer: Optional[Customer] = Relationship(back_populates="sales")
    items: List["SaleItem"] = Relationship(back_populates="sale")


class SaleItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    sale_id: int = Field(foreign_key="sale.id")
    product_id: int = Field(foreign_key="product.id")
    product_name: str
    quantity: float = Field(default=1.0)
    unit_price: float = Field(default=0.0)
    cost_price: float = Field(default=0.0)
    total_price: float = Field(default=0.0)

    sale: Optional[Sale] = Relationship(back_populates="items")
    product: Optional[Product] = Relationship(back_populates="sale_items")


class CustomerPayment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_id: int = Field(foreign_key="customer.id")
    amount: float
    payment_method: str = Field(default="cash")  # cash, fonepay, bank
    notes: Optional[str] = None
    is_demo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=get_utc_now)

    customer: Optional[Customer] = Relationship(back_populates="payments")


class Purchase(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    invoice_number: str = Field(index=True)
    supplier_name: str
    supplier_phone: Optional[str] = None
    total_amount: float = Field(default=0.0)
    paid_amount: float = Field(default=0.0)
    payment_status: str = Field(default="paid")  # paid, pending, partial
    notes: Optional[str] = None
    is_demo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=get_utc_now)


class Expense(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    category: str = Field(default="other")  # rent, electricity, tea_food, salary, transport, other
    amount: float
    payment_method: str = Field(default="cash")
    notes: Optional[str] = None
    is_demo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=get_utc_now)
