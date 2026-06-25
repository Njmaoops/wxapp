const api = require('../../../js/api.js');
const { validateImageFile } = require('../../../js/image-upload.js');

function getErrorMessage(err) {
  if (!err) return '添加失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || err.errMsg || '添加失败，请稍后重试';
}

function normalizeIngredientDrafts(drafts) {
  const normalized = [];
  for (const item of drafts || []) {
    const name = (item.name || '').trim();
    const unit = item.unit === '个' ? '个' : '份';
    const quantity = Number(item.quantity);
    if (!name && !item.quantity) {
      continue;
    }
    if (!name) {
      throw new Error('请填写食材名称');
    }
    if (!Number.isInteger(quantity) || quantity <= 0) {
      throw new Error('食材数量请输入正整数');
    }
    normalized.push({ name, unit, quantity });
  }
  return normalized;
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
    ingredientDrafts: [],
    unitOptions: ['份', '个'],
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

  onAddIngredient() {
    this.setData({
      ingredientDrafts: this.data.ingredientDrafts.concat({
        name: '',
        unit: '份',
        quantity: '1'
      })
    });
  },

  onIngredientInput(e) {
    const index = Number(e.currentTarget.dataset.index);
    const field = e.currentTarget.dataset.field;
    if (!field || index < 0) return;

    const ingredientDrafts = this.data.ingredientDrafts.slice();
    if (!ingredientDrafts[index]) return;
    ingredientDrafts[index] = Object.assign({}, ingredientDrafts[index], {
      [field]: e.detail.value
    });
    this.setData({ ingredientDrafts });
  },

  onIngredientUnitChange(e) {
    const index = Number(e.currentTarget.dataset.index);
    const unit = this.data.unitOptions[Number(e.detail.value)] || '份';
    const ingredientDrafts = this.data.ingredientDrafts.slice();
    if (!ingredientDrafts[index]) return;
    ingredientDrafts[index] = Object.assign({}, ingredientDrafts[index], { unit });
    this.setData({ ingredientDrafts });
  },

  onDeleteIngredient(e) {
    const index = Number(e.currentTarget.dataset.index);
    const ingredientDrafts = this.data.ingredientDrafts.filter((_, itemIndex) => itemIndex !== index);
    this.setData({ ingredientDrafts });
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
    const {
      categories,
      categoryIndex,
      name,
      price,
      description,
      monthlySales,
      imagePath,
      ingredientDrafts
    } = this.data;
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

    let ingredients = [];
    try {
      ingredients = normalizeIngredientDrafts(ingredientDrafts);
    } catch (err) {
      wx.showToast({ title: err.message, icon: 'none' });
      return;
    }

    this.setData({ isSubmitting: true });
    try {
      const product = await api.createMenuProduct(imagePath, {
        name: normalizedName,
        categoryId: category.id,
        categoryName: category.name,
        price: String(normalizedPrice),
        description: description.trim(),
        monthlySales: monthlySales.trim()
      });
      let ingredientError = '';
      if (ingredients.length && product && product.id) {
        try {
          await api.updateProductIngredients(product.id, ingredients);
        } catch (err) {
          ingredientError = getErrorMessage(err);
        }
      }
      if (ingredientError) {
        wx.showModal({
          title: '菜品已添加',
          content: `食材清单保存失败：${ingredientError}`,
          showCancel: false
        });
      } else {
        wx.showToast({ title: '添加成功', icon: 'success' });
      }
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
