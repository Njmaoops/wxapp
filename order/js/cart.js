const STORAGE_KEY = 'food_order_cart';
let items = [];
let onChangeCallbacks = [];

function load() {
  try {
    const saved = wx.getStorageSync(STORAGE_KEY);
    if (Array.isArray(saved)) {
      items = saved;
    } else if (typeof saved === 'string' && saved) {
      items = JSON.parse(saved);
    } else {
      items = [];
    }
  } catch (e) {
    items = [];
  }
}

function save() {
  try {
    wx.setStorageSync(STORAGE_KEY, items);
  } catch (e) {
    // Ignore storage failures and keep the in-memory cart available.
  }
}

function notify() {
  onChangeCallbacks.forEach(cb => cb(items));
}

function itemKey(menuItemId, specName, extraNames) {
  return `${menuItemId}_${specName || 'default'}_${(extraNames || []).sort().join(',')}`;
}

function add(menuItem, specName, extraNames, quantity) {
  const nextQuantity = Math.max(Number(quantity) || 1, 1);
  const key = itemKey(menuItem.id, specName, extraNames);
  const existing = items.find(i => i.key === key);

  if (existing) {
    existing.quantity += nextQuantity;
  } else {
    const spec = menuItem.specs.find(s => s.name === specName) || menuItem.specs[0];
    const extrasPrice = 0;

    items.push({
      key,
      menuItemId: menuItem.id,
      name: menuItem.name,
      image: menuItem.image,
      specName: spec.name,
      extraNames: extraNames || [],
      basePrice: spec.price,
      extrasPrice,
      unitPrice: spec.price,
      quantity: nextQuantity
    });
  }

  save();
  notify();
}

function quickAdd(menuItem) {
  const defaultSpec = menuItem.specs[0];
  add(menuItem, defaultSpec.name, [], 1);
}

function setQuantity(key, quantity) {
  if (quantity <= 0) {
    items = items.filter(i => i.key !== key);
  } else {
    const item = items.find(i => i.key === key);
    if (item) item.quantity = quantity;
  }

  save();
  notify();
}

function decrease(key) {
  const item = items.find(i => i.key === key);
  if (item) {
    setQuantity(key, item.quantity - 1);
  }
}

function increase(key) {
  const item = items.find(i => i.key === key);
  if (item) {
    setQuantity(key, item.quantity + 1);
  }
}

function getItemCount(menuItemId) {
  return items
    .filter(i => i.menuItemId === menuItemId)
    .reduce((sum, i) => sum + i.quantity, 0);
}

function getTotalCount() {
  return items.reduce((sum, i) => sum + i.quantity, 0);
}

function getTotalPrice() {
  return items.reduce((sum, i) => sum + i.unitPrice * i.quantity, 0);
}

function clear() {
  items = [];
  save();
  notify();
}

function getItems() {
  return [...items];
}

function onChange(callback) {
  onChangeCallbacks.push(callback);
}

function offChange(callback) {
  onChangeCallbacks = onChangeCallbacks.filter(cb => cb !== callback);
}

load();

module.exports = {
  add,
  quickAdd,
  setQuantity,
  decrease,
  increase,
  getItemCount,
  getTotalCount,
  getTotalPrice,
  clear,
  getItems,
  onChange,
  offChange
};
