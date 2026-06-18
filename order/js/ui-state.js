function buildCartMap(items) {
  return items.reduce((map, item) => {
    map[item.menuItemId] = (map[item.menuItemId] || 0) + item.quantity;
    return map;
  }, {});
}

function getTotalCount(items) {
  return items.reduce((sum, item) => sum + item.quantity, 0);
}

function getTotalPrice(items) {
  return items.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0);
}

function buildCartState(items, currentState) {
  const safeItems = Array.isArray(items) ? items.slice() : [];
  const totalCount = getTotalCount(safeItems);
  const showSpecSelector = !!(currentState && currentState.showSpecSelector);
  const showCartPopup = !!(currentState && currentState.showCartPopup);

  return {
    cartItems: safeItems,
    cartMap: buildCartMap(safeItems),
    totalCount,
    totalPrice: getTotalPrice(safeItems).toFixed(2),
    showCartPopup,
    isOverlayVisible: showSpecSelector || showCartPopup
  };
}

function buildOverlayState(currentState, nextState) {
  const baseState = Object.assign({}, currentState, nextState);
  const showSpecSelector = !!baseState.showSpecSelector;
  const showCartPopup = !showSpecSelector && !!baseState.showCartPopup;

  return {
    showSpecSelector,
    selectedProduct: showSpecSelector ? baseState.selectedProduct || null : null,
    showCartPopup,
    isOverlayVisible: showSpecSelector || showCartPopup
  };
}

module.exports = {
  buildCartState,
  buildOverlayState
};
