// Pasal Sathi POS Engine - 100% Bilingual & High-Performance

let cart = [];
let selectedCustomer = null;
let currentPaymentMethod = 'cash';

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initHotkeys();
    renderCart();
    
    const searchInput = document.getElementById('pos-search-input');
    if (searchInput) {
        searchInput.focus();
    }
});

// Keyboard Hotkeys
function initHotkeys() {
    window.addEventListener('keydown', (e) => {
        if (e.key === 'F2') {
            e.preventDefault();
            const searchInput = document.getElementById('pos-search-input');
            if (searchInput) searchInput.focus();
        } else if (e.key === 'F4') {
            e.preventDefault();
            selectPaymentMethod('cash');
        } else if (e.key === 'F8') {
            e.preventDefault();
            selectPaymentMethod('fonepay');
        } else if (e.key === 'F9') {
            e.preventDefault();
            selectPaymentMethod('udharo');
        } else if (e.key === 'Escape') {
            const modal = document.getElementById('receipt-modal');
            if (modal && !modal.classList.contains('hidden')) {
                closeReceiptModal();
            } else if (cart.length > 0) {
                const confirmMsg = typeof ACTIVE_LANG !== 'undefined' && ACTIVE_LANG === 'en' 
                    ? 'Clear all items from the cart?' 
                    : 'के तपाईं कार्ट खाली गर्न चाहनुहुन्छ?';
                if (confirm(confirmMsg)) {
                    clearCart();
                }
            }
        }
    });
}

// Add product to cart
function addToCart(product) {
    const existing = cart.find(item => item.id === product.id);
    if (existing) {
        existing.quantity += 1;
    } else {
        cart.push({
            id: product.id,
            name: product.name,
            barcode: product.barcode,
            price: parseFloat(product.price),
            cost_price: parseFloat(product.cost_price || 0),
            quantity: 1,
            unit: product.unit || ''
        });
    }
    renderCart();
}

// Update quantity
function updateQty(productId, delta) {
    const item = cart.find(i => i.id === productId);
    if (!item) return;

    item.quantity += delta;
    if (item.quantity <= 0) {
        cart = cart.filter(i => i.id !== productId);
    }
    renderCart();
}

function setQty(productId, newQty) {
    const qty = parseFloat(newQty);
    if (isNaN(qty) || qty <= 0) {
        cart = cart.filter(i => i.id !== productId);
    } else {
        const item = cart.find(i => i.id === productId);
        if (item) item.quantity = qty;
    }
    renderCart();
}

function removeFromCart(productId) {
    cart = cart.filter(i => i.id !== productId);
    renderCart();
}

function clearCart() {
    cart = [];
    renderCart();
}

// Calculate totals
function getTotals() {
    let subtotal = 0;
    cart.forEach(item => {
        subtotal += item.price * item.quantity;
    });

    const discountInput = document.getElementById('pos-discount');
    const discount = discountInput ? (parseFloat(discountInput.value) || 0) : 0;

    const total = Math.max(0, subtotal - discount);
    return { subtotal, discount, total };
}

// Render Cart Table
function renderCart() {
    const container = document.getElementById('cart-items-container');
    const emptyState = document.getElementById('cart-empty-state');
    const subtotalEl = document.getElementById('cart-subtotal');
    const grandTotalEl = document.getElementById('cart-grand-total');
    const countEl = document.getElementById('cart-item-count');

    if (!container) return;

    const currency = typeof CURRENCY_SYM !== 'undefined' ? CURRENCY_SYM : 'रु.';
    const removeLabel = typeof LABEL_REMOVE !== 'undefined' ? LABEL_REMOVE : 'हटाउनुहोस्';
    const { subtotal, discount, total } = getTotals();

    if (cart.length === 0) {
        container.innerHTML = '';
        if (emptyState) emptyState.classList.remove('hidden');
        if (countEl) countEl.innerText = '0';
    } else {
        if (emptyState) emptyState.classList.add('hidden');
        if (countEl) countEl.innerText = cart.length;

        container.innerHTML = cart.map(item => {
            const itemTotal = (item.price * item.quantity).toFixed(2);
            return `
                <div class="flex items-center justify-between p-3 bg-pure-white rounded-xl border border-soft-border shadow-2xs hover:border-deep-emerald/40 transition-colors">
                    <div class="min-w-0 flex-1 pr-2">
                        <p class="text-xs font-black text-forest-slate truncate leading-tight">${item.name}</p>
                        <p class="text-[10px] text-muted-grey mt-0.5 truncate">${currency} ${item.price.toFixed(2)} / ${item.unit}</p>
                    </div>
                    
                    <div class="flex items-center gap-1.5">
                        <button onclick="updateQty(${item.id}, -1)" class="w-6 h-6 rounded-lg bg-warm-ivory text-forest-slate hover:bg-soft-mint font-bold text-xs flex items-center justify-center cursor-pointer transition-colors shadow-2xs">-</button>
                        <input type="number" min="1" step="any" value="${item.quantity}" onchange="setQty(${item.id}, this.value)" class="w-10 text-center text-xs font-black bg-transparent border-b border-soft-border focus:outline-none focus:border-deep-emerald" />
                        <button onclick="updateQty(${item.id}, 1)" class="w-6 h-6 rounded-lg bg-warm-ivory text-forest-slate hover:bg-soft-mint font-bold text-xs flex items-center justify-center cursor-pointer transition-colors shadow-2xs">+</button>
                    </div>

                    <div class="text-right pl-3 min-w-[75px]">
                        <p class="text-xs font-black text-deep-emerald">${currency} ${itemTotal}</p>
                        <button onclick="removeFromCart(${item.id})" class="text-[10px] text-red-500 hover:underline cursor-pointer font-semibold">${removeLabel}</button>
                    </div>
                </div>
            `;
        }).join('');
    }

    if (subtotalEl) subtotalEl.innerText = `${currency} ${subtotal.toFixed(2)}`;
    if (grandTotalEl) grandTotalEl.innerText = `${currency} ${total.toFixed(2)}`;

    updateChangeDue();
}

// Payment method selection
function selectPaymentMethod(method) {
    currentPaymentMethod = method;
    
    const cashBtn = document.getElementById('btn-pay-cash');
    const fonepayBtn = document.getElementById('btn-pay-fonepay');
    const udharoBtn = document.getElementById('btn-pay-udharo');
    const udharoSection = document.getElementById('udharo-customer-section');
    const cashSection = document.getElementById('cash-tender-section');

    [cashBtn, fonepayBtn, udharoBtn].forEach(btn => {
        if (btn) btn.classList.remove('ring-2', 'ring-offset-2', 'ring-deep-emerald', 'shadow-md');
    });

    if (method === 'cash') {
        if (cashBtn) cashBtn.classList.add('ring-2', 'ring-offset-2', 'ring-deep-emerald', 'shadow-md');
        if (cashSection) cashSection.classList.remove('hidden');
        if (udharoSection) udharoSection.classList.add('hidden');
    } else if (method === 'fonepay') {
        if (fonepayBtn) fonepayBtn.classList.add('ring-2', 'ring-offset-2', 'ring-deep-emerald', 'shadow-md');
        if (cashSection) cashSection.classList.add('hidden');
        if (udharoSection) udharoSection.classList.add('hidden');
    } else if (method === 'udharo') {
        if (udharoBtn) udharoBtn.classList.add('ring-2', 'ring-offset-2', 'ring-deep-emerald', 'shadow-md');
        if (cashSection) cashSection.classList.add('hidden');
        if (udharoSection) udharoSection.classList.remove('hidden');
    }
}

// Live calculation of change due
function updateChangeDue() {
    const cashInput = document.getElementById('cash-received-input');
    const changeDueEl = document.getElementById('cash-change-due');
    if (!cashInput || !changeDueEl) return;

    const currency = typeof CURRENCY_SYM !== 'undefined' ? CURRENCY_SYM : 'रु.';
    const { total } = getTotals();
    const received = parseFloat(cashInput.value) || 0;
    const change = Math.max(0, received - total);
    changeDueEl.innerText = `${currency} ${change.toFixed(2)}`;
}

// Quick Cash Preset Button
function setCashPreset(amount) {
    const cashInput = document.getElementById('cash-received-input');
    if (cashInput) {
        cashInput.value = amount;
        updateChangeDue();
    }
}

// Submit Checkout
async function processCheckout() {
    const isEn = typeof ACTIVE_LANG !== 'undefined' && ACTIVE_LANG === 'en';

    if (cart.length === 0) {
        alert(isEn ? 'Please add products to cart first.' : 'कृपया पहिले कार्टमा सामान थप्नुहोस्।');
        return;
    }

    const { subtotal, discount, total } = getTotals();
    let customerId = null;
    let customerName = isEn ? "Walk-in Customer" : "खुद्रा ग्राहक";

    if (currentPaymentMethod === 'udharo') {
        const customerSelect = document.getElementById('customer-select');
        if (!customerSelect || !customerSelect.value) {
            alert(isEn ? 'Please select a customer for Credit (Udharo).' : 'कृपया उधारो खाताको लागि ग्राहक छनौट गर्नुहोस्।');
            return;
        }
        customerId = parseInt(customerSelect.value);
        customerName = customerSelect.options[customerSelect.selectedIndex].text;
    }

    const cashInput = document.getElementById('cash-received-input');
    const amountPaid = currentPaymentMethod === 'cash' 
        ? (parseFloat(cashInput ? cashInput.value : 0) || total)
        : (currentPaymentMethod === 'fonepay' ? total : 0);

    const changeDue = Math.max(0, amountPaid - total);

    const payload = {
        customer_id: customerId,
        customer_name: customerName,
        payment_method: currentPaymentMethod,
        subtotal: subtotal,
        discount: discount,
        total_amount: total,
        amount_paid: amountPaid,
        change_due: changeDue,
        items: cart.map(item => ({
            product_id: item.id,
            product_name: item.name,
            quantity: item.quantity,
            unit_price: item.price,
            cost_price: item.cost_price,
            total_price: item.price * item.quantity
        }))
    };

    try {
        const response = await fetch('/api/pos/checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const err = await response.json();
            alert((isEn ? 'Error: ' : 'त्रुटि: ') + (err.detail || 'Failed to complete sale'));
            return;
        }

        const result = await response.json();
        showReceipt(result);
        clearCart();
    } catch (err) {
        console.error(err);
        alert(isEn ? 'Server connection error.' : 'सर्भर जडानमा समस्या भयो।');
    }
}

// Show Receipt Modal
function showReceipt(sale) {
    const modal = document.getElementById('receipt-modal');
    const content = document.getElementById('receipt-content');
    if (!modal || !content) return;

    const isEn = typeof ACTIVE_LANG !== 'undefined' && ACTIVE_LANG === 'en';
    const currency = typeof CURRENCY_SYM !== 'undefined' ? CURRENCY_SYM : 'रु.';
    const shopName = typeof SHOP_NAME !== 'undefined' ? SHOP_NAME : 'पसल साथी किराना स्टोर';
    const shopPan = typeof SHOP_PAN !== 'undefined' ? SHOP_PAN : '३०४८९२११०';
    const shopPhone = typeof SHOP_PHONE !== 'undefined' ? SHOP_PHONE : '९८४१२३४५६७';
    const shopAddress = typeof SHOP_ADDRESS !== 'undefined' ? SHOP_ADDRESS : 'काठमाडौँ';
    const shopFooter = typeof SHOP_FOOTER !== 'undefined' ? SHOP_FOOTER : (isEn ? 'Thank you! Visit again.' : 'फेरि आउनुहोला! धन्यवाद।');

    let itemsHtml = sale.items.map(i => `
        <tr style="border-bottom: 1px dashed #ccc;">
            <td style="padding: 4px 0;">${i.product_name}<br><small style="color: #666;">${i.quantity} x ${currency} ${i.unit_price.toFixed(2)}</small></td>
            <td style="text-align: right; font-weight: bold;">${currency} ${i.total_price.toFixed(2)}</td>
        </tr>
    `).join('');

    content.innerHTML = `
        <div id="printable-receipt" style="font-family: monospace; padding: 10px; max-width: 320px; margin: 0 auto; color: #000;">
            <div style="text-align: center; border-bottom: 1px dashed #000; padding-bottom: 8px; margin-bottom: 8px;">
                <h3 style="margin: 0; font-size: 16px; font-weight: 900;">${shopName}</h3>
                <p style="margin: 2px 0; font-size: 10px;">${isEn ? 'PAN / VAT No:' : 'प्यान / भ्याट नं:'} ${shopPan}</p>
                <p style="margin: 2px 0; font-size: 10px;">${isEn ? 'Phone:' : 'फोन:'} ${shopPhone} | ${shopAddress}</p>
            </div>
            
            <div style="font-size: 11px; margin-bottom: 8px;">
                <div>${isEn ? 'Invoice #' : 'बिल नं:'} <strong>${sale.invoice_number}</strong></div>
                <div>${isEn ? 'Date:' : 'मिति:'} ${new Date(sale.created_at).toLocaleString(isEn ? 'en-US' : 'ne-NP')}</div>
                <div>${isEn ? 'Customer:' : 'ग्राहक:'} ${sale.customer_name}</div>
                <div>${isEn ? 'Payment:' : 'भुक्तानी:'} <strong>${sale.payment_method.toUpperCase()}</strong></div>
            </div>

            <table style="width: 100%; font-size: 11px; border-collapse: collapse;">
                <thead>
                    <tr style="border-bottom: 1px solid #000;">
                        <th style="text-align: left; padding-bottom: 4px;">${isEn ? 'Item Description' : 'विवरण'}</th>
                        <th style="text-align: right; padding-bottom: 4px;">${isEn ? 'Amount' : 'रकम'}</th>
                    </tr>
                </thead>
                <tbody>
                    ${itemsHtml}
                </tbody>
            </table>

            <div style="border-top: 1px dashed #000; margin-top: 8px; padding-top: 6px; font-size: 11px;">
                <div style="display: flex; justify-content: space-between;">
                    <span>${isEn ? 'Subtotal:' : 'खुद रकम:'}</span>
                    <span>${currency} ${sale.subtotal.toFixed(2)}</span>
                </div>
                ${sale.discount > 0 ? `
                <div style="display: flex; justify-content: space-between; color: red;">
                    <span>${isEn ? 'Discount:' : 'छुट:'}</span>
                    <span>- ${currency} ${sale.discount.toFixed(2)}</span>
                </div>` : ''}
                <div style="display: flex; justify-content: space-between; font-weight: bold; font-size: 13px; margin-top: 4px;">
                    <span>${isEn ? 'Grand Total:' : 'जम्मा रकम:'}</span>
                    <span>${currency} ${sale.total_amount.toFixed(2)}</span>
                </div>
                ${sale.payment_method === 'cash' ? `
                <div style="display: flex; justify-content: space-between; font-size: 10px; margin-top: 4px;">
                    <span>${isEn ? 'Tendered:' : 'प्राप्त रकम:'}</span>
                    <span>${currency} ${sale.amount_paid.toFixed(2)}</span>
                </div>
                <div style="display: flex; justify-content: space-between; font-size: 10px;">
                    <span>${isEn ? 'Change Due:' : 'फिर्ता:'}</span>
                    <span>${currency} ${sale.change_due.toFixed(2)}</span>
                </div>` : ''}
            </div>

            <div style="text-align: center; border-top: 1px dashed #000; margin-top: 10px; padding-top: 8px; font-size: 10px;">
                <p style="margin: 0;">${shopFooter}</p>
                <p style="margin: 2px 0; color: #666;">Powered by Pasal Sathi</p>
            </div>
        </div>
    `;

    modal.classList.remove('hidden');
}

function printReceipt() {
    window.print();
}

function closeReceiptModal() {
    const modal = document.getElementById('receipt-modal');
    if (modal) modal.classList.add('hidden');
}

// Product search (matches name, product #, or barcode)
function searchProducts(query) {
    const q = query.toLowerCase().trim();
    const cards = document.querySelectorAll('.product-item-card');
    cards.forEach(card => {
        const name = (card.dataset.name || '').toLowerCase();
        const barcode = (card.dataset.barcode || '').toLowerCase();
        const productNumber = (card.dataset.productNumber || '').toLowerCase();
        if (name.includes(q) || barcode.includes(q) || productNumber.includes(q)) {
            card.classList.remove('hidden');
        } else {
            card.classList.add('hidden');
        }
    });
}

// Handle Barcode / Product Number Scanner Enter Key
function handleSearchKeydown(e) {
    if (e.key === 'Enter') {
        const query = e.target.value.trim();
        if (!query) return;

        let card = document.querySelector(`.product-item-card[data-barcode="${query}"]`);
        if (!card) {
            const upper = query.toUpperCase();
            card = document.querySelector(`.product-item-card[data-product-number="${upper}"]`);
        }
        if (card) {
            card.click();
            e.target.value = '';
            searchProducts('');
        }
    }
}
