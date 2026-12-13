# Pasal Sathi (पसल साथी) — Retail Business Management & POS

**Tagline:** *Your shop, your accounts, your reliable partner.* (`तपाईंको पसल, तपाईंको हिसाब, तपाईंको साथी।`)

Pasal Sathi is a fast, offline-first retail management and Point of Sale (POS) web application built with **Python**, **FastAPI**, and **SQLite**. It runs as desktop-style software on a laptop/PC and as an installable Progressive Web App (PWA) on mobile phones or tablets over the same local Wi-Fi network.

---

## Tech Stack

- **Backend:** Python 3.13, FastAPI, Uvicorn
- **Database:** SQLite3 (`pasal_sathi.db` with WAL mode & foreign keys) via SQLModel / SQLAlchemy
- **Frontend:** Jinja2 Templates, Tailwind CSS, Vanilla JavaScript
- **Testing:** Pytest + FastAPI `TestClient` (using an isolated temporary database)

---

## Core Features

1. **Desktop & Mobile Ready (Hybrid Layout)**
   - **Laptop / PC:** Docked left sidebar with 10 modules, keyboard-driven POS checkout, and 58mm/80mm thermal receipt printing.
   - **Mobile / Tablet (PWA):** Responsive mobile slide-out drawer and touch-friendly UI accessible over local Wi-Fi, with `Add to Home Screen` support (`static/manifest.json`).

2. **Full Bilingual Support (English & Nepali)**
   - Switch seamlessly between **English** and **नेपाली** from the sidebar language toggle.
   - Selected language persists across pages via browser cookie (`pref_lang`).
   - Translates navigation, dashboards, forms, units, currency (`Rs.` / `रु.`), and printable thermal receipts.

3. **Fast POS Counter & Keyboard Shortcuts**
   - Search by product name, auto-generated product number (`PRD-0001`), or barcode.
   - Supports **Cash**, **Fonepay / QR**, and **Credit (Udharo)** sales, plus automatic change-due calculation.
   - Hotkeys:
     - `F2` — Focus search / barcode input
     - `F4` — Select Cash payment
     - `F8` — Select Fonepay / QR payment
     - `F9` — Select Credit (Udharo) payment
     - `Esc` — Close receipt modal or clear cart

4. **Simple Product & Inventory Management**
   - Streamlined product registration without mandatory category setup.
   - Automatically generates a sequential **Product Number** (`PRD-0001`, `PRD-0002`, ...) for every product added.
   - **Optional Barcode:** Products without barcodes can be saved and sold immediately.
   - **Safe Product Deletion:** Unused products are permanently deleted; products linked to historical sales are safely archived so past receipts and profit reports stay accurate.
   - Real-time stock valuation, adjustment logs, and low-stock warning alerts.

5. **Customers (Udharo), Purchases, Expenses & Reports**
   - Customer credit ledger with credit limits and partial/full payment collection.
   - Supplier purchase tracking and daily shop expense logging.
   - Profit & Loss (P&L) summary and one-click CSV exports for sales and inventory.

6. **100% Offline Data Ownership & Demo Data Controls**
   - All data lives locally in `pasal_sathi.db` — works reliably without internet.
   - **1-Click Database Backup:** Download the complete `.db` file anytime from **Data & Backup**.
   - **Demo Data Controls:** Preloaded sample grocery items, customers, sales, and expenses can be wiped with **Clear Demo Data** without deleting real records you added, or reset everything from scratch with **Reset All Business Data**.

---

## Project Structure

```text
Byapar_Sathi/
├── main.py                 # FastAPI app, web views, and REST API endpoints
├── models.py               # SQLModel database tables (Shop, Product, Customer, Sale, etc.)
├── database.py             # SQLite engine, WAL mode, and session dependency
├── demo_data.py            # Demo seed data, clear demo data, and full reset logic
├── i18n.py                 # English and Nepali translation dictionaries
├── test_app.py             # Pytest suite with isolated temporary database
├── requirements.txt        # Python dependencies
├── run.bat                 # Windows one-click server launcher
├── static/
│   ├── css/theme.css       # Custom theme variables and thermal receipt print rules
│   ├── js/pos.js           # POS cart, hotkeys, checkout, and receipt renderer
│   └── manifest.json       # PWA manifest for mobile installation
└── templates/              # Jinja2 HTML templates (base, dashboard, pos, products, etc.)
```

---

## Getting Started

### 1. Setup Virtual Environment & Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 2. Run the Application

**Option A — One-Click Launcher (Windows):**  
Double-click `run.bat` in the project folder.

**Option B — Terminal:**
```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8001
```

### 3. Open in Browser

- **On Laptop / PC:** `http://localhost:8001`
- **On Mobile / Tablet (same Wi-Fi):** `http://<your-laptop-ip>:8001` (find your IPv4 address using `ipconfig`)

---

## Running Tests

Install `pytest` and `httpx` (if not already installed) and run the isolated test suite:

```powershell
.\.venv\Scripts\pytest.exe test_app.py -v
```
