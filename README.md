# Billing Management System

A full-featured billing and inventory management system built with Django and Django REST Framework. Designed for small retail businesses to manage products, customers, suppliers, invoices, stock, and sales reports from a single web interface.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Features](#features)
3. [Tech Stack](#tech-stack)
4. [Database Schema](#database-schema)
5. [API Endpoints](#api-endpoints)
6. [Setup & Installation](#setup--installation)
7. [Configuration](#configuration)
8. [User Manual](#user-manual)
9. [Running Tests](#running-tests)
10. [Known Limitations](#known-limitations)

---

## Project Overview

This system provides a complete point-of-sale and inventory management solution. Staff can create bills quickly using barcode lookup and keyboard shortcuts. Admins can manage products, suppliers, stock purchases, and view detailed sales reports. Invoices can be printed or emailed as PDF attachments directly from the system.

---

## Features

### Product Management
- Add, edit, delete products with name, category, description, price, barcode, and stock quantity
- Barcode field with database index for fast lookup
- Low-stock alerts on dashboard (products with fewer than 10 units)

### Customer Management
- Maintain a customer database with name, email, phone, and address
- Link customers to invoices or use a one-off guest name

### Supplier Management
- Manage suppliers with name, company, email, phone, and address
- Record stock purchase history per supplier

### Billing & Invoicing
- Create invoices with multiple line items
- VAT percentage and flat discount support per bill
- Automatic line total, subtotal, VAT, and grand total calculation
- Barcode/product code search on the billing page
- Autocomplete product suggestions while typing
- Keyboard shortcuts for faster cashier workflow (F2, Ctrl+S, Esc, Enter)
- Print-friendly invoice with company logo, address, and itemized table
- Email invoice as PDF attachment directly to the customer
- Download invoice as PDF

### Stock Management
- Stock is automatically reduced on bill creation and restored on bill deletion
- Stock is increased when a stock purchase is recorded, reduced when a purchase is deleted
- Atomic bill creation — if any item fails (e.g., insufficient stock), all changes are rolled back

### Reports & Analytics (Admin only)
- Date-range filtered sales reports
- Total sales, total bills, average bill value
- Top 10 products by revenue
- Top 10 customers by total spend

### Dashboard
- Today's sales, all-time total sales
- Total product and customer counts
- 5 most recent bills
- Low-stock product alerts
- Monthly sales chart

### Authentication & Authorization
- Session-based login/logout
- All pages and API endpoints require authentication
- Admin group: full access (products, suppliers, stock purchases, reports)
- Staff (non-Admin): access to dashboard, billing, sales history only

---

## Tech Stack

| Layer        | Technology                          |
|--------------|-------------------------------------|
| Backend      | Django 6.0.4, Python 3.12+          |
| API          | Django REST Framework 3.17.1        |
| Database     | SQLite (default) / MySQL (optional) |
| PDF          | ReportLab 4.4.10                    |
| Email        | Django email (SMTP / Gmail)         |
| Frontend     | Vanilla JS, CSS (no framework)      |
| Auth         | Django session authentication       |

---

## Database Schema

### ER Diagram (ASCII)

```
┌─────────────┐        ┌───────────────┐        ┌──────────────┐
│   Customer  │        │     Bill      │        │  BillDetail  │
│─────────────│        │───────────────│        │──────────────│
│ customer_id │◄──────┐│ bill_id (PK)  │◄───────│ id (PK)      │
│ name        │       ││ customer (FK) │        │ bill (FK)    │
│ email       │       ││ customer_name │        │ product (FK) │
│ phone       │       ││ date          │        │ quantity     │
│ address     │       ││ total_amount  │        │ price        │
└─────────────┘       ││ vat_percentage│        │ line_total   │
                      ││ discount_amt  │        └──────────────┘
                      │└───────────────┘               │
                      │                                │
                      │        ┌───────────────┐       │
                      │        │    Product    │◄──────┘
                      │        │───────────────│
                      │        │ product_id(PK)│
                      │        │ name          │
                      │        │ barcode       │
                      │        │ category      │
                      │        │ description   │
                      │        │ price         │
                      │        │ stock_quantity│
                      │        └───────────────┘
                      │                ▲
┌─────────────┐        │        ┌───────────────┐
│  Supplier   │        │        │ StockPurchase │
│─────────────│        │        │───────────────│
│supplier_id  │◄───────┼────────│ purchase_id   │
│ name        │        │        │ supplier (FK) │
│ company     │        │        │ product (FK)  │
│ email       │        │        │ quantity      │
│ phone       │        │        │ cost_price    │
│ address     │        │        │ total_cost    │
└─────────────┘        │        │ date          │
                       │        │ notes         │
                       │        └───────────────┘
                       └─ (Bill.customer is optional FK)
```

### Table Descriptions

**Product** — Inventory items sold in bills. `stock_quantity` is adjusted automatically on every bill or stock purchase.

**Customer** — Optional customer records. A bill can either link a `Customer` FK or store a free-text `customer_name`.

**Bill** — Invoice header. Holds VAT%, discount amount, and the computed `total_amount`. Bills are ordered newest-first.

**BillDetail** — One row per line item in a bill. `line_total = quantity × price`. Automatically adjusts product stock on save/delete.

**Supplier** — Vendors who supply stock. Linked to `StockPurchase` records.

**StockPurchase** — Records a batch of stock received from a supplier. `total_cost = quantity × cost_price`. Increases product stock on save, decreases on delete.

---

## API Endpoints

All endpoints require a valid session (login first at `/login/`). All request/response bodies use JSON. List endpoints support query parameters for search/filtering.

### Authentication

| Method | URL | Description |
|--------|-----|-------------|
| GET/POST | `/login/` | Login page (POST: `username`, `password`) |
| GET | `/logout/` | Logout and redirect to login |

### Products

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/products/` | List all products |
| POST | `/api/products/` | Create a product |
| GET | `/api/products/<product_id>/` | Get product detail |
| PUT/PATCH | `/api/products/<product_id>/` | Update product |
| DELETE | `/api/products/<product_id>/` | Delete product |

**Query params:** `?search=<term>` (searches `name` and `category`)

**POST `/api/products/` — Request:**
```json
{
  "name": "Wireless Mouse",
  "barcode": "8901234567890",
  "category": "Electronics",
  "description": "USB wireless mouse",
  "price": "15.99",
  "stock_quantity": 50
}
```

**Response (201):**
```json
{
  "product_id": 3,
  "name": "Wireless Mouse",
  "barcode": "8901234567890",
  "category": "Electronics",
  "description": "USB wireless mouse",
  "price": "15.99",
  "stock_quantity": 50
}
```

### Customers

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/customers/` | List all customers |
| POST | `/api/customers/` | Create a customer |
| GET | `/api/customers/<customer_id>/` | Get customer detail |
| PUT/PATCH | `/api/customers/<customer_id>/` | Update customer |
| DELETE | `/api/customers/<customer_id>/` | Delete customer |

**Query params:** `?search=<term>` (searches `name` and `email`)

**POST `/api/customers/` — Request:**
```json
{
  "name": "Alice Rahman",
  "email": "alice@example.com",
  "phone": "01711000001",
  "address": "123 Main St, Dhaka"
}
```

### Suppliers

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/suppliers/` | List all suppliers |
| POST | `/api/suppliers/` | Create a supplier |
| GET | `/api/suppliers/<supplier_id>/` | Get supplier detail |
| PUT/PATCH | `/api/suppliers/<supplier_id>/` | Update supplier |
| DELETE | `/api/suppliers/<supplier_id>/` | Delete supplier |

**Query params:** `?search=<term>` (searches `name` and `company`)

### Stock Purchases

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/stock-purchases/` | List all stock purchases |
| POST | `/api/stock-purchases/` | Record a new stock purchase |
| GET | `/api/stock-purchases/<purchase_id>/` | Get purchase detail |
| PUT/PATCH | `/api/stock-purchases/<purchase_id>/` | Update purchase |
| DELETE | `/api/stock-purchases/<purchase_id>/` | Delete purchase |

**Query params:** `?supplier_id=<id>`, `?product_id=<id>`

**POST `/api/stock-purchases/` — Request:**
```json
{
  "supplier": 1,
  "product": 3,
  "quantity": 100,
  "cost_price": "9.50",
  "notes": "Monthly restock"
}
```

**Response (201):**
```json
{
  "purchase_id": 12,
  "supplier": 1,
  "supplier_name": "Tech Wholesale Ltd",
  "product": 3,
  "product_name": "Wireless Mouse",
  "quantity": 100,
  "cost_price": "9.50",
  "total_cost": "950.00",
  "date": "2026-04-18T10:30:00Z",
  "notes": "Monthly restock"
}
```

### Bills

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/bills/` | List all bills (newest first) |
| POST | `/api/bills/` | Create a new bill |
| GET | `/api/bills/<bill_id>/` | Get bill detail with line items |

**POST `/api/bills/` — Request:**
```json
{
  "customer": 1,
  "customer_name": "",
  "vat_percentage": "10.00",
  "discount_amount": "5.00",
  "details": [
    {"product": 3, "quantity": 2, "price": "15.99"},
    {"product": 5, "quantity": 1, "price": "49.00"}
  ]
}
```

**Response (201):**
```json
{
  "bill_id": 7,
  "customer": 1,
  "customer_name": "Alice Rahman",
  "date": "2026-04-18T10:35:00Z",
  "total_amount": "90.97",
  "vat_percentage": "10.00",
  "discount_amount": "5.00",
  "details": [
    {"id": 13, "product": 3, "product_name": "Wireless Mouse", "quantity": 2, "price": "15.99", "line_total": "31.98"},
    {"id": 14, "product": 5, "product_name": "USB Hub", "quantity": 1, "price": "49.00", "line_total": "49.00"}
  ]
}
```

**Error (400) — insufficient stock:**
```json
{"details": ["Not enough stock for this product."]}
```

### Sales History

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/sales-history/` | List all bills (same as `/api/bills/` GET) |

---

## Setup & Installation

### Prerequisites

- Python 3.10+
- pip
- (Optional) MySQL 8+ or MariaDB 10.6+ if not using SQLite

### Steps

**1. Clone the repository**
```bash
git clone <repo-url>
cd "billing system"
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Configure settings**

Open `core/settings.py` and set your values (see [Configuration](#configuration) below).

For SQLite (default), no database changes are needed. To use MySQL, update the `DATABASES` block.

**5. Apply migrations**
```bash
python manage.py migrate
```

**6. Create a superuser**
```bash
python manage.py createsuperuser
```

**7. Create the Admin group and assign your superuser**
```bash
python manage.py shell
```
```python
from django.contrib.auth.models import Group, User

admin_group, _ = Group.objects.get_or_create(name='Admin')
user = User.objects.get(username='your_superuser_username')
user.groups.add(admin_group)
```

**8. Collect static files (for production)**
```bash
python manage.py collectstatic
```

**9. Run the development server**
```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` — you will be redirected to the login page.

### Optional: Using MySQL instead of SQLite

Install the MySQL adapter:
```bash
pip install pymysql
```

In `core/settings.py`, replace the `DATABASES` block:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'billing_db',
        'USER': 'root',
        'PASSWORD': os.environ.get('MYSQL_PASSWORD', ''),
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

Create the database in MySQL first:
```sql
CREATE DATABASE billing_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## Configuration

All configuration lives in `core/settings.py`.

### Company Info (shown on invoices)
```python
COMPANY_NAME = 'Your Company Name'
COMPANY_ADDRESS = '123 Business St, City'
COMPANY_PHONE = '+880 1700 000000'
COMPANY_EMAIL = 'info@yourcompany.com'
```

### Email (for sending invoices)
```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'youremail@gmail.com'
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_PASSWORD', '')
```

For Gmail, you must use an **App Password** (not your account password):
1. Go to Google Account → Security → 2-Step Verification → App Passwords
2. Create a new app password for "Mail"
3. Set it as the `EMAIL_PASSWORD` environment variable:
```bash
export EMAIL_PASSWORD='your_app_password_here'
```

### Environment Variables Summary

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Django secret key (set in production) |
| `EMAIL_PASSWORD` | SMTP password for sending invoice emails |
| `MYSQL_PASSWORD` | MySQL database password (if using MySQL) |

---

## User Manual

### Logging In

Navigate to `http://127.0.0.1:8000/`. Enter your username and password. On success, you are taken to the dashboard.

### Dashboard

The dashboard shows:
- **Today's Sales** — total amount billed today
- **Total Sales** — all-time revenue
- **Total Products** — number of products in inventory
- **Total Customers** — number of customers in database
- **Recent Bills** — last 5 invoices with customer name and amount
- **Low Stock Alerts** — products with fewer than 10 units remaining
- **Monthly Sales Chart** — bar chart of revenue by month

### Products (Admin only)

Go to **Products** in the sidebar.

- **Add Product:** Fill in the form (Name, Barcode, Category, Description, Price, Stock) and click Save.
- **Edit Product:** Click the Edit button on any row, modify fields, click Save.
- **Delete Product:** Click the Delete button. The product must not be used in any bill (protected by database constraint).
- **Search:** Type in the search box to filter by name or category.

### Creating a Bill

Go to **New Bill** in the sidebar.

1. **Select or enter a customer** (optional) — type a name in the Customer field or leave blank for a walk-in sale.
2. **Set VAT %** and **Discount** (optional).
3. **Add products:**
   - Type a product name or barcode in the search field — a dropdown will appear with matching products.
   - Select a product with the mouse or arrow keys + Enter.
   - Enter the quantity (defaults to 1).
   - Click **Add Item** or press **Enter**.
4. Repeat step 3 for each item.
5. Review the invoice summary at the bottom.
6. Click **Save Bill** or press **Ctrl+S**.

**Keyboard Shortcuts:**

| Shortcut | Action |
|----------|--------|
| F2 | Focus the barcode/product search field |
| Enter | Add the current item to the invoice |
| Ctrl+S | Save and submit the bill |
| Esc | Clear the current item form |

### Invoice Page

After saving a bill, you are taken to the invoice view. From here you can:
- **Print** — Click the Print button. The print layout hides navigation and shows a clean invoice with company header.
- **Download PDF** — Click Download PDF to get a ReportLab-generated PDF.
- **Email Invoice** — Enter a recipient email address and click Send. The PDF is attached automatically.

### Customers (sidebar)

View, add, edit, and delete customers. Search by name or email.

### Suppliers (Admin only)

View, add, edit, and delete suppliers. Used to track which vendor supplied each stock purchase.

### Stock Purchases (Admin only)

Go to **Stock Purchases** in the sidebar.

1. Select a **Supplier** and **Product** from the dropdowns.
2. Enter the **Quantity** received and **Cost Price** per unit.
3. Add optional **Notes** (e.g., "Monthly restock, Invoice #INV-2026-04").
4. Click **Record Purchase**.

The product's `stock_quantity` increases automatically. Deleting a purchase will reduce the stock back.

### Reports (Admin only)

Go to **Reports** in the sidebar.

- Use the **Start Date** and **End Date** filters to narrow results.
- Click **Filter** to apply; **Clear** to reset.
- View total sales, bill count, average bill value.
- See the top 10 products by revenue and top 10 customers by total spend.

### Django Admin

Superusers can access `http://127.0.0.1:8000/admin/` to directly manage all database records, including users, groups, and all billing models.

---

## Running Tests

```bash
python manage.py test billing
```

The test suite contains **126 tests** across these classes:

| Test Class | Coverage |
|------------|----------|
| `ProductModelTest` | Product creation, defaults, ordering |
| `CustomerModelTest` | Customer creation and string representation |
| `SupplierModelTest` | Supplier creation and string representation |
| `BillModelTest` | Bill creation, `update_total()` with VAT and discount |
| `BillDetailModelTest` | Stock reduction/restoration on save/delete |
| `StockPurchaseModelTest` | Stock increase/decrease on save/delete |
| `AuthenticationTest` | Login page, redirect for unauthenticated users |
| `ProductAPITest` | CRUD via API, search, price validation |
| `CustomerAPITest` | CRUD via API, search |
| `SupplierAPITest` | CRUD via API, search |
| `BillAPITest` | Bill creation with stock reduction, partial failure rollback |
| `BillDetailAPITest` | Detail CRUD via API |
| `StockPurchaseAPITest` | Purchase creation, stock update |
| `InvalidDataTest` | Negative price, empty name, over-stock purchase, zero quantity |
| `PageViewTest` | Dashboard, products, reports, suppliers pages with auth/role checks |

Expected output:
```
Ran 126 tests in X.XXXs
OK
```

---

## Known Limitations

### Authentication & Security
- No password reset flow (users must use Django admin to reset passwords).
- No HTTPS enforcement — configure a reverse proxy (nginx + certbot) for production.
- `DEBUG = True` in settings — set to `False` and configure `ALLOWED_HOSTS` before deploying.
- `SECRET_KEY` is hardcoded in `settings.py` — move to an environment variable for production.

### Stock Management
- Stock validation runs at the model level (`BillDetail.save()`). Concurrent requests from two users selling the last unit simultaneously can theoretically both succeed — add `select_for_update()` for high-concurrency environments.
- Deleting a `StockPurchase` reduces stock even if the stock was already partially consumed — no safeguard against going negative through this path.

### Billing
- Once a bill is created, its line items cannot be edited through the UI (API PATCH exists but no UI form).
- No support for refunds or credit notes.
- VAT is a single flat percentage applied to the whole bill — no per-item tax rates.
- Currency is displayed as `$` (hardcoded in templates) — no multi-currency support.

### Reports
- Report charts are not implemented in the reports page (data is tabular only); the dashboard has a basic monthly chart.
- No export to CSV or Excel from the reports page.

### Email
- Email sending is synchronous — large attachments or SMTP delays will block the request thread.
- If the email fails, the system silently ignores the error (the invoice page reloads without a success/failure message).

### PDF
- PDF invoices are generated with basic ReportLab styling — no custom fonts, no company logo image in the PDF (only in the HTML print view).

### API
- No pagination on list endpoints — all records are returned in a single response. May be slow with large datasets.
- No API versioning.

### General
- No multi-user audit trail (no record of which user created a bill).
- No backup/restore mechanism built in — use database-level backups.
