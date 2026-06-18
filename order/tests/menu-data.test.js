const test = require('node:test');
const assert = require('node:assert/strict');

const {
  CATEGORIES,
  MENU_ITEMS,
  getMenuItemsByCategory
} = require('../js/data.js');

const EXPECTED_COUNTS = {
  pork_stir_fry: 11,
  pork_main: 11,
  chicken: 6,
  beef_lamb: 6,
  seafood: 6,
  egg_tofu: 9,
  leafy_veggie: 9,
  root_veggie: 7
};

test('offline menu keeps all stable product IDs exactly once', () => {
  assert.equal(MENU_ITEMS.length, 65);
  assert.deepEqual(
    MENU_ITEMS.map(item => item.id).sort((a, b) => a - b),
    Array.from({ length: 65 }, (_, index) => index + 1)
  );
});

test('offline menu categories have the expected dish counts', () => {
  assert.equal(CATEGORIES.length, 8);
  assert.deepEqual(
    Object.fromEntries(
      CATEGORIES.map(category => [
        category.id,
        getMenuItemsByCategory(category.id).length
      ])
    ),
    EXPECTED_COUNTS
  );
});

test('every offline menu item references a known category', () => {
  const categoryIds = new Set(CATEGORIES.map(category => category.id));
  assert.equal(
    MENU_ITEMS.every(item => categoryIds.has(item.categoryId)),
    true
  );
});
