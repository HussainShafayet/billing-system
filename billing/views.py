from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Bill, BillDetail, Product, Customer
from .serializers import (
    BillCreateSerializer,
    BillDetailSerializer,
    BillSerializer,
    ProductSerializer,
    CustomerSerializer,
)


class ProductListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Product.objects.all()
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(category__icontains=search)
            )
        return queryset


class ProductRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    lookup_field = 'product_id'
    permission_classes = [IsAuthenticated]


class CustomerListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Customer.objects.all()
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(email__icontains=search)
            )
        return queryset


class CustomerRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    lookup_field = 'customer_id'
    permission_classes = [IsAuthenticated]


class BillListCreateAPIView(generics.ListCreateAPIView):
    queryset = Bill.objects.all().order_by('-date')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return BillCreateSerializer
        return BillSerializer


class BillRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Bill.objects.all()
    serializer_class = BillSerializer
    lookup_field = 'bill_id'
    permission_classes = [IsAuthenticated]


class SalesHistoryAPIView(generics.ListAPIView):
    queryset = Bill.objects.all().order_by('-date')
    serializer_class = BillSerializer
    permission_classes = [IsAuthenticated]


class BillDetailListCreateAPIView(generics.ListCreateAPIView):
    queryset = BillDetail.objects.all()
    serializer_class = BillDetailSerializer
    permission_classes = [IsAuthenticated]


class BillDetailRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = BillDetail.objects.all()
    serializer_class = BillDetailSerializer
    permission_classes = [IsAuthenticated]


@login_required
def dashboard(request):
    # Basic stats
    total_products = Product.objects.count()
    total_customers = Customer.objects.count()
    today_sales = Bill.objects.filter(date__date=timezone.localdate()).aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    total_sales = Bill.objects.aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Recent bills (last 5)
    recent_bills = Bill.objects.select_related('customer').order_by('-date')[:5]
    
    # Low stock products (less than 10)
    low_stock_products = Product.objects.filter(stock_quantity__lt=10).order_by('stock_quantity')
    
    # Monthly sales data for chart (last 12 months)
    from django.db.models.functions import TruncMonth
    monthly_sales = Bill.objects.annotate(
        month=TruncMonth('date')
    ).values('month').annotate(
        total=Sum('total_amount')
    ).order_by('month')[:12]
    
    return render(request, 'billing/dashboard.html', {
        'total_products': total_products,
        'total_customers': total_customers,
        'today_sales': today_sales,
        'total_sales': total_sales,
        'recent_bills': recent_bills,
        'low_stock_products': low_stock_products,
        'monthly_sales': list(monthly_sales),
    })


@login_required
def product_page(request):
    if not request.user.groups.filter(name='Admin').exists():
        return redirect('dashboard')  # or show message
    return render(request, 'billing/products.html', {'page_name': 'products'})


@login_required
def new_bill_page(request):
    return render(request, 'billing/new_bill.html', {'page_name': 'billing'})


@login_required
def reports_page(request):
    if not request.user.groups.filter(name='Admin').exists():
        return redirect('dashboard')
    
    # Date range filter
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    bills = Bill.objects.all()
    if start_date:
        bills = bills.filter(date__date__gte=start_date)
    if end_date:
        bills = bills.filter(date__date__lte=end_date)
    
    # Sales summary
    total_sales = bills.aggregate(total=Sum('total_amount'))['total'] or 0
    total_bills = bills.count()
    
    # Top products
    from django.db.models import Count
    top_products = BillDetail.objects.filter(
        bill__in=bills
    ).values('product__name').annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum('line_total')
    ).order_by('-total_revenue')[:10]
    
    # Customer sales
    customer_sales = Bill.objects.filter(
        id__in=bills.values('id')
    ).values('customer_name').annotate(
        total_spent=Sum('total_amount'),
        bill_count=Count('id')
    ).order_by('-total_spent')[:10]
    
    return render(request, 'billing/reports.html', {
        'page_name': 'reports',
        'total_sales': total_sales,
        'total_bills': total_bills,
        'top_products': top_products,
        'customer_sales': customer_sales,
        'start_date': start_date,
        'end_date': end_date,
    })


@login_required
def invoice_print(request, bill_id):
    bill = get_object_or_404(Bill, bill_id=bill_id)
    subtotal = sum(item.line_total for item in bill.details.all())
    vat_amount = subtotal * (bill.vat_percentage / 100)
    context = {
        'bill': bill,
        'subtotal': subtotal,
        'vat_amount': vat_amount,
    }
    return render(request, 'billing/invoice_print.html', context)


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            return render(request, 'billing/login.html', {'error': 'Invalid credentials'})
    return render(request, 'billing/login.html')


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')
