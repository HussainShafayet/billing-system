"""
Billing Management System — Test Suite
Covers:
  - All model behaviour (CRUD, stock tracking, calculated fields)
  - API CRUD for every resource
  - Authentication & authorisation (login-required pages, API 401)
  - Invalid-data handling (empty fields, negative/zero price, insufficient stock)
  - Page-view rendering and 404 behaviour
"""

from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Bill, BillDetail, Customer, Product, StockPurchase, Supplier


# ─────────────────────────────────────────────────────────────
# Shared helpers
# ─────────────────────────────────────────────────────────────

def make_product(name='Product', price='10.00', stock=50, barcode='', category=''):
    return Product.objects.create(
        name=name, price=Decimal(price),
        stock_quantity=stock, barcode=barcode, category=category,
    )


def make_customer(name='Customer', email='c@example.com'):
    return Customer.objects.create(name=name, email=email)


def make_supplier(name='Supplier', company='Co Ltd'):
    return Supplier.objects.create(name=name, company=company)


def make_admin_user(username='admin', password='adminpass123'):
    admin_group, _ = Group.objects.get_or_create(name='Admin')
    user = User.objects.create_user(username, password=password)
    user.groups.add(admin_group)
    return user


# ═════════════════════════════════════════════════════════════
# 1. MODEL TESTS
# ═════════════════════════════════════════════════════════════

class ProductModelTest(TestCase):

    def test_create_and_retrieve(self):
        p = make_product(name='Widget', price='9.99', stock=42)
        p.refresh_from_db()
        self.assertEqual(p.name, 'Widget')
        self.assertEqual(p.price, Decimal('9.99'))
        self.assertEqual(p.stock_quantity, 42)

    def test_str(self):
        self.assertEqual(str(make_product(name='Gadget')), 'Gadget')

    def test_barcode_stored(self):
        p = make_product(barcode='8901234567890')
        self.assertEqual(p.barcode, '8901234567890')

    def test_optional_fields_default_blank(self):
        p = Product.objects.create(name='Bare', price=Decimal('1.00'))
        self.assertEqual(p.barcode, '')
        self.assertEqual(p.category, '')
        self.assertEqual(p.description, '')
        self.assertEqual(p.stock_quantity, 0)

    def test_update(self):
        p = make_product()
        p.name = 'Updated'
        p.price = Decimal('99.99')
        p.save()
        p.refresh_from_db()
        self.assertEqual(p.name, 'Updated')
        self.assertEqual(p.price, Decimal('99.99'))

    def test_delete(self):
        p = make_product()
        pid = p.product_id
        p.delete()
        self.assertFalse(Product.objects.filter(pk=pid).exists())

    def test_ordering_by_name(self):
        make_product(name='Zebra')
        make_product(name='Apple')
        names = list(Product.objects.values_list('name', flat=True))
        self.assertEqual(names, sorted(names))


class CustomerModelTest(TestCase):

    def test_create(self):
        c = make_customer(name='Alice', email='alice@example.com')
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(c.name, 'Alice')

    def test_str(self):
        self.assertEqual(str(make_customer(name='Bob')), 'Bob')

    def test_optional_fields_blank(self):
        c = Customer.objects.create(name='Minimal')
        self.assertEqual(c.email, '')
        self.assertEqual(c.phone, '')
        self.assertEqual(c.address, '')

    def test_update(self):
        c = make_customer()
        c.phone = '01700000000'
        c.save()
        c.refresh_from_db()
        self.assertEqual(c.phone, '01700000000')

    def test_delete(self):
        c = make_customer()
        cid = c.customer_id
        c.delete()
        self.assertFalse(Customer.objects.filter(pk=cid).exists())


class SupplierModelTest(TestCase):

    def test_create(self):
        s = make_supplier(name='BestSupply', company='BS Ltd')
        self.assertEqual(s.name, 'BestSupply')
        self.assertEqual(s.company, 'BS Ltd')

    def test_str(self):
        self.assertEqual(str(make_supplier(name='MegaCorp')), 'MegaCorp')

    def test_optional_fields_blank(self):
        s = Supplier.objects.create(name='Minimal')
        self.assertEqual(s.email, '')
        self.assertEqual(s.phone, '')

    def test_delete(self):
        s = make_supplier()
        sid = s.supplier_id
        s.delete()
        self.assertFalse(Supplier.objects.filter(pk=sid).exists())


class BillModelTest(TestCase):

    def setUp(self):
        self.customer = make_customer()
        self.product = make_product(price='50.00', stock=20)

    def test_create_with_customer_fk(self):
        b = Bill.objects.create(customer=self.customer)
        self.assertEqual(b.total_amount, Decimal('0'))

    def test_create_with_customer_name_only(self):
        b = Bill.objects.create(customer_name='Walk-in')
        self.assertIn('Walk-in', str(b))

    def test_str_uses_customer_name(self):
        b = Bill.objects.create(customer=self.customer)
        self.assertIn(self.customer.name, str(b))

    def test_update_total_simple(self):
        b = Bill.objects.create(customer=self.customer)
        BillDetail.objects.create(bill=b, product=self.product, quantity=2, price=Decimal('50.00'))
        b.update_total()
        b.refresh_from_db()
        self.assertEqual(b.total_amount, Decimal('100.00'))

    def test_update_total_with_vat(self):
        b = Bill.objects.create(customer=self.customer, vat_percentage=Decimal('10.00'))
        BillDetail.objects.create(bill=b, product=self.product, quantity=2, price=Decimal('50.00'))
        b.update_total()
        b.refresh_from_db()
        # subtotal=100, vat=10, total=110
        self.assertEqual(b.total_amount, Decimal('110.00'))

    def test_update_total_with_discount(self):
        b = Bill.objects.create(customer=self.customer, discount_amount=Decimal('15.00'))
        BillDetail.objects.create(bill=b, product=self.product, quantity=2, price=Decimal('50.00'))
        b.update_total()
        b.refresh_from_db()
        self.assertEqual(b.total_amount, Decimal('85.00'))

    def test_update_total_with_vat_and_discount(self):
        b = Bill.objects.create(
            customer=self.customer,
            vat_percentage=Decimal('10.00'),
            discount_amount=Decimal('5.00'),
        )
        BillDetail.objects.create(bill=b, product=self.product, quantity=2, price=Decimal('50.00'))
        b.update_total()
        b.refresh_from_db()
        # subtotal=100, vat=10, discount=5, total=105
        self.assertEqual(b.total_amount, Decimal('105.00'))

    def test_update_total_never_negative(self):
        b = Bill.objects.create(customer=self.customer, discount_amount=Decimal('9999.00'))
        BillDetail.objects.create(bill=b, product=self.product, quantity=1, price=Decimal('50.00'))
        b.update_total()
        b.refresh_from_db()
        self.assertEqual(b.total_amount, Decimal('0'))


class BillDetailModelTest(TestCase):

    def setUp(self):
        self.product = make_product(price='25.00', stock=20)
        self.bill = Bill.objects.create(customer_name='Test')

    def test_create_reduces_stock(self):
        BillDetail.objects.create(bill=self.bill, product=self.product, quantity=5, price=Decimal('25.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 15)

    def test_line_total_auto_calculated(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=3, price=Decimal('25.00'))
        self.assertEqual(d.line_total, Decimal('75.00'))

    def test_price_defaults_to_product_price(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=1, price=Decimal('0'))
        # price=0 is falsy, so self.price = self.product.price (25.00)
        self.assertEqual(d.price, Decimal('25.00'))

    def test_insufficient_stock_raises_error(self):
        with self.assertRaises(ValidationError):
            BillDetail.objects.create(bill=self.bill, product=self.product, quantity=999, price=Decimal('25.00'))
        # Stock must be unchanged
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 20)

    def test_zero_quantity_raises_error(self):
        d = BillDetail(bill=self.bill, product=self.product, quantity=0, price=Decimal('25.00'))
        with self.assertRaises(ValidationError):
            d.save()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 20)

    def test_delete_restores_stock(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=5, price=Decimal('25.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 15)
        d.delete()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 20)

    def test_update_quantity_adjusts_stock(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=5, price=Decimal('25.00'))
        d.quantity = 8  # add 3 more
        d.save()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 12)

    def test_reduce_quantity_restores_stock(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=10, price=Decimal('25.00'))
        d.quantity = 4  # return 6
        d.save()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 16)

    def test_change_product_updates_both_stocks(self):
        product2 = make_product(name='P2', price='30.00', stock=10)
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=5, price=Decimal('25.00'))
        # product stock: 20-5=15
        d.product = product2
        d.quantity = 3
        d.save()
        self.product.refresh_from_db()
        product2.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 20)   # fully restored
        self.assertEqual(product2.stock_quantity, 7)         # reduced by 3

    def test_str(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=2, price=Decimal('25.00'))
        self.assertIn(self.product.name, str(d))


class StockPurchaseModelTest(TestCase):

    def setUp(self):
        self.product = make_product(price='10.00', stock=0)
        self.supplier = make_supplier()

    def test_create_increases_stock(self):
        StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=50, cost_price=Decimal('5.00'),
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 50)

    def test_total_cost_auto_calculated(self):
        sp = StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=10, cost_price=Decimal('7.50'),
        )
        self.assertEqual(sp.total_cost, Decimal('75.00'))

    def test_delete_reduces_stock(self):
        sp = StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=30, cost_price=Decimal('5.00'),
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 30)
        sp.delete()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 0)

    def test_update_quantity_adjusts_stock(self):
        sp = StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=20, cost_price=Decimal('5.00'),
        )
        sp.quantity = 35
        sp.save()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 35)

    def test_str(self):
        sp = StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=5, cost_price=Decimal('5.00'),
        )
        self.assertIn(self.product.name, str(sp))
        self.assertIn('5', str(sp))


# ═════════════════════════════════════════════════════════════
# 2. AUTHENTICATION TESTS
# ═════════════════════════════════════════════════════════════

class AuthenticationTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user('regular', password='pass123')
        self.admin = make_admin_user()
        self.bill = Bill.objects.create(customer_name='Auth Test')

    # ── Unauthenticated redirects ──────────────────────────

    def _assert_login_redirect(self, url):
        response = self.client.get(url)
        self.assertRedirects(
            response, f'/login/?next={url}',
            fetch_redirect_response=False,
        )

    def test_dashboard_requires_login(self):
        self._assert_login_redirect('/')

    def test_products_page_requires_login(self):
        self._assert_login_redirect('/products/')

    def test_new_bill_requires_login(self):
        self._assert_login_redirect('/bills/new/')

    def test_reports_requires_login(self):
        self._assert_login_redirect('/reports/')

    def test_invoice_requires_login(self):
        self._assert_login_redirect(f'/invoice/{self.bill.bill_id}/')

    def test_suppliers_page_requires_login(self):
        self._assert_login_redirect('/suppliers/')

    def test_stock_purchases_page_requires_login(self):
        self._assert_login_redirect('/stock-purchases/')

    # ── Login / logout ─────────────────────────────────────

    def test_login_page_accessible(self):
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)

    def test_valid_login_redirects_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'regular', 'password': 'pass123',
        })
        self.assertRedirects(response, '/', fetch_redirect_response=False)

    def test_invalid_password_shows_error(self):
        response = self.client.post(reverse('login'), {
            'username': 'regular', 'password': 'WRONG',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid credentials')

    def test_nonexistent_user_shows_error(self):
        response = self.client.post(reverse('login'), {
            'username': 'nobody', 'password': 'pass123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid credentials')

    def test_logout_redirects_to_login(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('logout'))
        self.assertRedirects(response, '/login/', fetch_redirect_response=False)

    # ── Admin-only pages ───────────────────────────────────

    def test_non_admin_redirected_from_products_page(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('product-list'))
        self.assertRedirects(response, '/', fetch_redirect_response=False)

    def test_admin_can_access_products_page(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('product-list')).status_code, 200)

    def test_non_admin_redirected_from_reports(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('reports'))
        self.assertRedirects(response, '/', fetch_redirect_response=False)

    def test_non_admin_redirected_from_suppliers_page(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('supplier-list'))
        self.assertRedirects(response, '/', fetch_redirect_response=False)

    def test_non_admin_redirected_from_stock_purchases_page(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('stock-purchase-list'))
        self.assertRedirects(response, '/', fetch_redirect_response=False)

    def test_authenticated_user_accesses_dashboard(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_authenticated_user_accesses_new_bill(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('new-bill')).status_code, 200)

    # ── API authentication ─────────────────────────────────

    def test_api_product_list_requires_auth(self):
        # DRF returns 401 when BasicAuthentication is in play
        response = self.client.get(reverse('product-list-api'))
        self.assertIn(response.status_code, [401, 403])

    def test_api_product_list_accessible_when_logged_in(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('product-list-api')).status_code, 200)

    def test_api_bill_list_requires_auth(self):
        response = self.client.get(reverse('bill-list-api'))
        self.assertIn(response.status_code, [401, 403])


# ═════════════════════════════════════════════════════════════
# 3. PRODUCT API TESTS
# ═════════════════════════════════════════════════════════════

class ProductAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('produser', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.product = make_product(name='Widget', price='15.00', stock=50)

    def test_list(self):
        response = self.client.get(reverse('product-list-api'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_create(self):
        data = {'name': 'Gadget', 'price': '25.00', 'stock_quantity': 10}
        response = self.client.post(reverse('product-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 2)
        self.assertEqual(response.data['name'], 'Gadget')

    def test_create_with_barcode(self):
        data = {'name': 'Scanned', 'price': '5.00', 'stock_quantity': 20, 'barcode': 'BAR999'}
        response = self.client.post(reverse('product-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['barcode'], 'BAR999')

    def test_retrieve(self):
        response = self.client.get(reverse('product-detail-api', args=[self.product.product_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Widget')

    def test_update_put(self):
        data = {'name': 'Widget Pro', 'price': '20.00', 'stock_quantity': 50}
        response = self.client.put(reverse('product-detail-api', args=[self.product.product_id]), data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'Widget Pro')

    def test_partial_update_patch(self):
        response = self.client.patch(
            reverse('product-detail-api', args=[self.product.product_id]),
            {'price': '99.00'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal('99.00'))

    def test_delete(self):
        response = self.client.delete(reverse('product-detail-api', args=[self.product.product_id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Product.objects.count(), 0)

    def test_search_by_name(self):
        make_product(name='Alpha')
        make_product(name='Beta')
        response = self.client.get(reverse('product-list-api'), {'search': 'Alpha'})
        names = [p['name'] for p in response.data]
        self.assertIn('Alpha', names)
        self.assertNotIn('Beta', names)

    def test_search_by_category(self):
        make_product(name='P1', category='Electronics')
        make_product(name='P2', category='Food')
        response = self.client.get(reverse('product-list-api'), {'search': 'Electronics'})
        names = [p['name'] for p in response.data]
        self.assertIn('P1', names)
        self.assertNotIn('P2', names)

    def test_retrieve_nonexistent_returns_404(self):
        response = self.client.get(reverse('product-detail-api', args=[99999]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_returns_401_or_403(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse('product-list-api'))
        self.assertIn(response.status_code, [401, 403])


# ═════════════════════════════════════════════════════════════
# 4. CUSTOMER API TESTS
# ═════════════════════════════════════════════════════════════

class CustomerAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('custuser', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.customer = make_customer('Alice')

    def test_list(self):
        response = self.client.get(reverse('customer-list-api'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_create(self):
        data = {'name': 'Bob', 'email': 'bob@example.com', 'phone': '01700000000'}
        response = self.client.post(reverse('customer-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Customer.objects.count(), 2)

    def test_retrieve(self):
        response = self.client.get(reverse('customer-detail-api', args=[self.customer.customer_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Alice')

    def test_partial_update(self):
        response = self.client.patch(
            reverse('customer-detail-api', args=[self.customer.customer_id]),
            {'phone': '01711111111'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.phone, '01711111111')

    def test_delete(self):
        response = self.client.delete(reverse('customer-detail-api', args=[self.customer.customer_id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Customer.objects.count(), 0)

    def test_search_by_name(self):
        make_customer('Charlie')
        response = self.client.get(reverse('customer-list-api'), {'search': 'Alice'})
        names = [c['name'] for c in response.data]
        self.assertIn('Alice', names)
        self.assertNotIn('Charlie', names)

    def test_search_by_email(self):
        make_customer('Dave', email='dave@dave.com')
        response = self.client.get(reverse('customer-list-api'), {'search': 'dave@dave.com'})
        names = [c['name'] for c in response.data]
        self.assertIn('Dave', names)
        self.assertNotIn('Alice', names)


# ═════════════════════════════════════════════════════════════
# 5. SUPPLIER API TESTS
# ═════════════════════════════════════════════════════════════

class SupplierAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('supuser', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.supplier = make_supplier('BestSupply')

    def test_list(self):
        response = self.client.get(reverse('supplier-list-api'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_create(self):
        data = {'name': 'NewSupply', 'company': 'NS Ltd', 'email': 'ns@example.com'}
        response = self.client.post(reverse('supplier-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Supplier.objects.count(), 2)

    def test_retrieve(self):
        response = self.client.get(reverse('supplier-detail-api', args=[self.supplier.supplier_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'BestSupply')

    def test_partial_update(self):
        response = self.client.patch(
            reverse('supplier-detail-api', args=[self.supplier.supplier_id]),
            {'company': 'Updated Co'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.company, 'Updated Co')

    def test_delete(self):
        response = self.client.delete(reverse('supplier-detail-api', args=[self.supplier.supplier_id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Supplier.objects.count(), 0)

    def test_search_by_name(self):
        make_supplier('OtherCo')
        response = self.client.get(reverse('supplier-list-api'), {'search': 'BestSupply'})
        names = [s['name'] for s in response.data]
        self.assertIn('BestSupply', names)
        self.assertNotIn('OtherCo', names)


# ═════════════════════════════════════════════════════════════
# 6. BILL API TESTS
# ═════════════════════════════════════════════════════════════

class BillAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('billuser', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.customer = make_customer('Bill Customer')
        self.product = make_product(name='Item', price='20.00', stock=30)

    def _bill_payload(self, **kwargs):
        base = {
            'customer_name': 'Walk-in',
            'vat_percentage': '0',
            'discount_amount': '0',
            'details': [
                {'product': self.product.product_id, 'quantity': 2, 'price': '20.00'},
            ],
        }
        base.update(kwargs)
        return base

    def test_create_reduces_stock(self):
        response = self.client.post(reverse('bill-list-api'), self._bill_payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 28)

    def test_create_calculates_total_correctly(self):
        payload = self._bill_payload(vat_percentage='10', discount_amount='5')
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        bill = Bill.objects.get(bill_id=response.data['bill_id'])
        # subtotal=40, vat=4, discount=5, total=39
        self.assertEqual(bill.total_amount, Decimal('39.00'))

    def test_create_with_multiple_items(self):
        p2 = make_product(name='P2', price='30.00', stock=10)
        payload = {
            'customer_name': 'Multi',
            'vat_percentage': '0',
            'discount_amount': '0',
            'details': [
                {'product': self.product.product_id, 'quantity': 2, 'price': '20.00'},
                {'product': p2.product_id, 'quantity': 1, 'price': '30.00'},
            ],
        }
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        bill = Bill.objects.get(bill_id=response.data['bill_id'])
        self.assertEqual(bill.total_amount, Decimal('70.00'))
        self.product.refresh_from_db()
        p2.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 28)
        self.assertEqual(p2.stock_quantity, 9)

    def test_create_with_customer_fk(self):
        payload = self._bill_payload(customer=self.customer.customer_id, customer_name='')
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        bill = Bill.objects.get(bill_id=response.data['bill_id'])
        self.assertEqual(bill.customer_id, self.customer.customer_id)

    def test_insufficient_stock_returns_400_and_does_not_change_stock(self):
        low = make_product(name='Low', price='10.00', stock=2)
        payload = {
            'customer_name': 'Test',
            'vat_percentage': '0',
            'discount_amount': '0',
            'details': [{'product': low.product_id, 'quantity': 100, 'price': '10.00'}],
        }
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        low.refresh_from_db()
        self.assertEqual(low.stock_quantity, 2)

    def test_partial_stock_failure_rolls_back_all_stock(self):
        """If second item fails, first item's stock must also be rolled back."""
        ok_product = make_product(name='OK', price='10.00', stock=10)
        low_product = make_product(name='Low', price='10.00', stock=1)
        payload = {
            'customer_name': 'Test',
            'vat_percentage': '0',
            'discount_amount': '0',
            'details': [
                {'product': ok_product.product_id, 'quantity': 5, 'price': '10.00'},
                {'product': low_product.product_id, 'quantity': 999, 'price': '10.00'},
            ],
        }
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        ok_product.refresh_from_db()
        low_product.refresh_from_db()
        self.assertEqual(ok_product.stock_quantity, 10)   # rolled back
        self.assertEqual(low_product.stock_quantity, 1)   # unchanged

    def test_list(self):
        Bill.objects.create(customer=self.customer)
        response = self.client.get(reverse('bill-list-api'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_retrieve(self):
        bill = Bill.objects.create(customer=self.customer)
        response = self.client.get(reverse('bill-detail-api', args=[bill.bill_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['bill_id'], bill.bill_id)

    def test_retrieve_nonexistent_returns_404(self):
        response = self.client.get(reverse('bill-detail-api', args=[99999]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_empty_details_creates_zero_total_bill(self):
        payload = {'customer_name': 'Empty', 'vat_percentage': '0', 'discount_amount': '0', 'details': []}
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        bill = Bill.objects.get(bill_id=response.data['bill_id'])
        self.assertEqual(bill.total_amount, Decimal('0'))


# ═════════════════════════════════════════════════════════════
# 7. BILL DETAIL API TESTS
# ═════════════════════════════════════════════════════════════

class BillDetailAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('detuser', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.product = make_product(price='10.00', stock=50)
        self.bill = Bill.objects.create(customer_name='Detail Test')

    def test_create_reduces_stock(self):
        data = {'bill': self.bill.pk, 'product': self.product.product_id, 'quantity': 4, 'price': '10.00'}
        response = self.client.post(reverse('bill-detail-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 46)

    def test_delete_restores_stock(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=10, price=Decimal('10.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 40)
        response = self.client.delete(reverse('bill-detail-detail-api', args=[d.pk]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 50)

    def test_patch_quantity_adjusts_stock(self):
        d = BillDetail.objects.create(bill=self.bill, product=self.product, quantity=5, price=Decimal('10.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 45)
        response = self.client.patch(
            reverse('bill-detail-detail-api', args=[d.pk]),
            {'quantity': 8, 'price': '10.00'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 42)

    def test_list(self):
        BillDetail.objects.create(bill=self.bill, product=self.product, quantity=1, price=Decimal('10.00'))
        response = self.client.get(reverse('bill-detail-list-api'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)


# ═════════════════════════════════════════════════════════════
# 8. STOCK PURCHASE API TESTS
# ═════════════════════════════════════════════════════════════

class StockPurchaseAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('spuser', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.product = make_product(price='10.00', stock=0)
        self.supplier = make_supplier()

    def test_create_increases_stock(self):
        data = {
            'supplier': self.supplier.supplier_id,
            'product': self.product.product_id,
            'quantity': 100,
            'cost_price': '5.00',
        }
        response = self.client.post(reverse('stock-purchase-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 100)

    def test_delete_decreases_stock(self):
        sp = StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=50, cost_price=Decimal('5.00'),
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 50)
        response = self.client.delete(reverse('stock-purchase-detail-api', args=[sp.purchase_id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 0)

    def test_total_cost_in_response(self):
        data = {
            'supplier': self.supplier.supplier_id,
            'product': self.product.product_id,
            'quantity': 10,
            'cost_price': '7.50',
        }
        response = self.client.post(reverse('stock-purchase-list-api'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(response.data['total_cost']), Decimal('75.00'))

    def test_list(self):
        StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=5, cost_price=Decimal('5.00'),
        )
        response = self.client.get(reverse('stock-purchase-list-api'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_filter_by_supplier(self):
        supplier2 = make_supplier(name='Other Sup')
        product2 = make_product(name='P2', stock=0)
        StockPurchase.objects.create(
            supplier=self.supplier, product=self.product,
            quantity=5, cost_price=Decimal('5.00'),
        )
        StockPurchase.objects.create(
            supplier=supplier2, product=product2,
            quantity=3, cost_price=Decimal('5.00'),
        )
        response = self.client.get(
            reverse('stock-purchase-list-api'),
            {'supplier_id': self.supplier.supplier_id},
        )
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['supplier_name'], self.supplier.name)


# ═════════════════════════════════════════════════════════════
# 9. INVALID DATA TESTS
# ═════════════════════════════════════════════════════════════

class InvalidDataTest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user('invuser', password='pass123')
        self.client.force_authenticate(user=self.user)

    # ── Product validation ─────────────────────────────────

    def test_product_empty_name_rejected(self):
        response = self.client.post(
            reverse('product-list-api'),
            {'name': '', 'price': '10.00', 'stock_quantity': 5},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

    def test_product_missing_name_rejected(self):
        response = self.client.post(
            reverse('product-list-api'),
            {'price': '10.00', 'stock_quantity': 5},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

    def test_product_missing_price_rejected(self):
        response = self.client.post(
            reverse('product-list-api'),
            {'name': 'Test', 'stock_quantity': 5},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('price', response.data)

    def test_product_negative_price_rejected(self):
        response = self.client.post(
            reverse('product-list-api'),
            {'name': 'Test', 'price': '-5.00', 'stock_quantity': 5},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('price', response.data)

    def test_product_zero_price_rejected(self):
        response = self.client.post(
            reverse('product-list-api'),
            {'name': 'Test', 'price': '0.00', 'stock_quantity': 5},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('price', response.data)

    # ── Customer validation ────────────────────────────────

    def test_customer_empty_name_rejected(self):
        response = self.client.post(reverse('customer-list-api'), {'name': ''})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

    def test_customer_missing_name_rejected(self):
        response = self.client.post(reverse('customer-list-api'), {'email': 'x@x.com'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

    def test_customer_invalid_email_rejected(self):
        response = self.client.post(
            reverse('customer-list-api'),
            {'name': 'Test', 'email': 'not-an-email'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    # ── Supplier validation ────────────────────────────────

    def test_supplier_empty_name_rejected(self):
        response = self.client.post(reverse('supplier-list-api'), {'name': ''})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

    # ── Bill validation ────────────────────────────────────

    def test_bill_insufficient_stock_returns_400(self):
        product = make_product(price='10.00', stock=2)
        payload = {
            'customer_name': 'Test',
            'vat_percentage': '0',
            'discount_amount': '0',
            'details': [{'product': product.product_id, 'quantity': 999, 'price': '10.00'}],
        }
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_bill_invalid_vat_rejected(self):
        product = make_product(price='10.00', stock=5)
        payload = {
            'customer_name': 'Test',
            'vat_percentage': 'not-a-number',
            'discount_amount': '0',
            'details': [{'product': product.product_id, 'quantity': 1, 'price': '10.00'}],
        }
        response = self.client.post(reverse('bill-list-api'), payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════════
# 10. PAGE VIEW TESTS
# ═════════════════════════════════════════════════════════════

class PageViewTest(TestCase):

    def setUp(self):
        self.admin = make_admin_user(username='pageadmin', password='adminpass')
        self.user = User.objects.create_user('pageuser', password='userpass')
        self.product = make_product()
        self.bill = Bill.objects.create(customer_name='Page Test')

    def test_dashboard_renders(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/dashboard.html')

    def test_new_bill_page_renders(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('new-bill'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/new_bill.html')

    def test_products_page_renders_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('product-list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/products.html')

    def test_suppliers_page_renders_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('supplier-list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/suppliers.html')

    def test_stock_purchases_page_renders_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('stock-purchase-list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/stock_purchases.html')

    def test_reports_page_renders_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('reports'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/reports.html')

    def test_invoice_print_renders(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('invoice-print', args=[self.bill.bill_id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/invoice_print.html')

    def test_invoice_print_shows_company_name(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('invoice-print', args=[self.bill.bill_id]))
        self.assertContains(response, 'My Company')

    def test_invoice_print_shows_customer_name(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('invoice-print', args=[self.bill.bill_id]))
        self.assertContains(response, 'Page Test')

    def test_invoice_404_for_missing_bill(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('invoice-print', args=[99999]))
        self.assertEqual(response.status_code, 404)

    def test_login_page_renders(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'billing/login.html')
