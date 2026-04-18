from django.contrib import admin
from .models import Bill, BillDetail, Product, Customer


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('product_id', 'name', 'category', 'price', 'stock_quantity')
    search_fields = ('name', 'category')
    list_filter = ('category',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('customer_id', 'name', 'email', 'phone')
    search_fields = ('name', 'email')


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
