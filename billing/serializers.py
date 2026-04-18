from rest_framework import serializers
from .models import Bill, BillDetail, Product, Customer


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['product_id', 'name', 'category', 'description', 'price', 'stock_quantity']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['customer_id', 'name', 'email', 'phone', 'address']


class BillDetailSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = BillDetail
        fields = ['id', 'bill', 'product', 'product_name', 'quantity', 'price', 'line_total']
        read_only_fields = ['line_total']


class BillSerializer(serializers.ModelSerializer):
    details = BillDetailSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)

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
        bill = Bill.objects.create(customer=customer, customer_name=customer_name, 
                                 vat_percentage=validated_data.get('vat_percentage', 0),
                                 discount_amount=validated_data.get('discount_amount', 0))
        for detail_data in details_data:
            BillDetail.objects.create(bill=bill, **detail_data)
        bill.update_total()
        return bill
