const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');

const { buildCartState, buildOverlayState } = require('../js/ui-state.js');

function loadCartModule(initialItems) {
  const modulePath = path.resolve(__dirname, '../js/cart.js');
  const storage = {
    food_order_cart: initialItems
  };

  global.wx = {
    getStorageSync(key) {
      return storage[key];
    },
    setStorageSync(key, value) {
      storage[key] = value;
    }
  };

  delete require.cache[require.resolve(modulePath)];

  return {
    cart: require(modulePath),
    storage
  };
}

function createMenuItem() {
  return {
    id: 1,
    name: '生椰丝绒拿铁',
    image: '/images/menu/latte.png',
    specs: [
      { name: '中杯', price: 19 },
      { name: '大杯', price: 22 }
    ]
  };
}

test('buildOverlayState keeps only one overlay active at a time', () => {
  const nextState = buildOverlayState(
    {
      showSpecSelector: false,
      selectedProduct: null,
      showCartPopup: false
    },
    {
      showSpecSelector: true,
      selectedProduct: { id: 1 },
      showCartPopup: true
    }
  );

  assert.equal(nextState.showSpecSelector, true);
  assert.equal(nextState.showCartPopup, false);
  assert.deepEqual(nextState.selectedProduct, { id: 1 });
  assert.equal(nextState.isOverlayVisible, true);
});

test('buildCartState keeps an explicitly opened empty cart popup visible', () => {
  const nextState = buildCartState([], {
    showSpecSelector: false,
    showCartPopup: true
  });

  assert.equal(nextState.totalCount, 0);
  assert.equal(nextState.totalPrice, '0.00');
  assert.deepEqual(nextState.cartMap, {});
  assert.equal(nextState.showCartPopup, true);
  assert.equal(nextState.isOverlayVisible, true);
});

test('buildCartState keeps overlay visible when spec selector remains open', () => {
  const nextState = buildCartState([], {
    showSpecSelector: true,
    showCartPopup: false
  });

  assert.equal(nextState.showCartPopup, false);
  assert.equal(nextState.isOverlayVisible, true);
});

test('cart add merges the same sku and persists the latest quantity', () => {
  const { cart, storage } = loadCartModule([]);
  const product = createMenuItem();

  cart.add(product, '中杯', [], 1);
  cart.add(product, '中杯', [], 2);

  const items = cart.getItems();
  assert.equal(items.length, 1);
  assert.equal(items[0].quantity, 3);
  assert.equal(storage.food_order_cart[0].quantity, 3);

  delete global.wx;
});

test('cart add keeps different specs as separate lines', () => {
  const { cart } = loadCartModule([]);
  const product = createMenuItem();

  cart.add(product, '中杯', [], 1);
  cart.add(product, '大杯', [], 1);

  const items = cart.getItems();
  assert.equal(items.length, 2);
  assert.deepEqual(
    items.map(item => item.specName).sort(),
    ['中杯', '大杯']
  );

  delete global.wx;
});
