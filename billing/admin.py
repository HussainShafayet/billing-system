from django.contrib import admin
from .models import Bill, BillDetail, Product, Customer, Supplier, StockPurchase


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('product_id', 'name', 'category', 'price', 'stock_quantity')
    search_fields = ('name', 'category')
    list_filter = ('category',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('customer_id', 'name', 'email', 'phone')
    search_fields = ('name', 'email')


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('supplier_id', 'name', 'company', 'email', 'phone')
    search_fields = ('name', 'company', 'email')


@admin.register(StockPurchase)
class StockPurchaseAdmin(admin.ModelAdmin):
    list_display = ('purchase_id', 'supplier', 'product', 'quantity', 'cost_price', 'total_cost', 'date')
    list_filter = ('supplier', 'date')
    search_fields = ('product__name', 'supplier__name')
    readonly_fields = ('total_cost', 'date')


class BillDetailInline(admin.TabularInline):
    model = BillDetail
    extra = 0
    readonly_fields = ('product', 'quantity', 'price', 'line_total')


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('bill_id', 'customer_name', 'date', 'total_amount', 'vat_percentage', 'discount_amount')
    list_filter = ('date',)
    search_fields = ('customer_name',)
    inlines = [BillDetailInline]
