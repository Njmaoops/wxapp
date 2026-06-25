const api = require('../../js/api.js');
const Cart = require('../../js/cart.js');

const INGREDIENT_OPTIONS = [
  { name: '青椒', unit: '个' },
  { name: '辣椒', unit: '个' },
  { name: '土豆', unit: '个' },
  { name: '番茄', unit: '个' },
  { name: '洋葱', unit: '个' },
  { name: '黄瓜', unit: '个' },
  { name: '茄子', unit: '个' },
  { name: '胡萝卜', unit: '个' },
  { name: '鸡蛋', unit: '个' },
  { name: '莲藕', unit: '份' },
  { name: '冬瓜', unit: '份' },
  { name: '花菜', unit: '份' },
  { name: '西兰花', unit: '份' },
  { name: '空心菜', unit: '份' },
  { name: '生菜', unit: '份' },
  { name: '油麦菜', unit: '份' },
  { name: '菠菜', unit: '份' },
  { name: '豆芽', unit: '份' },
  { name: '韭菜', unit: '份' },
  { name: '香菜', unit: '份' },
  { name: '葱姜蒜', unit: '份' },
  { name: '豆腐', unit: '份' },
  { name: '腐竹', unit: '份' },
  { name: '粉丝', unit: '份' },
  { name: '粉条', unit: '份' },
  { name: '木耳', unit: '份' },
  { name: '花生', unit: '份' },
  { name: '猪肉', unit: '份' },
  { name: '猪肉丝', unit: '份' },
  { name: '排骨', unit: '份' },
  { name: '鸡肉', unit: '份' },
  { name: '牛肉', unit: '份' },
  { name: '羊肉', unit: '份' },
  { name: '虾', unit: '份' },
  { name: '蟹', unit: '份' },
  { name: '鱿鱼', unit: '份' }
];

function getErrorMessage(err) {
  if (!err) return '操作失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || '操作失败，请稍后重试';
}

function buildDisplayItem(item) {
  return Object.assign({}, item, {
    quantityText: `${item.quantity}${item.unit}`,
    updatedAtText: item.updatedAt ? item.updatedAt.slice(5, 16) : ''
  });
}

function createEmptyForm() {
  const ingredient = INGREDIENT_OPTIONS[0];
  return {
    name: ingredient.name,
    quantity: '',
    unit: ingredient.unit,
    ingredientIndex: 0,
    remark: ''
  };
}

function buildIngredientOptions(currentName, currentUnit) {
  const name = (currentName || '').trim();
  if (!name || INGREDIENT_OPTIONS.some(item => item.name === name)) {
    return INGREDIENT_OPTIONS;
  }

  return INGREDIENT_OPTIONS.concat({
    name,
    unit: currentUnit === '个' ? '个' : '份'
  });
}

function filterIngredientOptions(options, keyword) {
  const normalizedKeyword = (keyword || '').trim().toLowerCase();
  if (!normalizedKeyword) return options;

  return options.filter(item => item.name.toLowerCase().includes(normalizedKeyword));
}

function buildFormFromIngredient(name, unit, quantity = '', remark = '') {
  const ingredientOptions = buildIngredientOptions(name, unit);
  const ingredientIndex = Math.max(
    ingredientOptions.findIndex(item => item.name === name),
    0
  );
  const ingredient = ingredientOptions[ingredientIndex] || ingredientOptions[0];

  return {
    ingredientOptions,
    form: {
      name: ingredient.name,
      unit: ingredient.unit,
      ingredientIndex,
      quantity,
      remark
    }
  };
}

function formatShortages(shortages) {
  return (shortages || [])
    .map(item => `${item.name}${item.shortageQuantity}${item.unit}`)
    .join('，');
}

function formatRecommendation(item, statusText) {
  const product = item.product || {};
  return {
    product: Object.assign({}, product, {
      image: api.getAssetUrl(product.image)
    }),
    statusText,
    shortageText: formatShortages(item.shortages),
    canCook: !(item.shortages || []).length
  };
}

Page({
  data: {
    items: [],
    loading: true,
    saving: false,
    errorMessage: '',
    showEditor: false,
    editorTitle: '添加食材',
    editingId: null,
    recommending: false,
    showRecommendations: false,
    recommendationTitle: '',
    recommendedProducts: [],
    ingredientOptions: INGREDIENT_OPTIONS,
    filteredIngredientOptions: INGREDIENT_OPTIONS,
    ingredientKeyword: '',
    form: createEmptyForm(),
  },

  onLoad() {
    wx.setNavigationBarTitle({
      title: '冰箱看板'
    });
  },

  onShow() {
    this.loadItems();
  },

  async loadItems() {
    this.setData({ loading: true, errorMessage: '' });
    try {
      const items = await api.getFridgeItems();
      this.setData({
        items: (items || []).map(buildDisplayItem),
        loading: false
      });
    } catch (err) {
      this.setData({
        loading: false,
        errorMessage: getErrorMessage(err)
      });
    }
  },

  onOpenAdd() {
    const nextForm = buildFormFromIngredient(INGREDIENT_OPTIONS[0].name, INGREDIENT_OPTIONS[0].unit);
    this.setData({
      showEditor: true,
      editorTitle: '添加食材',
      editingId: null,
      ingredientOptions: nextForm.ingredientOptions,
      filteredIngredientOptions: nextForm.ingredientOptions,
      ingredientKeyword: '',
      form: nextForm.form
    });
  },

  onEditItem(e) {
    const id = Number(e.currentTarget.dataset.id);
    const item = this.data.items.find(current => current.id === id);
    if (!item) return;

    const nextForm = buildFormFromIngredient(
      item.name,
      item.unit,
      String(item.quantity),
      item.remark || ''
    );

    this.setData({
      showEditor: true,
      editorTitle: '编辑食材',
      editingId: item.id,
      ingredientOptions: nextForm.ingredientOptions,
      filteredIngredientOptions: nextForm.ingredientOptions,
      ingredientKeyword: item.name,
      form: nextForm.form
    });
  },

  async onRecommendItem(e) {
    const id = Number(e.currentTarget.dataset.id);
    const item = this.data.items.find(current => current.id === id);
    if (!item || this.data.recommending) return;

    this.setData({
      recommending: true,
      showRecommendations: true,
      recommendationTitle: `${item.name} 能做什么`,
      recommendedProducts: []
    });

    try {
      const result = await api.getFridgeRecommendedProducts(item.name);
      const canCook = (result && result.canCook) || [];
      const almostCook = (result && result.almostCook) || [];
      this.setData({
        recommending: false,
        recommendedProducts: canCook
          .map(current => formatRecommendation(current, '可做'))
          .concat(almostCook.map(current => formatRecommendation(current, '差一点')))
      });
    } catch (err) {
      this.setData({ recommending: false });
      wx.showToast({
        title: getErrorMessage(err),
        icon: 'none'
      });
    }
  },

  onCloseRecommendations() {
    this.setData({ showRecommendations: false });
  },

  onAddRecommendedProduct(e) {
    const index = Number(e.currentTarget.dataset.index);
    const recommendation = this.data.recommendedProducts[index];
    if (!recommendation || !recommendation.product) return;

    Cart.quickAdd(recommendation.product);
    wx.showToast({
      title: '已加入购物车',
      icon: 'success'
    });
  },

  onCloseEditor() {
    if (this.data.saving) return;
    this.setData({ showEditor: false });
  },

  noop() {},

  onQuantityInput(e) {
    this.setData({ 'form.quantity': e.detail.value });
  },

  onRemarkInput(e) {
    this.setData({ 'form.remark': e.detail.value });
  },

  onIngredientSearchInput(e) {
    const ingredientKeyword = e.detail.value || '';
    this.setData({
      ingredientKeyword,
      filteredIngredientOptions: filterIngredientOptions(this.data.ingredientOptions, ingredientKeyword)
    });
  },

  onIngredientSelect(e) {
    const index = Number(e.currentTarget.dataset.index) || 0;
    const ingredient = this.data.filteredIngredientOptions[index];
    if (!ingredient) return;

    this.setData({
      ingredientKeyword: ingredient.name,
      filteredIngredientOptions: filterIngredientOptions(this.data.ingredientOptions, ingredient.name),
      'form.ingredientIndex': Math.max(
        this.data.ingredientOptions.findIndex(item => item.name === ingredient.name),
        0
      ),
      'form.name': ingredient.name,
      'form.unit': ingredient.unit
    });
  },

  onOpenOrders() {
    wx.switchTab({
      url: '/pages/orders/list/index'
    });
  },

  async onSubmitForm() {
    if (this.data.saving) return;

    const form = this.data.form;
    const name = (form.name || '').trim();
    const quantity = Number(form.quantity);
    const unit = form.unit === '个' ? '个' : '份';
    const remark = (form.remark || '').trim();

    if (!name) {
      wx.showToast({ title: '请输入食材名', icon: 'none' });
      return;
    }
    if (!Number.isInteger(quantity) || quantity < 0) {
      wx.showToast({ title: '数量请输入整数', icon: 'none' });
      return;
    }

    const payload = { name, unit, quantity, remark };
    this.setData({ saving: true });

    try {
      if (this.data.editingId) {
        await api.updateFridgeItem(this.data.editingId, payload);
      } else {
        await api.createFridgeItem(payload);
      }
      this.setData({
        saving: false,
        showEditor: false
      });
      wx.showToast({ title: '已保存', icon: 'success' });
      this.loadItems();
    } catch (err) {
      this.setData({ saving: false });
      wx.showToast({
        title: getErrorMessage(err),
        icon: 'none'
      });
    }
  },

  onDeleteItem(e) {
    const id = Number(e.currentTarget.dataset.id);
    const item = this.data.items.find(current => current.id === id);
    if (!item) return;

    wx.showModal({
      title: '删除食材',
      content: `确定删除 ${item.name} 吗？`,
      confirmText: '删除',
      confirmColor: '#dc2626',
      success: async (res) => {
        if (!res.confirm) return;
        try {
          await api.deleteFridgeItem(id);
          wx.showToast({ title: '已删除', icon: 'success' });
          this.loadItems();
        } catch (err) {
          wx.showToast({
            title: getErrorMessage(err),
            icon: 'none'
          });
        }
      }
    });
  }
});
