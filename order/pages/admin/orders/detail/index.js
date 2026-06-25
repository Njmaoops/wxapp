const api = require('../../../../js/api.js');

function getErrorMessage(err) {
  if (!err) return '加载订单详情失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || '加载订单详情失败，请稍后重试';
}

function getStatusText(status) {
  const map = {
    pending_payment: '待支付',
    completed: '已支付',
    cancelled: '已取消'
  };
  return map[status] || status || '未知状态';
}

function formatItem(item) {
  const properties = Array.isArray(item.properties) ? item.properties.filter(Boolean) : [];
  return Object.assign({}, item, {
    propertiesText: properties.join(' / ')
  });
}

function formatShortage(item) {
  return Object.assign({}, item, {
    shortageText: `缺 ${item.shortageQuantity}${item.unit}`,
    detailText: `需要 ${item.requiredQuantity}${item.unit}，现有 ${item.availableQuantity}${item.unit}`
  });
}

Page({
  data: {
    orderNo: '',
    order: null,
    loading: true,
    confirming: false,
    errorMessage: ''
  },

  onLoad(options) {
    this.setData({
      orderNo: decodeURIComponent((options && options.orderNo) || '')
    });
  },

  onShow() {
    if (this.data.orderNo) {
      this.loadOrderDetail();
    } else {
      this.setData({ loading: false, errorMessage: '缺少订单号' });
    }
  },

  async loadOrderDetail() {
    this.setData({ loading: true, errorMessage: '' });
    try {
      const order = await api.getAdminOrderDetail(this.data.orderNo);
      this.setData({
        loading: false,
        order: Object.assign({}, order, {
          statusText: getStatusText(order.status),
          items: (order.items || []).map(formatItem),
          ingredientShortages: (order.ingredientShortages || []).map(formatShortage)
        })
      });
    } catch (err) {
      this.setData({
        loading: false,
        errorMessage: getErrorMessage(err)
      });
    }
  },

  async onConfirmOrder() {
    if (!this.data.orderNo || this.data.confirming) return;
    if (this.data.order && this.data.order.merchantConfirmed) return;

    this.setData({ confirming: true });
    try {
      const order = await api.confirmAdminOrder(this.data.orderNo);
      this.setData({
        confirming: false,
        order: Object.assign({}, order, {
          statusText: getStatusText(order.status),
          items: (order.items || []).map(formatItem),
          ingredientShortages: (order.ingredientShortages || []).map(formatShortage)
        })
      });
      wx.showToast({
        title: '已确认需求',
        icon: 'success'
      });
    } catch (err) {
      this.setData({ confirming: false });
      wx.showToast({
        title: getErrorMessage(err),
        icon: 'none'
      });
    }
  },

  onGoOrderList() {
    wx.navigateBack();
  }
});
