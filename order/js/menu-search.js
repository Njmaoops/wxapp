function normalizeKeyword(value) {
  return String(value || '').trim().toLowerCase();
}

function searchProducts(products, keyword) {
  const normalizedKeyword = normalizeKeyword(keyword);
  if (!normalizedKeyword) return [];

  return (Array.isArray(products) ? products : []).filter(product =>
    String((product && product.name) || '').toLowerCase().includes(normalizedKeyword)
  );
}

module.exports = {
  normalizeKeyword,
  searchProducts
};
