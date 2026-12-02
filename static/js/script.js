// آپدیت تعداد سبد خرید
async function updateCartCount() {
    try {
        const res = await fetch("/api/cart");
        const data = await res.json();
        const el = document.getElementById("cartCount");
        if (el) el.textContent = data.count || 0;
    } catch (err) { console.error(err); }
}

// افزودن به سبد خرید
async function addToCart(pid) {
    try {
        const res = await fetch(`/api/cart/add/${pid}`, { method: "POST" });
        const data = await res.json();
        if (data.success) {
            updateCartCount();
            alert("✓ محصول به سبد خرید اضافه شد");
        }
    } catch (err) { console.error(err); }
}

// نمایش صفحه سبد خرید
async function renderCartPage() {
    const container = document.getElementById("cartItems");
    if (!container) return;

    const res = await fetch("/api/cart");
    const data = await res.json();
    const footer = document.getElementById("cartFooter");

    if (!data.items || data.items.length === 0) {
        container.innerHTML = `<div class="empty">سبد خرید شما خالی است 🛒</div>`;
        if (footer) footer.style.display = "none";
        return;
    }

    container.innerHTML = data.items.map(item => `
        <div class="cart-item">
            <div class="cart-item-info">
                <img src="${item.image || 'https://via.placeholder.com/70'}" alt="${item.name}">
                <div>
                    <div class="name">${item.name}</div>
                    <div class="price">${item.subtotal.toLocaleString()} تومان</div>
                </div>
            </div>
            <div class="qty-controls">
                <button onclick="changeQty(${item.id}, ${item.qty + 1})">+</button>
                <span>${item.qty}</span>
                <button onclick="changeQty(${item.id}, ${item.qty - 1})">-</button>
            </div>
            <button class="remove-btn" onclick="removeItem(${item.id})">
                <i class="fa-solid fa-trash"></i>
            </button>
        </div>
    `).join("");

    document.getElementById("cartTotal").textContent = data.total.toLocaleString();
    if (footer) footer.style.display = "flex";
}

// تغییر تعداد محصول
async function changeQty(pid, qty) {
    await fetch(`/api/cart/update/${pid}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ qty: qty })
    });
    renderCartPage();
    updateCartCount();
}

// حذف محصول
async function removeItem(pid) {
    await fetch(`/api/cart/remove/${pid}`, { method: "POST" });
    renderCartPage();
    updateCartCount();
}

// نمایش خلاصه سفارش در صفحه تسویه حساب
async function renderCheckoutSummary() {
    const container = document.getElementById("checkoutSummary");
    if (!container) return;

    const res = await fetch("/api/cart");
    const data = await res.json();

    if (!data.items || data.items.length === 0) {
        window.location.href = "/cart"; // اگه سبد خالی بود برگرد
        return;
    }

    let html = data.items.map(item => `
        <div class="summary-item">
            <span>${item.name} (x${item.qty})</span>
            <span>${item.subtotal.toLocaleString()} تومان</span>
        </div>
    `).join("");

    html += `
        <div class="summary-total">
            <span>مبلغ قابل پرداخت:</span>
            <span>${data.total.toLocaleString()} تومان</span>
        </div>
    `;
    
    container.innerHTML = html;
}

document.addEventListener("DOMContentLoaded", () => {
    updateCartCount();
    if (document.getElementById("cartItems")) {
        renderCartPage();
    }
    if (document.getElementById("checkoutSummary")) {
        renderCheckoutSummary();
    }
});