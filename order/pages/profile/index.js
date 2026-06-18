const api = require('../../js/api.js');

function getErrorMessage(err) {
  if (!err) return '用户信息加载失败';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || err.errMsg || '用户信息加载失败';
}

function buildProfile(userInfo) {
  const safeUserInfo = userInfo || {};
  const nickname = safeUserInfo.nickname || '微信用户';
  return {
    userInfo: safeUserInfo,
    nickname,
    avatarText: nickname.trim().slice(0, 1) || '我',
    userIdText: safeUserInfo.userId ? String(safeUserInfo.userId) : '--'
  };
}

Page({
  data: {
    userInfo: null,
    nickname: '微信用户',
    avatarText: '我',
    userIdText: '--',
    loading: true,
    errorMessage: ''
  },

  onShow() {
    this.loadUserInfo();
  },

  async loadUserInfo() {
    const cachedUserInfo = api.getStoredUserInfo();
    if (cachedUserInfo) {
      this.setData(Object.assign(buildProfile(cachedUserInfo), {
        loading: false,
        errorMessage: ''
      }));
    } else {
      this.setData({
        loading: true,
        errorMessage: ''
      });
    }

    try {
      const loginData = await api.ensureLogin(false);
      const userInfo = (loginData && loginData.userInfo) || api.getStoredUserInfo();
      if (!userInfo) {
        throw new Error('未获取到用户信息');
      }
      this.setData(Object.assign(buildProfile(userInfo), {
        loading: false,
        errorMessage: ''
      }));
    } catch (err) {
      this.setData({
        loading: false,
        errorMessage: getErrorMessage(err)
      });
    }
  },

  onAddProductTap() {
    wx.navigateTo({
      url: '/pages/admin/product-create/index'
    });
  }
});
