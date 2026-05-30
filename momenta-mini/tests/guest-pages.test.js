const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

function createWxStub() {
  return {
    _storage: new Map(),
    _calls: [],
    _modalConfirm: true,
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
    login(payload) {
      this._calls.push({ fn: 'login', payload })
      if (payload && typeof payload.success === 'function') {
        payload.success({ code: 'wx-login-code' })
      }
    },
    uploadFile() {},
    showToast() {},
    showModal(payload) {
      this._calls.push({ fn: 'showModal', payload })
      if (payload && typeof payload.success === 'function') {
        payload.success({ confirm: this._modalConfirm, cancel: !this._modalConfirm })
      }
    },
    setClipboardData() {},
    switchTab(payload) {
      this._calls.push({ fn: 'switchTab', payload })
    },
    navigateTo(payload) {
      this._calls.push({ fn: 'navigateTo', payload })
    },
    redirectTo(payload) {
      this._calls.push({ fn: 'redirectTo', payload })
    },
    reLaunch(payload) {
      this._calls.push({ fn: 'reLaunch', payload })
    },
  }
}

function loadPageModule(modulePath) {
  let pageConfig = null
  global.Page = (config) => {
    pageConfig = attachSetData(config)
    return pageConfig
  }
  delete require.cache[require.resolve(modulePath)]
  require(modulePath)
  return pageConfig
}

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      this.data = Object.assign({}, this.data, patch)
    },
  })
}

test('launch page should try silent wechat restore and switch to create tab for guest users', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]
  delete require.cache[require.resolve('../utils/storage')]
  delete require.cache[require.resolve('../api/index')]

  const authStore = require('../stores/auth')
  const storage = require('../utils/storage')
  const api = require('../api/index')
  api.wechatLogin = async () => ({
    status: 'needs_invite_activation',
    session_token: 'pending-session',
  })
  const page = loadPageModule('../pages/launch/index.js')

  authStore.logout()
  if (typeof page.onLoad === 'function') {
    page.onLoad.call(page, {
      inviteCode: 'inv888',
    })
  }
  await page.onShow.call(page)

  assert.equal(storage.getShareInviteCode(), 'INV888')
  assert.equal(global.wx._calls[0].fn, 'login')
  assert.deepEqual(global.wx._calls[1], {
    fn: 'switchTab',
    payload: {
      url: '/pages/create/index',
    },
  })
})

test('settings page enters guest mode without redirecting to login', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]

  const page = loadPageModule('../pages/settings/index.js')
  await page.onShow.call(page)

  assert.equal(page.data.isGuest, true)
  assert.equal(global.wx._calls.length, 0)
})

test('history guest click should open quick login modal before navigating', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  authStore.logout()
  const page = loadPageModule('../pages/history/index.js')

  const filterPromise = page.onFilterTap.call(page, {
    currentTarget: {
      dataset: {
        filter: 'all',
      },
    },
  })

  assert.equal(authStore.getPendingAction().action, 'filter-history')
  assert.equal(page.data.quickAuthSheet.visible, true)
  assert.equal(global.wx._calls.length, 0)

  page.confirmQuickAuthSheet.call(page)
  await filterPromise

  assert.deepEqual(global.wx._calls[0], {
    fn: 'navigateTo',
    payload: {
      url: '/pages/login/index',
    },
  })
})

test('history page restores post-auth filter context for logged in user', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  authStore.getToken = () => 'jwt-token'
  authStore.consumePostAuthAction = () => ({
    source: 'history',
    action: 'filter-history',
    route: '/pages/history/index',
    payload: { filter: 'completed' },
  })

  const page = loadPageModule('../pages/history/index.js')
  page.loadHistory = async function loadHistory() {}
  await page.onShow.call(page)

  assert.equal(page.data.filter, 'completed')
})

test('launch page should keep local session when remote refresh fails', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  let logoutCalled = false
  authStore.hydrate = () => {}
  authStore.getToken = () => 'jwt-token'
  authStore.fetchCurrentUser = async () => {
    throw new Error('network down')
  }
  authStore.logout = () => {
    logoutCalled = true
  }

  const page = loadPageModule('../pages/launch/index.js')
  await page.onShow.call(page)

  assert.equal(logoutCalled, false)
  assert.deepEqual(global.wx._calls[0], {
    fn: 'switchTab',
    payload: {
      url: '/pages/create/index',
    },
  })
})

test('settings page template should not expose logout action', () => {
  const template = fs.readFileSync(
    path.join(__dirname, '../pages/settings/index.wxml'),
    'utf8'
  )

  assert.equal(template.includes('bindtap="logout"'), false)
  assert.equal(template.includes('退出登录'), false)
})

test('launch page should refresh existing local user session before entering app', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  let hydrated = false
  let refreshed = false
  authStore.hydrate = () => {
    hydrated = true
  }
  authStore.getToken = () => 'jwt-token-local'
  authStore.fetchCurrentUser = async () => {
    refreshed = true
    return {
      id: 8,
      username: 'wx_user_8',
    }
  }

  const page = loadPageModule('../pages/launch/index.js')
  await page.onShow.call(page)

  assert.equal(hydrated, true)
  assert.equal(refreshed, true)
  assert.deepEqual(global.wx._calls[0], {
    fn: 'switchTab',
    payload: {
      url: '/pages/create/index',
    },
  })
})

test('launch page should silently restore existing wechat user when local token is missing', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../stores/auth')]
  delete require.cache[require.resolve('../utils/storage')]
  delete require.cache[require.resolve('../api/index')]

  const authStore = require('../stores/auth')
  const storage = require('../utils/storage')
  const api = require('../api/index')
  authStore.logout()
  api.wechatLogin = async (payload) => {
    assert.equal(payload.code, 'wx-login-code')
    return {
      status: 'authenticated',
      access_token: 'jwt-restored',
      user: {
        id: 21,
        username: 'wx_existing',
      },
    }
  }
  authStore.fetchCurrentUser = async () => ({
    id: 21,
    username: 'wx_existing',
  })

  const page = loadPageModule('../pages/launch/index.js')
  await page.onShow.call(page)

  assert.equal(storage.getToken(), 'jwt-restored')
  assert.deepEqual(global.wx._calls[0].fn, 'login')
  assert.deepEqual(global.wx._calls[1], {
    fn: 'switchTab',
    payload: {
      url: '/pages/create/index',
    },
  })
})

test('settings page template should hide legacy password recharge and app download entries', () => {
  const template = fs.readFileSync(
    path.join(__dirname, '../pages/settings/index.wxml'),
    'utf8'
  )

  assert.equal(
    template.includes('wx:if="{{false}}" class="glass-card quick-card" bindtap="openPassword"'),
    true
  )
  assert.equal(
    template.includes('wx:if="{{false}}" class="glass-card quick-card" bindtap="openRecharge"'),
    true
  )
  assert.equal(
    template.includes('wx:if="{{false}}" class="secondary-button" bindtap="openReleaseInfo"'),
    true
  )
})
