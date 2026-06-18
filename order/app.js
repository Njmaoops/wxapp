const api = require('./js/api.js');

App({
  onLaunch() {
    console.log('App launched');
    api.ensureLogin()
      .then((loginData) => {
        this.globalData.userInfo = (loginData && loginData.userInfo) || null;
      })
      .catch((err) => {
        console.warn('Auto login failed', err);
      });
  },
  globalData: {
    userInfo: null
  }
});
