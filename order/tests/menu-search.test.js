const test = require('node:test');
const assert = require('node:assert/strict');

const { normalizeKeyword, searchProducts } = require('../js/menu-search.js');

const products = [
  { id: 1, name: '青椒肉丝', categoryId: 'pork' },
  { id: 2, name: '番茄牛肉', categoryId: 'beef' },
  { id: 3, name: 'MALTESE Latte', categoryId: 'drink' }
];

test('normalizeKeyword trims whitespace and ignores latin letter case', () => {
  assert.equal(normalizeKeyword('  Latte  '), 'latte');
});

test('searchProducts searches across all categories by product name', () => {
  assert.deepEqual(
    searchProducts(products, '肉').map(product => product.id),
    [1, 2]
  );
});

test('searchProducts handles empty and case-insensitive keywords', () => {
  assert.deepEqual(searchProducts(products, '   '), []);
  assert.deepEqual(
    searchProducts(products, 'latte').map(product => product.id),
    [3]
  );
});
