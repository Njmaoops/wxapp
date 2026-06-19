const api = require('../../../../js/api.js');

function getErrorMessage(err) {
  if (!err) return '加载订单失败，请稍后重试';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || '加载订单失败，请稍后重试';
}

function getStatusText(status) {
  const map = {
    pending_payment: '待支付',
    completed: '已支付',
    cancelled: '已取消'
  };
  return map[status] || status || '未知状态';
}

function buildDisplayOrder(order) {
  const items = Array.isArray(order.items) ? order.items : [];
  return Object.assign({}, order, {
    statusText: getStatusText(order.status),
    itemSummary: items.map(item => `${item.productName} x${item.quantity}`).join('，') || '暂无菜品'
  });
}

Page({
  data: {
    orders: [],
    loading: true,
    errorMessage: ''
  },

  onShow() {
    this.loadOrders();
  },

  async loadOrders() {
    this.setData({ loading: true, errorMessage: '' });
    try {
      const orders = await api.getAdminOrderList();
      this.setData({
        orders: (orders || []).map(buildDisplayOrder),
        loading: false
      });
    } catch (err) {
      this.setData({
        loading: false,
        errorMessage: getErrorMessage(err)
      });
    }
  },

  onOrderTap(e) {
    const { orderNo } = e.currentTarget.dataset;
    if (!orderNo) return;
    wx.navigateTo({
      url: `/pages/admin/orders/detail/index?orderNo=${encodeURIComponent(orderNo)}`
    });
  }
});
