from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import ValidationError as DRFValidationError

from .models import Bill, BillDetail, Product, Customer, Supplier, StockPurchase


class ProductSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))

    class Meta:
        model = Product
        fields = ['product_id', 'name', 'barcode', 'category', 'description', 'price', 'stock_quantity']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['customer_id', 'name', 'email', 'phone', 'address']


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ['supplier_id', 'name', 'company', 'email', 'phone', 'address']


class StockPurchaseSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = StockPurchase
        fields = ['purchase_id', 'supplier', 'supplier_name', 'product', 'product_name',
                  'quantity', 'cost_price', 'total_cost', 'date', 'notes']
        read_only_fields = ['purchase_id', 'total_cost', 'date']


class BillDetailSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = BillDetail
        fields = ['id', 'bill', 'product', 'product_name', 'quantity', 'price', 'line_total']
        read_only_fields = ['line_total']


class BillSerializer(serializers.ModelSerializer):
    details = BillDetailSerializer(many=True, read_only=True)
    customer_name = serializers.SerializerMethodField()

    def get_customer_name(self, obj):
        if obj.customer:
            return obj.customer.name
        return obj.customer_name or '-'

    class Meta:
        model = Bill
        fields = ['bill_id', 'customer', 'customer_name', 'date', 'total_amount', 'vat_percentage', 'discount_amount', 'details']
        read_only_fields = ['bill_id', 'date', 'total_amount']


class BillDetailCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillDetail
        fields = ['product', 'quantity', 'price']
        extra_kwargs = {'price': {'required': False}}


class BillCreateSerializer(serializers.ModelSerializer):
    details = BillDetailCreateSerializer(many=True)

    class Meta:
        model = Bill
        fields = ['bill_id', 'customer', 'customer_name', 'details', 'date', 'total_amount', 'vat_percentage', 'discount_amount']
        read_only_fields = ['bill_id', 'date', 'total_amount']

    def create(self, validated_data):
        details_data = validated_data.pop('details')
        customer = validated_data.pop('customer', None)
        customer_name = validated_data.pop('customer_name', '')
        try:
            with transaction.atomic():
                bill = Bill.objects.create(
                    customer=customer,
                    customer_name=customer_name,
                    vat_percentage=validated_data.get('vat_percentage', 0),
                    discount_amount=validated_data.get('discount_amount', 0),
                )
                for detail_data in details_data:
                    BillDetail.objects.create(bill=bill, **detail_data)
                bill.update_total()
                return bill
        except DjangoValidationError as e:
            raise DRFValidationError({'details': e.messages})
