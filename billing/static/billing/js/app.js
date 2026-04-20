const page = document.body.dataset.page;
const api = {
    products: '/api/products/',
    customers: '/api/customers/',
    bills: '/api/bills/',
    sales: '/api/sales/',
};

function getCsrfToken() {
    return document.cookie.split(';').map(c => c.trim()).find(c => c.startsWith('csrftoken='))?.split('=')[1] || '';
}

async function apiRequest(url, method = 'GET', body = null) {
    const headers = { 'Content-Type': 'application/json' };
    if (method !== 'GET') headers['X-CSRFToken'] = getCsrfToken();
    const options = { method, headers };
    if (body) options.body = JSON.stringify(body);
    const response = await fetch(url, options);
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || 'API request failed');
    }
    if (response.status === 204) return null;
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
            <td>${product.barcode || '-'}</td>
            <td>${product.category || '-'}</td>
            <td>৳${formatMoney(product.price)}</td>
            <td>${product.stock_quantity}</td>
            <td>
                <button onclick="editProduct(${product.product_id})">Edit</button>
                <button onclick="deleteProduct(${product.product_id})" class="danger-button">Delete</button>
            </td>
        </tr>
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
    setValue('barcode', product.barcode || '');
    setValue('category', product.category || '');
    setValue('price', product.price);
    setValue('stock_quantity', product.stock_quantity);
    document.getElementById('product-form-title').textContent = 'Edit Product';
}

function resetProductForm() {
    setValue('product-id', '');
    setValue('name', '');
    setValue('barcode', '');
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
        barcode: getValue('barcode').trim(),
        category: getValue('category').trim(),
        price: parseFloat(getValue('price')),
        stock_quantity: parseInt(getValue('stock_quantity'), 10),
    };
    if (!productData.name || productData.price <= 0 || productData.stock_quantity < 0) {
        alert('Please fill in valid product details.');
        return;
    }
    const btn = event.target.querySelector('button[type="submit"]');
    if (btn) { btn.disabled = true; btn.textContent = 'Saving...'; }
    try {
        if (productId) {
            await apiRequest(`${api.products}${productId}/`, 'PUT', productData);
        } else {
            await apiRequest(api.products, 'POST', productData);
        }
        resetProductForm();
        const search = document.getElementById('search')?.value || '';
        renderProductTable(await loadProducts(search));
    } catch (err) {
        alert('Error saving product: ' + err.message);
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = 'Save Product'; }
    }
}

async function deleteProduct(productId) {
    if (!confirm('Delete this product?')) return;
    try {
        await apiRequest(`${api.products}${productId}/`, 'DELETE');
        const search = document.getElementById('search')?.value || '';
        renderProductTable(await loadProducts(search));
    } catch (err) {
        alert('Error deleting product: ' + err.message);
    }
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
                            return '৳' + value.toFixed(2);
                        }
                    }
                }
            }
        }
    });
}

async function initDashboardPage() {
    const monthlySales = JSON.parse(document.getElementById('monthly-sales-data')?.textContent || '[]');
    renderSalesChart(monthlySales);
}

async function renderSalesHistory() {
    const bills = await apiRequest(api.sales);
    const tbody = document.getElementById('sales-table-body');
    if (!tbody) return;
    tbody.innerHTML = bills.map(bill => `
        <tr>
            <td>${bill.bill_id}</td>
            <td>${bill.customer_name}</td>
            <td>${new Date(bill.date).toLocaleString()}</td>
            <td>৳${formatMoney(bill.total_amount)}</td>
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
                    <td>৳${formatMoney(bill.total_amount)}</td>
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
    } else if (page === 'sales-history') {
        initSalesHistoryPage();
    }
});
