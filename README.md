# Billing Management System

This Django project provides a university billing management system with product CRUD, customer management, invoice generation with VAT and discounts, stock tracking, authentication, role-based access control, and sales history.

## Features

- **Product Management**: Add, edit, delete products with stock tracking
- **Customer Management**: Manage customer database with contact details
- **Invoice Generation**: Create bills with VAT, discounts, and automatic calculations
- **Authentication**: Login/logout with role-based access (Admin/Staff)
- **Stock Tracking**: Automatic stock updates on bill creation
- **Sales History**: View all bills with filtering
- **Reports**: Sales analytics with date filtering, top products, and customer insights
- **Dashboard**: Comprehensive overview with charts, recent activity, and alerts
- **Invoice Printing**: Professional invoice layout with print optimization

## Setup

1. Create a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure MySQL credentials:

- Open `core/settings.py`
- Set the environment variable `MYSQL_PASSWORD` or replace the placeholder value

Example:

```bash
export MYSQL_PASSWORD='your_root_password'
```

4. Create the database in MySQL:

```sql
CREATE DATABASE billing_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

5. Generate and apply migrations:

```bash
python manage.py makemigrations
python manage.py migrate
```

6. Create a superuser:

```bash
python manage.py createsuperuser
```

7. Create user groups and additional users:

After creating the superuser, run the Django shell to create groups:

```bash
python manage.py shell
```

In the shell:

```python
from django.contrib.auth.models import Group, User

# Create groups
admin_group, created = Group.objects.get_or_create(name='Admin')
staff_group, created = Group.objects.get_or_create(name='Staff')

# Assign superuser to Admin group
admin_user = User.objects.get(username='your_superuser_username')
admin_user.groups.add(admin_group)

# Create a staff user
staff_user = User.objects.create_user('staff', 'staff@example.com', 'password')
staff_user.groups.add(staff_group)
```

8. Run the development server:

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser. You will be redirected to login.
