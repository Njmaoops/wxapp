const Cart = require('../../js/cart.js');
const { CATEGORIES, MENU_ITEMS } = require('../../js/data.js');
const { buildCartState, buildOverlayState } = require('../../js/ui-state.js');
const { searchProducts } = require('../../js/menu-search.js');
const api = require('../../js/api.js');

function getCategoryMeta(categories, categoryId) {
  return categories.find(category => category.id === categoryId) || categories[0];
}

function buildMenuSections(categories, products) {
  const safeProducts = Array.isArray(products) ? products : [];

  return (Array.isArray(categories) ? categories : []).map(category => ({
    ...category,
    products: safeProducts.filter(product => product.categoryId === category.id)
  }));
}

function getErrorMessage(err) {
  if (!err) return '下单失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || '下单失败，请稍后重试';
}

function buildOrderPayload(cartItems, totalPrice) {
  return {
    totalAmount: Number(totalPrice),
    remark: '',
    items: cartItems.map(item => ({
      productId: item.menuItemId,
      productName: item.name,
      specName: item.specName,
      properties: item.extraNames || [],
      price: Number(item.unitPrice),
      quantity: Number(item.quantity)
    }))
  };
}

function goToOrderDetail(orderNo) {
  if (!orderNo) return;

  wx.navigateTo({
    url: `/pages/orders/detail/index?orderNo=${encodeURIComponent(orderNo)}`
  });
}

async function requestOrderConfirmationNotice(orderNo) {
  if (!orderNo || typeof wx.requestSubscribeMessage !== 'function') return;

  try {
    const config = await api.getOrderConfirmationNotificationConfig();
    if (!config || !config.configured || !config.templateId) return;

    const result = await new Promise((resolve, reject) => {
      wx.requestSubscribeMessage({
        tmplIds: [config.templateId],
        success: resolve,
        fail: reject
      });
    });
    if (result[config.templateId] !== 'accept') return;

    await api.createOrderConfirmationSubscription(orderNo);
  } catch (err) {
    console.warn('Order confirmation notice unavailable', err);
  }
}

Page({
  data: {
    categories: CATEGORIES,
    allProducts: [], // 缓存从后端获取的所有商品
    selectedCategoryId: CATEGORIES[0].id,
    selectedCategoryName: CATEGORIES[0].name,
    selectedCategoryTip: '',
    selectedCategoryHighlight: '',
    storeName: '小鸡毛大厨的私房菜',
    storeSubtitle: '',
    storeNotice: '',
    heroBgImage: api.getAssetUrl('/images/menu/top.jpg'),
    heroAvatarImage: api.getAssetUrl('/images/menu/right.jpg'),
    pickupTime: 15,
    storeScore: '4.8',
    menuSections: [],
    searchKeyword: '',
    searchResults: [],
    showSearchResults: false,
    targetProductAnchor: '',
    cartItems: [],
    cartMap: {},
    totalCount: 0,
    totalPrice: '0.00',
    showSpecSelector: false,
    selectedProduct: null,
    selectedSpecIndex: 0,
    selectedSpecQuantity: 1,
    selectedProperties: {},
    showCartPopup: false,
    isOverlayVisible: false,
    isSubmittingOrder: false
  },

  onLoad() {
    this.syncCategoryMeta(this.data.selectedCategoryId);
    this.initData();
    this.updateCart();

    this.handleCartChange = () => {
      this.updateCart();
    };

    Cart.onChange(this.handleCartChange);
  },

  onShow() {
    this.updateCart();
    try {
      if (wx.getStorageSync('menuNeedsRefresh')) {
        wx.removeStorageSync('menuNeedsRefresh');
        this.initData();
      }
    } catch (err) {
      console.warn('Menu refresh marker unavailable', err);
    }
  },

  onHide() {
    this.closeOverlays();
  },

  onUnload() {
    if (this.productScrollTimer) {
      clearTimeout(this.productScrollTimer);
      this.productScrollTimer = null;
    }

    if (this.handleCartChange) {
      Cart.offChange(this.handleCartChange);
    }
  },

  async initData() {
    try {
      // 1. 获取店铺信息
      const storeInfo = await api.getStoreInfo();
      if (storeInfo) {
        this.setData({
          storeName: storeInfo.storeName || this.data.storeName,
          storeNotice: storeInfo.notice || this.data.storeNotice
        });
      }

      // 2. 获取菜单数据
      const menuData = await api.getMenuList();
      if (menuData && menuData.categories && menuData.products) {
        const mergedProducts = menuData.products.map(product => ({
          ...product,
          image: api.getAssetUrl(product.image),
          categoryName: (menuData.categories.find(category => category.id === product.categoryId) || {}).name || ''
        }));

        this.setData({
          categories: menuData.categories,
          allProducts: mergedProducts,
          menuSections: buildMenuSections(menuData.categories, mergedProducts)
        });
        
        // 设置默认选中的分类
        if (menuData.categories.length > 0) {
          const defaultCategoryId = menuData.categories[0].id;
          this.setData({ selectedCategoryId: defaultCategoryId });
          this.syncCategoryMeta(defaultCategoryId);
        }
      }
    } catch (err) {
      console.warn('后端API调用失败，使用本地兜底数据', err);
      // 后端不通时，使用本地 data.js 的数据
      const fallbackProducts = MENU_ITEMS.map(product => ({
        ...product,
        image: api.getAssetUrl(product.image),
        categoryName: (CATEGORIES.find(category => category.id === product.categoryId) || {}).name || ''
      }));
      this.setData({
        categories: CATEGORIES,
        allProducts: fallbackProducts,
        menuSections: buildMenuSections(CATEGORIES, fallbackProducts)
      });
    }
  },

  syncCategoryMeta(categoryId) {
    const category = getCategoryMeta(this.data.categories, categoryId);
    if (category) {
      this.setData({
        selectedCategoryName: category.name,
        selectedCategoryTip: category.tip || '',
        selectedCategoryHighlight: category.highlight || ''
      });
    }
  },

  updateCart() {
    const items = Cart.getItems();
    this.setData(buildCartState(items, this.data));
  },

  onCategoryChange(e) {
    const { id } = e.detail;
    
    this.setData(Object.assign({
      selectedCategoryId: id,
      targetProductAnchor: ''
    }, this.getOverlayState({
      showSpecSelector: false,
      selectedProduct: null,
      showCartPopup: false
    })));

    this.syncCategoryMeta(id);
    wx.nextTick(() => {
      this.setData({ targetProductAnchor: `category-${id}` });
    });
  },

  onProductListScroll(e) {
    this.latestProductScrollDetail = e.detail;
    if (this.productScrollTimer) return;

    this.productScrollTimer = setTimeout(() => {
      this.productScrollTimer = null;
      this.syncCategoryFromScroll(this.latestProductScrollDetail);
    }, 80);
  },

  syncCategoryFromScroll(scrollDetail) {
    const sections = this.data.menuSections;
    if (!sections.length || !scrollDetail) return;

    const query = wx.createSelectorQuery();
    query.select('.product-list').boundingClientRect();
    query.selectAll('.menu-category-section').boundingClientRect();
    query.exec(results => {
      const listRect = results && results[0];
      const sectionRects = results && results[1];
      if (!listRect || !sectionRects || !sectionRects.length) return;

      const isAtBottom =
        scrollDetail.scrollHeight - scrollDetail.scrollTop <= listRect.height + 8;
      let activeIndex = 0;

      if (isAtBottom) {
        activeIndex = sections.length - 1;
      } else {
        const activationLine = listRect.top + 8;
        sectionRects.forEach((rect, index) => {
          if (rect.top <= activationLine) {
            activeIndex = index;
          }
        });
      }

      const activeSection = sections[activeIndex];
      if (!activeSection || activeSection.id === this.data.selectedCategoryId) return;

      this.setData({
        selectedCategoryId: activeSection.id
      });
      this.syncCategoryMeta(activeSection.id);
    });
  },

  onSearchInput(e) {
    const searchKeyword = e.detail.value || '';
    this.setData({
      searchKeyword,
      searchResults: searchProducts(this.data.allProducts, searchKeyword),
      showSearchResults: !!searchKeyword.trim()
    });
  },

  onSearchFocus() {
    if (this.data.searchKeyword.trim()) {
      this.setData({ showSearchResults: true });
    }
  },

  clearSearch() {
    this.setData({
      searchKeyword: '',
      searchResults: [],
      showSearchResults: false
    });
  },

  onSearchResultTap(e) {
    const productId = Number(e.currentTarget.dataset.productId);
    const product = this.data.allProducts.find(item => Number(item.id) === productId);
    if (!product) return;

    this.setData({
      selectedCategoryId: product.categoryId,
      searchKeyword: '',
      searchResults: [],
      showSearchResults: false,
      targetProductAnchor: ''
    });
    this.syncCategoryMeta(product.categoryId);

    wx.nextTick(() => {
      this.setData({ targetProductAnchor: `product-${product.id}` });
    });
  },

  onProductAdd(e) {
    const { item } = e.detail;
    if (!item) {
      return;
    }

    this.openSpecSelector(item);
  },

  onProductCardTap(e) {
    const { item } = e.detail;
    this.openSpecSelector(item);
  },

  onProductDecrease(e) {
    const { item } = e.detail;
    const cartItems = this.data.cartItems.filter(cartItem => cartItem.menuItemId === item.id);

    if (cartItems.length > 0) {
      Cart.decrease(cartItems[0].key);
    }
  },

  noop() {},

  onSpecSelect(e) {
    const index = Number(e.currentTarget.dataset.index) || 0;
    this.setData({ selectedSpecIndex: index });
  },

  onPropertySelect(e) {
    const groupIndex = Number(e.currentTarget.dataset.groupIndex);
    const optionIndex = Number(e.currentTarget.dataset.optionIndex);
    this.setData({
      [`selectedProperties.${groupIndex}`]: optionIndex
    });
  },

  onSpecQuantityIncrease() {
    this.setData({ selectedSpecQuantity: this.data.selectedSpecQuantity + 1 });
  },

  onSpecQuantityDecrease() {
    if (this.data.selectedSpecQuantity <= 1) return;

    this.setData({ selectedSpecQuantity: this.data.selectedSpecQuantity - 1 });
  },

  onSpecAdd() {
    const { selectedProduct, selectedSpecIndex, selectedSpecQuantity, selectedProperties } = this.data;
    if (!selectedProduct || !selectedProduct.specs || !selectedProduct.specs[selectedSpecIndex]) return;

    const specName = selectedProduct.specs[selectedSpecIndex].name;
    const properties = [];
    if (selectedProduct.propertyGroups) {
      selectedProduct.propertyGroups.forEach((group, index) => {
        const optionIndex = selectedProperties[index] || 0;
        if (group.options && group.options[optionIndex]) {
          properties.push(group.options[optionIndex].name);
        }
      });
    }

    Cart.add(selectedProduct, specName, properties, selectedSpecQuantity);
    this.closeSpecSelector();
  },

  onSpecClose() {
    this.closeSpecSelector();
  },

  onCartTap() {
    this.setData(this.getOverlayState({
      showSpecSelector: false,
      selectedProduct: null,
      showCartPopup: true
    }));
  },

  onCartPopupClose() {
    this.setData(this.getOverlayState({ showCartPopup: false }));
  },

  onCartItemIncrease(e) {
    const { key } = e.detail;
    Cart.increase(key);
  },

  onCartItemDecrease(e) {
    const { key } = e.detail;
    Cart.decrease(key);
  },

  onCartClear() {
    Cart.clear();
    this.setData(this.getOverlayState({ showCartPopup: false }));
  },

  async onCheckout() {
    if (!this.data.totalCount || this.data.isSubmittingOrder) {
      return;
    }

    const orderPayload = buildOrderPayload(this.data.cartItems, this.data.totalPrice);
    if (!orderPayload.items.length) {
      wx.showToast({
        title: '购物车为空',
        icon: 'none'
      });
      return;
    }

    this.setData({ isSubmittingOrder: true });
    wx.showLoading({
      title: '正在下单',
      mask: true
    });

    try {
      const orderResult = await api.submitOrder(orderPayload);
      const orderNo = orderResult.orderNo || orderResult.orderId;
      Cart.clear();
      this.closeOverlays();
      wx.hideLoading();
      this.setData({ isSubmittingOrder: false });
      await requestOrderConfirmationNotice(orderNo);
      goToOrderDetail(orderNo);
      return;
    } catch (err) {
      wx.showToast({
        title: getErrorMessage(err),
        icon: 'none'
      });
    } finally {
      wx.hideLoading();
      this.setData({ isSubmittingOrder: false });
    }
  },

  getOverlayState(nextState) {
    return buildOverlayState(this.data, nextState);
  },

  openSpecSelector(item) {
    let selectedProperties = {};
    if (item.propertyGroups) {
      item.propertyGroups.forEach((_, index) => {
        selectedProperties[index] = 0;
      });
    }

    this.setData(Object.assign({
      selectedSpecIndex: 0,
      selectedSpecQuantity: 1,
      selectedProperties
    }, this.getOverlayState({
      showSpecSelector: true,
      selectedProduct: item,
      showCartPopup: false
    })));
  },

  closeSpecSelector() {
    this.setData(Object.assign({
      selectedSpecIndex: 0,
      selectedSpecQuantity: 1
    }, this.getOverlayState({
      showSpecSelector: false,
      selectedProduct: null
    })));
  },

  closeOverlays() {
    this.setData(this.getOverlayState({
      showSpecSelector: false,
      selectedProduct: null,
      showCartPopup: false
    }));
  },

  onShareAppMessage() {
    return {
      title: this.data.storeName,
      path: '/pages/index/index'
    };
  }
});
