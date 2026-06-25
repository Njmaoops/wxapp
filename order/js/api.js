// 统一API接口配置
const TOKEN_KEY = 'token';
const USER_INFO_KEY = 'userInfo';
const LEGACY_MOCK_USER_OPENID = 'mock_user_001';
const envInfo = typeof wx !== 'undefined' && typeof wx.getAccountInfoSync === 'function' 
  ? wx.getAccountInfoSync() 
  : null;

// 默认使用本地开发环境
let BASE_URL = 'http://localhost:8000/v1';

// 判断是否是 PC 微信开发者工具
const isPC = wx.getSystemInfoSync().platform === 'devtools';

if (envInfo && envInfo.miniProgram) {
  const envVersion = envInfo.miniProgram.envVersion;
  if (envVersion === 'release' || envVersion === 'trial') {
    // 正式版 (线上) 和 体验版 (测试) 均使用线上域名
    BASE_URL = 'https://njmaoops.online/v1'; 
  } else {
    // develop 开发版:
    // 如果是开发者工具 (devtools)，使用本地 8000
    // 如果是真机调试 (非 devtools)，使用线上域名
    BASE_URL = isPC ? 'http://localhost:8000/v1' 
    : 'https://njmaoops.online/v1';
  }
}

const ASSET_BASE_URL = BASE_URL.replace(/\/v1\/?$/, '');

function getAssetUrl(assetPath = '') {
  if (!assetPath) return '';
  if (/^https?:\/\//i.test(assetPath)) return assetPath;

  const normalizedPath = assetPath.startsWith('/') ? assetPath : `/${assetPath}`;
  return `${ASSET_BASE_URL}${normalizedPath}`;
}

function getStoredToken() {
  try {
    return wx.getStorageSync(TOKEN_KEY) || '';
  } catch (e) {
    return '';
  }
}

function getStoredUserInfo() {
  try {
    return wx.getStorageSync(USER_INFO_KEY) || null;
  } catch (e) {
    return null;
  }
}

function setAuthInfo(loginData) {
  if (!loginData) return;

  try {
    if (loginData.token) {
      wx.setStorageSync(TOKEN_KEY, loginData.token);
    }

    if (loginData.userInfo) {
      wx.setStorageSync(USER_INFO_KEY, loginData.userInfo);
    }
  } catch (e) {
    // Ignore storage failures and keep the latest login result in memory only.
  }
}

function setStoredUserInfo(userInfo) {
  if (!userInfo) return;
  try {
    wx.setStorageSync(USER_INFO_KEY, userInfo);
  } catch (e) {
    // Keep the updated profile in page memory if storage is unavailable.
  }
}

function clearAuthInfo() {
  try {
    wx.removeStorageSync(TOKEN_KEY);
    wx.removeStorageSync(USER_INFO_KEY);
  } catch (e) {
    // Ignore storage cleanup failures.
  }
}

const request = (url, method = 'GET', data = {}, options = {}) => {
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${BASE_URL}${url}`,
      method,
      data,
      header: {
        'content-type': 'application/json',
        ...(options.token ? { Authorization: `Bearer ${options.token}` } : {})
      },
      success: (res) => {
        if (res.data && res.data.code === 200) {
          resolve(res.data.data);
        } else {
          reject(res.data);
        }
      },
      fail: (err) => {
        reject(err);
      }
    });
  });
};

function wxLogin(code) {
  return request('/user/wx-login', 'POST', { code });
}

function ensureLogin(forceRefresh = false) {
  if (!forceRefresh) {
    const cachedToken = getStoredToken();
    const cachedUserInfo = getStoredUserInfo();
    if (cachedUserInfo && cachedUserInfo.openid === LEGACY_MOCK_USER_OPENID) {
      clearAuthInfo();
    } else if (
      cachedToken &&
      cachedUserInfo &&
      typeof cachedUserInfo.isAdmin === 'boolean'
    ) {
      return Promise.resolve({
        token: cachedToken,
        userInfo: cachedUserInfo
      });
    }
  }

  clearAuthInfo();
  return new Promise((resolve, reject) => {
    wx.login({
      success: async (loginRes) => {
        if (!loginRes.code) {
          reject(new Error('未获取到微信登录凭证'));
          return;
        }

        try {
          const loginData = await wxLogin(loginRes.code);
          setAuthInfo(loginData);
          resolve(loginData);
        } catch (err) {
          reject(err);
        }
      },
      fail: reject
    });
  });
}

async function authedRequest(url, method = 'GET', data = {}) {
  let loginData = await ensureLogin(false);

  try {
    return await request(url, method, data, { token: loginData.token });
  } catch (err) {
    const message = (err && (err.detail || err.msg)) || '';
    if (!/Invalid token|Invalid authorization header/i.test(String(message))) {
      throw err;
    }

    clearAuthInfo();
    loginData = await ensureLogin(true);
    return request(url, method, data, { token: loginData.token });
  }
}

async function authedUpload(url, filePath, formData = {}) {
  const loginData = await ensureLogin(false);

  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: `${BASE_URL}${url}`,
      filePath,
      name: 'file',
      formData,
      header: {
        Authorization: `Bearer ${loginData.token}`
      },
      success: (res) => {
        let data = res.data;
        if (typeof data === 'string') {
          try {
            data = JSON.parse(data);
          } catch (e) {
            reject({ msg: '上传响应解析失败', raw: res.data });
            return;
          }
        }

        if (data && data.code === 200) {
          resolve(data.data);
        } else {
          reject(data);
        }
      },
      fail: reject
    });
  });
}

module.exports = {
  getStoreInfo: () => request('/store/info'),
  getMenuList: () => request('/menu/list'),
  searchProduct: (keyword) => request('/product/search', 'GET', { keyword }),
  getOrderList: (params = {}) => authedRequest('/order/list', 'GET', params),
  getOrderDetail: (orderNo) => authedRequest('/order/detail', 'GET', { orderNo }),
  submitOrder: (orderData) => authedRequest('/order/submit', 'POST', orderData),
  getOrderConfirmationNotificationConfig: () => authedRequest('/order/confirmation-notifications/config'),
  createOrderConfirmationSubscription: (orderNo) => authedRequest(
    '/order/confirmation-notifications/subscriptions',
    'POST',
    { orderNo, accepted: true }
  ),
  getAdminOrderList: (params = {}) => authedRequest('/admin/orders', 'GET', params),
  getAdminOrderDetail: (orderNo) => authedRequest('/admin/orders/detail', 'GET', { orderNo }),
  confirmAdminOrder: (orderNo) => authedRequest(
    `/admin/orders/${encodeURIComponent(orderNo)}/confirm`,
    'POST'
  ),
  getFridgeItems: () => authedRequest('/admin/fridge/items'),
  getFridgeRecommendedProducts: (ingredientName) => authedRequest(
    '/admin/fridge/recommended-products',
    'GET',
    ingredientName ? { ingredientName } : {}
  ),
  createFridgeItem: (itemData) => authedRequest('/admin/fridge/items', 'POST', itemData),
  updateFridgeItem: (itemId, itemData) => authedRequest(`/admin/fridge/items/${itemId}`, 'PUT', itemData),
  deleteFridgeItem: (itemId) => authedRequest(`/admin/fridge/items/${itemId}`, 'DELETE'),
  getProductIngredients: (productId) => authedRequest(`/admin/menu/products/${productId}/ingredients`),
  updateProductIngredients: (productId, ingredients) => authedRequest(
    `/admin/menu/products/${productId}/ingredients`,
    'PUT',
    { ingredients }
  ),
  getNotificationConfig: () => authedRequest('/admin/notifications/config'),
  createNotificationSubscription: () => authedRequest(
    '/admin/notifications/subscriptions',
    'POST',
    { accepted: true }
  ),
  createMenuCategory: (categoryData) => authedRequest('/admin/menu/categories', 'POST', categoryData),
  uploadMenuImage: (filePath, productId) => authedUpload('/admin/menu/images', filePath, productId ? { productId } : {}),
  createMenuProduct: (filePath, productData) => authedUpload('/admin/menu/products', filePath, productData),
  uploadAvatar: async (filePath) => {
    const userInfo = await authedUpload('/user/avatar', filePath);
    setStoredUserInfo(userInfo);
    return userInfo;
  },
  updateNickname: async (nickname) => {
    const userInfo = await authedRequest('/user/nickname', 'PUT', { nickname });
    setStoredUserInfo(userInfo);
    return userInfo;
  },
  wxLogin,
  ensureLogin,
  getStoredUserInfo,
  getAssetUrl
};
