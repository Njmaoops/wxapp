const api = require('../../js/api.js');
const { validateImageFile } = require('../../js/image-upload.js');

function getErrorMessage(err) {
  if (!err) return '用户信息加载失败';
  if (typeof err === 'string') return err;
  return err.detail || err.msg || err.errMsg || '用户信息加载失败';
}

function buildProfile(userInfo) {
  const safeUserInfo = userInfo || {};
  const nickname = safeUserInfo.nickname || '微信用户';
  const avatarUrl = api.getAssetUrl(safeUserInfo.avatar || '');
  return {
    userInfo: safeUserInfo,
    nickname,
    avatarUrl,
    avatarText: nickname.trim().slice(0, 1) || '我',
    userIdText: safeUserInfo.userId ? String(safeUserInfo.userId) : '--',
    isAdmin: !!safeUserInfo.isAdmin
  };
}

Page({
  data: {
    userInfo: null,
    nickname: '微信用户',
    avatarText: '我',
    userIdText: '--',
    isAdmin: false,
    notificationConfigured: false,
    notificationTemplateId: '',
    notificationAvailableCount: 0,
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
      if (userInfo.isAdmin) {
        await this.loadNotificationConfig();
      }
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
  },

  onUpdateProductImageTap() {
    wx.navigateTo({
      url: '/pages/admin/product-image-update/index'
    });
  },

  chooseAvatar() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      sizeType: ['compressed'],
      success: async (res) => {
        const file = res.tempFiles && res.tempFiles[0];
        if (!validateImageFile(file)) return;

        try {
          wx.showLoading({ title: '上传中' });
          const userInfo = await api.uploadAvatar(file.tempFilePath);
          const app = getApp();
          if (app && app.globalData) {
            app.globalData.userInfo = userInfo;
          }
          this.setData(buildProfile(userInfo));
          wx.showToast({ title: '头像已更新', icon: 'success' });
        } catch (err) {
          wx.showToast({
            title: getErrorMessage(err),
            icon: 'none'
          });
        } finally {
          wx.hideLoading();
        }
      }
    });
  },

  async onEditNicknameTap() {
    const currentNickname = this.data.nickname || '';
    try {
      const result = await new Promise((resolve, reject) => {
        wx.showModal({
          title: '修改昵称',
          editable: true,
          placeholderText: '请输入昵称',
          content: currentNickname,
          success: resolve,
          fail: reject
        });
      });

      if (!result.confirm) return;

      const nickname = (result.content || '').trim();
      if (!nickname) {
        wx.showToast({ title: '昵称不能为空', icon: 'none' });
        return;
      }
      if (nickname.length > 50) {
        wx.showToast({ title: '昵称不能超过50个字符', icon: 'none' });
        return;
      }

      wx.showLoading({ title: '保存中' });
      const userInfo = await api.updateNickname(nickname);
      const app = getApp();
      if (app && app.globalData) {
        app.globalData.userInfo = userInfo;
      }
      this.setData(buildProfile(userInfo));
      wx.showToast({ title: '昵称已更新', icon: 'success' });
    } catch (err) {
      wx.showToast({
        title: getErrorMessage(err),
        icon: 'none'
      });
    } finally {
      wx.hideLoading();
    }
  },

  onAdminOrdersTap() {
    wx.navigateTo({
      url: '/pages/admin/orders/list/index'
    });
  },

  async loadNotificationConfig() {
    try {
      const config = await api.getNotificationConfig();
      this.setData({
        notificationConfigured: !!(config && config.configured),
        notificationTemplateId: (config && config.templateId) || '',
        notificationAvailableCount: (config && config.availableCount) || 0
      });
    } catch (err) {
      console.warn('Notification config load failed', err);
    }
  },

  async onEnableNotificationTap() {
    if (!this.data.notificationConfigured || !this.data.notificationTemplateId) {
      wx.showModal({
        title: '暂未配置',
        content: '请先在微信公众平台添加“新订单通知”订阅消息模板，并在后端配置模板 ID 和字段。',
        showCancel: false
      });
      return;
    }

    try {
      const result = await new Promise((resolve, reject) => {
        wx.requestSubscribeMessage({
          tmplIds: [this.data.notificationTemplateId],
          success: resolve,
          fail: reject
        });
      });
      if (result[this.data.notificationTemplateId] !== 'accept') {
        wx.showToast({
          title: '未授权订单提醒',
          icon: 'none'
        });
        return;
      }

      await api.createNotificationSubscription();
      await this.loadNotificationConfig();
      wx.showToast({
        title: '已开启一次提醒',
        icon: 'success'
      });
    } catch (err) {
      wx.showToast({
        title: getErrorMessage(err),
        icon: 'none'
      });
    }
  }
});
