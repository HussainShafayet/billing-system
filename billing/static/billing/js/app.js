const page = document.body.dataset.page;
const api = {
    products: '/api/products/',
    customers: '/api/customers/',
    bills: '/api/bills/',
    sales: '/api/sales/',
};

async function apiRequest(url, method = 'GET', body = null) {
    const options = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) options.body = JSON.stringify(body);
    const response = await fetch(url, options);
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || 'API request failed');
    }
    return response.json();
}

function getValue(id) {
    return document.getElementById(id)?.value || '';
}

function setValue(id, value) {
    const el = document.getElementById(id);
    if (el) el.value = value;
}

function formatMoney(amount) {
    return parseFloat(amount || 0).toFixed(2);
}

async function loadProducts(search = '') {
    const url = search ? `${api.products}?search=${encodeURIComponent(search)}` : api.products;
    return apiRequest(url);
}

function renderProductTable(products) {
    const tbody = document.getElementById('product-table-body');
    if (!tbody) return;
    tbody.innerHTML = products.map(product => `
        <tr>
            <td>${product.product_id}</td>
            <td>${product.name}</td>
            <td>${product.category}</td>
            <td>$${formatMoney(product.price)}</td>
            <td>${product.stock_quantity}</td>
            <td>
                <button onclick="editProduct(${product.product_id})">Edit</button>
                <button onclick="deleteProduct(${product.product_id})">Delete</button>
            </td>
        </tr>
    `).join('');
}

async function renderProductSelect() {
    const select = document.getElementById('product_select');
    if (!select) return;
    const products = await loadProducts();
    select.innerHTML = products.map(product => `
        <option value="${product.product_id}" data-price="${product.price}">
            ${product.name} (${product.stock_quantity} in stock)
        </option>
    `).join('');
}

async function renderCustomerSelect() {
    const select = document.getElementById('customer_select');
    if (!select) return;
    const customers = await apiRequest(api.customers);
    select.innerHTML = '<option value="">Select Customer</option>' + customers.map(customer => `
        <option value="${customer.customer_id}">${customer.name}</option>
    `).join('');
}

async function editProduct(productId) {
    const product = await apiRequest(`${api.products}${productId}/`);
    setValue('product-id', product.product_id);
    setValue('name', product.name);
    setValue('category', product.category);
    setValue('price', product.price);
    setValue('stock_quantity', product.stock_quantity);
    document.getElementById('product-form-title').textContent = 'Edit Product';
}

function resetProductForm() {
    setValue('product-id', '');
    setValue('name', '');
    setValue('category', '');
    setValue('price', '');
    setValue('stock_quantity', '');
    document.getElementById('product-form-title').textContent = 'Add New Product';
}

async function saveProduct(event) {
    event.preventDefault();
    const productId = getValue('product-id');
    const productData = {
        name: getValue('name').trim(),
        category: getValue('category').trim(),
        price: parseFloat(getValue('price')),
        stock_quantity: parseInt(getValue('stock_quantity'), 10),
    };
    if (!productData.name || productData.price <= 0 || productData.stock_quantity < 0) {
        alert('Please fill in valid product details.');
        return;
    }
    if (productId) {
        await apiRequest(`${api.products}${productId}/`, 'PUT', productData);
    } else {
        await apiRequest(api.products, 'POST', productData);
    }
    resetProductForm();
    const search = document.getElementById('search')?.value || '';
    renderProductTable(await loadProducts(search));
}

async function deleteProduct(productId) {
    if (!confirm('Delete this product?')) return;
    await apiRequest(`${api.products}${productId}/`, 'DELETE');
    const search = document.getElementById('search')?.value || '';
    renderProductTable(await loadProducts(search));
}

async function initProductPage() {
    const searchInput = document.getElementById('search');
    if (searchInput) {
        searchInput.addEventListener('input', async () => {
            renderProductTable(await loadProducts(searchInput.value));
        });
    }
    const form = document.getElementById('product-form');
    if (form) {
        form.addEventListener('submit', saveProduct);
    }
    document.getElementById('cancel-edit')?.addEventListener('click', resetProductForm);
    renderProductTable(await loadProducts());
}

let invoiceItems = [];

function renderInvoiceLines() {
    const tbody = document.getElementById('invoice-lines');
    if (!tbody) return;
    tbody.innerHTML = invoiceItems.map(item => `
        <tr>
            <td>${item.product_name}</td>
            <td>${item.quantity}</td>
            <td>$${formatMoney(item.price)}</td>
            <td>$${formatMoney(item.line_total)}</td>
        </tr>
    `).join('');

    const subtotal = invoiceItems.reduce((sum, item) => sum + item.line_total, 0);
    const vatPercentage = parseFloat(getValue('vat_percentage')) || 0;
    const discountAmount = parseFloat(getValue('discount_amount')) || 0;
    const vatAmount = subtotal * (vatPercentage / 100);
    const total = subtotal + vatAmount - discountAmount;

    document.getElementById('invoice-subtotal').textContent = formatMoney(subtotal);
    document.getElementById('invoice-vat').textContent = formatMoney(vatAmount);
    document.getElementById('invoice-discount').textContent = formatMoney(discountAmount);
    document.getElementById('invoice-total').textContent = formatMoney(total);
}

async function addInvoiceLine() {
    const customerSelect = getValue('customer_select');
    const customerName = getValue('customer_name').trim();
    const select = document.getElementById('product_select');
    const quantity = parseInt(getValue('quantity'), 10);
    const productId = parseInt(select.value, 10);
    const selectedOption = select.selectedOptions[0];
    const price = parseFloat(selectedOption.dataset.price);
    const productName = selectedOption.textContent.split(' (')[0];

    if (!customerSelect && !customerName) {
        alert('Please select a customer or enter the customer name before adding line items.');
        return;
    }
    if (!productId || quantity < 1) {
        alert('Choose a product and enter a valid quantity.');
        return;
    }

    invoiceItems.push({
        product: productId,
        product_name: productName,
        quantity,
        price,
        line_total: quantity * price,
    });
    renderInvoiceLines();
}

async function saveBill() {
    const customerId = getValue('customer_select');
    const customerName = getValue('customer_name').trim();
    const vatPercentage = parseFloat(getValue('vat_percentage')) || 0;
    const discountAmount = parseFloat(getValue('discount_amount')) || 0;

    if ((!customerId && !customerName) || invoiceItems.length === 0) {
        alert('Please select or enter customer name and add at least one line item.');
        return;
    }

    const details = invoiceItems.map(item => ({
        product: item.product,
        quantity: item.quantity,
        price: item.price,
    }));

    const billData = {
        customer: customerId ? parseInt(customerId) : null,
        customer_name: customerName,
        vat_percentage: vatPercentage,
        discount_amount: discountAmount,
        details
    };

    const bill = await apiRequest(api.bills, 'POST', billData);
    window.location.href = `/invoice/${bill.bill_id}/`;
}

async function initBillingPage() {
    await renderProductSelect();
    await renderCustomerSelect();
    document.getElementById('add-line')?.addEventListener('click', addInvoiceLine);
    document.getElementById('save-bill')?.addEventListener('click', saveBill);
    // Update totals when VAT or discount changes
    ['vat_percentage', 'discount_amount'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderInvoiceLines);
    });
}

async function renderSalesChart(monthlySales) {
    const ctx = document.getElementById('salesChart');
    if (!ctx) return;
    
    const labels = monthlySales.map(item => {
        const date = new Date(item.month);
        return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short' });
    });
    const data = monthlySales.map(item => item.total);
    
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Monthly Sales',
                data: data,
                borderColor: '#1d4ed8',
                backgroundColor: 'rgba(29, 78, 216, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '$' + value.toFixed(2);
                        }
                    }
                }
            }
        }
    });
}

async function initDashboardPage() {
    // Get monthly sales data from template (passed via Django context)
    const monthlySales = JSON.parse(document.getElementById('monthly-sales-data')?.textContent || '[]');
    renderSalesChart(monthlySales);
}
    const bills = await apiRequest(api.sales);
    const tbody = document.getElementById('sales-table-body');
    if (!tbody) return;
    tbody.innerHTML = bills.map(bill => `
        <tr>
            <td>${bill.bill_id}</td>
            <td>${bill.customer_name}</td>
            <td>${new Date(bill.date).toLocaleString()}</td>
            <td>$${formatMoney(bill.total_amount)}</td>
            <td><a class="button" href="/invoice/${bill.bill_id}/">View Invoice</a></td>
        </tr>
    `).join('');
}

async function initSalesHistoryPage() {
    const searchInput = document.getElementById('sales-search');
    if (searchInput) {
        searchInput.addEventListener('input', async () => {
            const bills = await apiRequest(api.sales);
            const filtered = bills.filter(item =>
                item.customer_name.toLowerCase().includes(searchInput.value.toLowerCase())
            );
            const tbody = document.getElementById('sales-table-body');
            if (!tbody) return;
            tbody.innerHTML = filtered.map(bill => `
                <tr>
                    <td>${bill.bill_id}</td>
                    <td>${bill.customer_name}</td>
                    <td>${new Date(bill.date).toLocaleString()}</td>
                    <td>$${formatMoney(bill.total_amount)}</td>
                    <td><a class="button" href="/invoice/${bill.bill_id}/">View Invoice</a></td>
                </tr>
            `).join('');
        });
    }
    await renderSalesHistory();
}

window.addEventListener('DOMContentLoaded', () => {
    if (page === 'dashboard') {
        initDashboardPage();
    } else if (page === 'products') {
        initProductPage();
    } else if (page === 'billing') {
        initBillingPage();
    } else if (page === 'sales-history') {
        initSalesHistoryPage();
    }
});
