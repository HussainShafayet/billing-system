from django.core.exceptions import ValidationError
from django.db import models


class Product(models.Model):
    product_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Bill(models.Model):
    bill_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True)
    customer_name = models.CharField(max_length=200, blank=True)  # Keep for backward compatibility
    date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vat_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        customer = self.customer.name if self.customer else self.customer_name
        return f'Bill #{self.bill_id} - {customer}'

    def update_total(self):
        subtotal = self.details.aggregate(total=models.Sum('line_total'))['total'] or 0
        vat_amount = subtotal * (self.vat_percentage / 100)
        total = subtotal + vat_amount - self.discount_amount
        self.total_amount = max(total, 0)  # Ensure not negative
        self.save(update_fields=['total_amount'])


class BillDetail(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='details', db_column='bill_id')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, db_column='product_id')
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2, editable=False)

    class Meta:
        db_table = 'bill_details'

    def __str__(self):
        return f'{self.quantity} × {self.product.name}'

    def save(self, *args, **kwargs):
        self.price = self.price or self.product.price
        self.line_total = self.quantity * self.price

        if self.quantity < 1:
            raise ValidationError('Quantity must be at least 1.')

        if self.pk:
            previous = BillDetail.objects.get(pk=self.pk)
            if previous.product_id == self.product_id:
                delta = self.quantity - previous.quantity
                if delta != 0:
                    if self.product.stock_quantity - delta < 0:
                        raise ValidationError('Not enough stock for this product.')
                    self.product.stock_quantity -= delta
                    self.product.save(update_fields=['stock_quantity'])
            else:
                previous.product.stock_quantity += previous.quantity
                previous.product.save(update_fields=['stock_quantity'])
                if self.product.stock_quantity - self.quantity < 0:
                    raise ValidationError('Not enough stock for this product.')
                self.product.stock_quantity -= self.quantity
                self.product.save(update_fields=['stock_quantity'])
        else:
            if self.product.stock_quantity < self.quantity:
                raise ValidationError('Not enough stock for this product.')
            self.product.stock_quantity -= self.quantity
            self.product.save(update_fields=['stock_quantity'])

        super().save(*args, **kwargs)
        self.bill.update_total()

    def delete(self, *args, **kwargs):
        self.product.stock_quantity += self.quantity
        self.product.save(update_fields=['stock_quantity'])
        bill = self.bill
        super().delete(*args, **kwargs)
        bill.update_total()
