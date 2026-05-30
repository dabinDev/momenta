const test = require('node:test')
const assert = require('node:assert/strict')

function resetGlobals() {
  global.Page = (config) => config
  global.App = (config) => config
  global.getApp = () => ({
    globalData: {
      apiBaseUrl: 'https://memo.cylonai.cn',
    },
  })
  global.wx = {
    _storage: new Map(),
    getStorageSync(key) {
      return this._storage.get(key)
    },
    setStorageSync(key, value) {
      this._storage.set(key, value)
    },
    removeStorageSync(key) {
      this._storage.delete(key)
    },
    request() {},
    uploadFile() {},
    downloadFile() {},
    chooseMedia() {},
    showToast() {},
    showModal() {},
    setClipboardData() {},
    navigateTo() {},
    navigateBack() {},
    redirectTo() {},
    switchTab() {},
    reLaunch() {},
    getRecorderManager() {
      return {
        onStop() {},
        offStop() {},
        onError() {},
        offError() {},
        start() {},
        stop() {},
      }
    },
    saveVideoToPhotosAlbum() {},
  }
}

test('page and app modules load without syntax errors', () => {
  resetGlobals()

  const paths = [
    '../app.js',
    '../api/index.js',
    '../stores/auth.js',
    '../pages/launch/index.js',
    '../pages/login/index.js',
    '../pages/register/index.js',
    '../pages/forgot-password/index.js',
    '../pages/create/index.js',
    '../pages/history/index.js',
    '../pages/settings/index.js',
    '../pages/invite/index.js',
    '../pages/recharge/index.js',
    '../pages/profile/index.js',
    '../pages/change-password/index.js',
    '../pages/video-preview/index.js',
  ]

  paths.forEach((path) => {
    delete require.cache[require.resolve(path)]
    assert.doesNotThrow(() => require(path))
  })
})
