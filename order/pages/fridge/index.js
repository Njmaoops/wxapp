const api = require('../../js/api.js');
const Cart = require('../../js/cart.js');

const UNIT_OPTIONS = ['个', '份'];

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
  return {
    name: '',
    quantity: '',
    unitIndex: 0,
    remark: ''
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
    form: createEmptyForm(),
    unitOptions: UNIT_OPTIONS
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
    this.setData({
      showEditor: true,
      editorTitle: '添加食材',
      editingId: null,
      form: createEmptyForm()
    });
  },

  onEditItem(e) {
    const id = Number(e.currentTarget.dataset.id);
    const item = this.data.items.find(current => current.id === id);
    if (!item) return;

    this.setData({
      showEditor: true,
      editorTitle: '编辑食材',
      editingId: item.id,
      form: {
        name: item.name,
        quantity: String(item.quantity),
        unitIndex: Math.max(UNIT_OPTIONS.indexOf(item.unit), 0),
        remark: item.remark || ''
      }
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

  onNameInput(e) {
    this.setData({ 'form.name': e.detail.value });
  },

  onQuantityInput(e) {
    this.setData({ 'form.quantity': e.detail.value });
  },

  onRemarkInput(e) {
    this.setData({ 'form.remark': e.detail.value });
  },

  onUnitChange(e) {
    this.setData({ 'form.unitIndex': Number(e.detail.value) || 0 });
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
    const unit = UNIT_OPTIONS[form.unitIndex] || UNIT_OPTIONS[0];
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
