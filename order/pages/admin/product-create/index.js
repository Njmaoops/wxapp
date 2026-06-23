const api = require('../../../js/api.js');
const { validateImageFile } = require('../../../js/image-upload.js');

function getErrorMessage(err) {
  if (!err) return '添加失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || err.errMsg || '添加失败，请稍后重试';
}

Page({
  data: {
    categories: [],
    categoryIndex: 0,
    name: '',
    price: '',
    description: '',
    monthlySales: '',
    imagePath: '',
    isSubmitting: false
  },

  onLoad(options) {
    this.loadCategories(options.categoryId);
  },

  async loadCategories(preferredCategoryId) {
    try {
      const menuData = await api.getMenuList();
      const categories = (menuData && menuData.categories) || [];
      const preferredIndex = categories.findIndex(item => item.id === preferredCategoryId);
      this.setData({
        categories,
        categoryIndex: preferredIndex >= 0 ? preferredIndex : 0
      });
    } catch (err) {
      wx.showToast({
        title: '分类加载失败',
        icon: 'none'
      });
    }
  },

  onInput(e) {
    const field = e.currentTarget.dataset.field;
    if (!field) return;
    this.setData({ [field]: e.detail.value });
  },

  onCategoryChange(e) {
    this.setData({ categoryIndex: Number(e.detail.value) || 0 });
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
    const { categories, categoryIndex, name, price, description, monthlySales, imagePath } = this.data;
    const category = categories[categoryIndex];
    const normalizedName = name.trim();
    const normalizedPrice = Number(price);

    if (!imagePath) {
      wx.showToast({ title: '请先选择图片', icon: 'none' });
      return;
    }
    if (!normalizedName) {
      wx.showToast({ title: '请输入菜品名称', icon: 'none' });
      return;
    }
    if (!category) {
      wx.showToast({ title: '请选择菜品分类', icon: 'none' });
      return;
    }
    if (!Number.isFinite(normalizedPrice) || normalizedPrice < 0) {
      wx.showToast({ title: '请输入正确价格', icon: 'none' });
      return;
    }

    this.setData({ isSubmitting: true });
    try {
      await api.createMenuProduct(imagePath, {
        name: normalizedName,
        categoryId: category.id,
        categoryName: category.name,
        price: String(normalizedPrice),
        description: description.trim(),
        monthlySales: monthlySales.trim()
      });
      wx.showToast({ title: '添加成功', icon: 'success' });
      setTimeout(() => {
        try {
          wx.setStorageSync('menuNeedsRefresh', true);
        } catch (err) {
          console.warn('Menu refresh marker unavailable', err);
        }
        wx.navigateBack();
      }, 800);
    } catch (err) {
      wx.showModal({
        title: '添加失败',
        content: getErrorMessage(err),
        showCancel: false
      });
    } finally {
      this.setData({ isSubmitting: false });
    }
  }
});
