const api = require('../../../js/api.js');
const { validateImageFile } = require('../../../js/image-upload.js');

function getErrorMessage(err) {
  if (!err) return '更新失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || err.errMsg || '更新失败，请稍后重试';
}

function normalizeProducts(products) {
  return (Array.isArray(products) ? products : []).map(product => ({
    ...product,
    imageUrl: api.getAssetUrl(product.image)
  }));
}

Page({
  data: {
    categories: [],
    allProducts: [],
    products: [],
    categoryIndex: 0,
    productIndex: 0,
    selectedProduct: null,
    currentImageUrl: '',
    imagePath: '',
    isSubmitting: false,
    isLoading: true
  },

  onLoad() {
    this.loadMenu();
  },

  async loadMenu() {
    this.setData({ isLoading: true });
    try {
      const menuData = await api.getMenuList();
      const categories = (menuData && menuData.categories) || [];
      const allProducts = normalizeProducts(menuData && menuData.products);
      this.setData({
        categories,
        allProducts,
        categoryIndex: 0,
        productIndex: 0,
        isLoading: false
      });
      this.syncProducts();
    } catch (err) {
      this.setData({ isLoading: false });
      wx.showModal({
        title: '加载失败',
        content: getErrorMessage(err),
        showCancel: false
      });
    }
  },

  syncProducts(nextProductIndex = 0) {
    const category = this.data.categories[this.data.categoryIndex];
    const products = category
      ? this.data.allProducts.filter(product => product.categoryId === category.id)
      : this.data.allProducts;
    const productIndex = Math.min(Math.max(nextProductIndex, 0), Math.max(products.length - 1, 0));
    const selectedProduct = products[productIndex] || null;

    this.setData({
      products,
      productIndex,
      selectedProduct,
      currentImageUrl: selectedProduct ? selectedProduct.imageUrl : '',
      imagePath: ''
    });
  },

  onCategoryChange(e) {
    this.setData({
      categoryIndex: Number(e.detail.value) || 0
    });
    this.syncProducts();
  },

  onProductChange(e) {
    this.syncProducts(Number(e.detail.value) || 0);
  },

  chooseImage() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      sizeType: ['compressed'],
      success: (res) => {
        const file = res.tempFiles && res.tempFiles[0];
        if (validateImageFile(file)) {
          this.setData({ imagePath: file.tempFilePath });
        }
      }
    });
  },

  async submit() {
    const { selectedProduct, imagePath } = this.data;
    if (!selectedProduct) {
      wx.showToast({ title: '请选择菜品', icon: 'none' });
      return;
    }
    if (!imagePath) {
      wx.showToast({ title: '请先选择新图片', icon: 'none' });
      return;
    }

    this.setData({ isSubmitting: true });
    try {
      const result = await api.uploadMenuImage(imagePath, selectedProduct.id);
      const product = result && result.product;
      const imageUrl = api.getAssetUrl((product && product.image) || (result && result.image));
      const allProducts = this.data.allProducts.map(item => (
        item.id === selectedProduct.id
          ? { ...item, image: (product && product.image) || item.image, imageUrl }
          : item
      ));

      this.setData({
        allProducts,
        currentImageUrl: imageUrl,
        imagePath: ''
      });
      this.syncProducts(this.data.productIndex);
      try {
        wx.setStorageSync('menuNeedsRefresh', true);
      } catch (err) {
        console.warn('Menu refresh marker unavailable', err);
      }
      wx.showToast({ title: '图片已更新', icon: 'success' });
    } catch (err) {
      wx.showModal({
        title: '更新失败',
        content: getErrorMessage(err),
        showCancel: false
      });
    } finally {
      this.setData({ isSubmitting: false });
    }
  }
});
