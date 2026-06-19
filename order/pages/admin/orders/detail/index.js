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

Page({
  data: {
    orderNo: '',
    order: null,
    loading: true,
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
          items: (order.items || []).map(formatItem)
        })
      });
    } catch (err) {
      this.setData({
        loading: false,
        errorMessage: getErrorMessage(err)
      });
    }
  },

  onGoOrderList() {
    wx.navigateBack();
  }
});
