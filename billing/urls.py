from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('products/', views.product_page, name='product-list'),
    path('bills/new/', views.new_bill_page, name='new-bill'),
    path('sales/', views.sales_history_page, name='sales-history'),
    path('reports/', views.reports_page, name='reports'),
    path('invoice/<int:bill_id>/', views.invoice_print, name='invoice-print'),
    path('invoice/<int:bill_id>/pdf/', views.invoice_pdf, name='invoice-pdf'),
    path('invoice/<int:bill_id>/email/', views.email_invoice, name='email-invoice'),
    path('suppliers/', views.supplier_page, name='supplier-list'),
    path('stock-purchases/', views.stock_purchase_page, name='stock-purchase-list'),

    path('api/products/', views.ProductListCreateAPIView.as_view(), name='product-list-api'),
    path('api/products/<int:product_id>/', views.ProductRetrieveUpdateDestroyAPIView.as_view(), name='product-detail-api'),
    path('api/customers/', views.CustomerListCreateAPIView.as_view(), name='customer-list-api'),
    path('api/customers/<int:customer_id>/', views.CustomerRetrieveUpdateDestroyAPIView.as_view(), name='customer-detail-api'),
    path('api/bills/', views.BillListCreateAPIView.as_view(), name='bill-list-api'),
    path('api/bills/<int:bill_id>/', views.BillRetrieveAPIView.as_view(), name='bill-detail-api'),
    path('api/sales/', views.SalesHistoryAPIView.as_view(), name='sales-history-api'),
    path('api/bill-details/', views.BillDetailListCreateAPIView.as_view(), name='bill-detail-list-api'),
    path('api/bill-details/<int:pk>/', views.BillDetailRetrieveUpdateDestroyAPIView.as_view(), name='bill-detail-detail-api'),
    path('api/suppliers/', views.SupplierListCreateAPIView.as_view(), name='supplier-list-api'),
    path('api/suppliers/<int:supplier_id>/', views.SupplierRetrieveUpdateDestroyAPIView.as_view(), name='supplier-detail-api'),
    path('api/stock-purchases/', views.StockPurchaseListCreateAPIView.as_view(), name='stock-purchase-list-api'),
    path('api/stock-purchases/<int:purchase_id>/', views.StockPurchaseRetrieveUpdateDestroyAPIView.as_view(), name='stock-purchase-detail-api'),
]
