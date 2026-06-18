const api = require('../../../js/api.js');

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

function getSummaryTitle(status) {
  if (status === 'completed') {
    return '支付成功';
  }

  if (status === 'pending_payment') {
    return '下单成功';
  }

  return '订单详情';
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
    const orderNo = decodeURIComponent((options && options.orderNo) || '');
    this.setData({ orderNo });
    wx.setNavigationBarTitle({
      title: '订单详情'
    });
  },

  onShow() {
    if (this.data.orderNo) {
      this.loadOrderDetail();
    } else {
      this.setData({
        loading: false,
        errorMessage: '缺少订单号'
      });
    }
  },

  async loadOrderDetail() {
    this.setData({
      loading: true,
      errorMessage: ''
    });

    try {
      const order = await api.getOrderDetail(this.data.orderNo);
      this.setData({
        loading: false,
        order: Object.assign({}, order, {
          summaryTitle: getSummaryTitle(order.status),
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
    wx.switchTab({
      url: '/pages/orders/list/index'
    });
  }
});
