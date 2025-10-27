console.log("✅ cart.js Loaded");

import { apiRequest } from "./api.js";

const cartContainer = document.getElementById("cart-items");
const loader = document.getElementById("loader");
const subtotalElement = document.getElementById("subtotal");
const totalElement = document.getElementById("total");

async function fetchCart() {
  try {
    showLoader();

    const data = await apiRequest("/api/cart/cart/", "GET");

    if (!data || data.length === 0) {
      cartContainer.innerHTML = `<p class="empty-msg">Your cart is empty!</p>`;
      updateTotals(0, 0);
      hideLoader();
      return;
    }

    renderCart(data);
    calculateTotals(data);
  } catch (error) {
    console.error("❌ Error fetching cart:", error);
    cartContainer.innerHTML = `<p class="error-msg">Failed to load cart!</p>`;
  } finally {
    hideLoader();
  }
}

function renderCart(cart) {
  cartContainer.innerHTML = "";

  cart.forEach((item) => {
    const price = item.book.price;
    const quantity = item.quantity;
    const title = item.book.title || "No Title";
    const image = item.book.image || "/static/img/default-book.png";

    const row = document.createElement("div");
    row.className = "cart-item";
    row.innerHTML = `
            <img src="${image}" alt="${title}">
            <div class="item-info">
                <h4>${title}</h4>
                <p>₹${price} x ${quantity}</p>
            </div>

            <div class="cart-actions">
                <button onclick="changeQty(${item.id}, 'decrease')">−</button>
                <span>${quantity}</span>
                <button onclick="changeQty(${item.id}, 'increase')">+</button>
            </div>

            <button class="delete-btn" onclick="deleteItem(${item.id})">
                <i class="fas fa-trash"></i>
            </button>
        `;
    cartContainer.appendChild(row);
  });
}

async function changeQty(itemId, action) {
  try {
    showLoader();

    await apiRequest(`/api/cart/${action}/`, "PATCH", {
      item_id: itemId,
    });

    fetchCart();
  } catch (error) {
    console.error("❌ Quantity update error:", error);
  }
}

async function deleteItem(itemId) {
  try {
    showLoader();
    await apiRequest(`/api/cart/cart/${itemId}/`, "DELETE");
    fetchCart();
  } catch (error) {
    console.error("❌ Delete failed:", error);
  }
}

function calculateTotals(cart) {
  let subtotal = 0;

  cart.forEach((item) => {
    subtotal += item.book.price * item.quantity;
  });

  updateTotals(subtotal, subtotal); 
}

function updateTotals(subtotal, total) {
  subtotalElement.innerText = `₹${subtotal}`;
  totalElement.innerText = `₹${total}`;
}

function showLoader() {
  loader.style.display = "block";
}
function hideLoader() {
  loader.style.display = "none";
}

window.changeQty = changeQty;
window.deleteItem = deleteItem;

fetchCart();
