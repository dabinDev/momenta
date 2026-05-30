const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      const nextData = Object.assign({}, this.data)
      Object.keys(patch || {}).forEach((key) => {
        if (!key.includes('.')) {
          nextData[key] = patch[key]
          return
        }
        const segments = key.split('.')
        let cursor = nextData
        for (let index = 0; index < segments.length - 1; index += 1) {
          const segment = segments[index]
          cursor[segment] = Object.assign({}, cursor[segment] || {})
          cursor = cursor[segment]
        }
        cursor[segments[segments.length - 1]] = patch[key]
      })
      this.data = nextData
    },
  })
}

function createPage(modulePath) {
  let pageConfig = null
  global.Page = (config) => {
    pageConfig = attachSetData(config)
    return pageConfig
  }
  delete require.cache[require.resolve(modulePath)]
  require(modulePath)
  return pageConfig
}

test('login page exposes default guest-first auth mode', () => {
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  const page = createPage('../pages/login/index.js')
  assert.equal(page.data.authMode, 'wechat')
  assert.equal(page.data.activation.expanded, false)
  assert.equal(page.data.activation.status, 'idle')
})

test('login page reads shared invite code into quick login context', () => {
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    setStorageSync() {},
    getStorageSync(key) {
      if (key === 'cylon_video_share_invite_code') {
        return 'INV888'
      }
      return ''
    },
  }

  const page = createPage('../pages/login/index.js')
  if (typeof page.onLoad === 'function') {
    page.onLoad.call(page, {})
  }
  assert.equal(page.data.shareInviteCode, 'INV888')
})

test('login page prefers invite code passed from launch storage normalization', () => {
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    setStorageSync() {},
    getStorageSync(key) {
      if (key === 'cylon_video_share_invite_code') {
        return 'inv999'
      }
      return ''
    },
  }

  const page = createPage('../pages/login/index.js')
  if (typeof page.onLoad === 'function') {
    page.onLoad.call(page, {})
  }
  assert.equal(page.data.shareInviteCode, 'INV999')
  assert.equal(page.data.activation.inviteCode, 'INV999')
})

test('login page can manually expand invite activation form', () => {
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  const page = createPage('../pages/login/index.js')
  page.expandActivationForm.call(page)

  assert.equal(page.data.authMode, 'activate')
  assert.equal(page.data.activation.expanded, true)
})

test('login page enters activation mode without toast interruption when wechat auth needs invite', async () => {
  const toastCalls = []
  global.wx = {
    login({ success }) {
      success({ code: 'wx-code-9' })
    },
    navigateTo() {},
    switchTab() {},
    showToast(payload) {
      toastCalls.push(payload)
    },
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.wechatLogin = async () => ({
    status: 'needs_invite_activation',
    session_token: 'pending-session',
    profile: {
      nickname: '新用户',
    },
  })

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  let storedSession = null
  authStore.setWechatSession = (payload) => {
    storedSession = payload
  }

  const page = createPage('../pages/login/index.js')
  await page.startWechatLogin.call(page)

  assert.equal(page.data.authMode, 'activate')
  assert.equal(page.data.activation.expanded, true)
  assert.equal(page.data.activation.alias, '新用户')
  assert.deepEqual(storedSession, {
    session_token: 'pending-session',
    status: 'needs_invite_activation',
    profile: {
      nickname: '新用户',
    },
    invite_code: '',
  })
  assert.equal(toastCalls.length, 0)
})

test('login page activation no longer requires invite code before submit', async () => {
  const toastCalls = []
  const apiCalls = []
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast(payload) {
      toastCalls.push(payload)
    },
    setStorageSync() {},
    removeStorageSync() {},
    getStorageSync() { return '' },
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.activateWechatInvite = async (payload) => {
    apiCalls.push(payload)
    return {
      status: 'authenticated',
      access_token: 'jwt-token',
      user: { id: 7, username: 'wx_user' },
    }
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.getWechatSession = () => ({
    session_token: 'session-2',
  })
  authStore.setWechatSession = () => {}
  authStore.hydrate = () => {}
  authStore.fetchCurrentUser = async () => ({ id: 7 })
  authStore.consumePendingAction = () => null
  authStore.setPostAuthAction = () => {}

  const page = createPage('../pages/login/index.js')
  page.data = {
    ...page.data,
    authMode: 'activate',
    activation: {
      ...page.data.activation,
      expanded: true,
      inviteCode: '',
      alias: '微信用户',
      phone: '',
    },
  }

  await page.submitActivation.call(page)

  assert.equal(toastCalls.length, 0)
  assert.equal(apiCalls.length, 1)
  assert.equal(apiCalls[0].inviteCode, '')
})

test('login page binds authorized wechat phone by code before submit activation', async () => {
  const apiCalls = []
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.bindWechatPhone = async (payload) => {
    apiCalls.push(payload)
    return {
      status: 'phone_bound',
      phone_number: '13800138000',
    }
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.getWechatSession = () => ({
    session_token: 'session-bind-phone',
  })

  const page = createPage('../pages/login/index.js')
  await page.onGetPhoneNumber.call(page, {
    detail: {
      code: 'phone-code-3',
    },
  })

  assert.equal(apiCalls.length, 1)
  assert.deepEqual(apiCalls[0], {
    sessionToken: 'session-bind-phone',
    code: 'phone-code-3',
    phoneNumber: undefined,
  })
  assert.equal(page.data.activation.phone, '13800138000')
  assert.equal(page.data.activation.phoneMasked, '138****8000')
  assert.equal(page.data.activation.phoneAuthorized, true)
})

test('login page falls back to create tab when no pending action exists after auth', () => {
  const calls = []
  global.wx = {
    navigateTo(payload) {
      calls.push({ fn: 'navigateTo', payload })
    },
    switchTab(payload) {
      calls.push({ fn: 'switchTab', payload })
    },
    showToast() {},
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.consumePendingAction = () => null
  authStore.setPostAuthAction = () => {}

  const page = createPage('../pages/login/index.js')
  page.navigateAfterAuth.call(page)

  assert.deepEqual(calls[0], {
    fn: 'switchTab',
    payload: {
      url: '/pages/create/index',
    },
  })
})

test('login page resumes pending navigate action after auth', () => {
  const calls = []
  global.wx = {
    navigateTo(payload) {
      calls.push({ fn: 'navigateTo', payload })
    },
    switchTab(payload) {
      calls.push({ fn: 'switchTab', payload })
    },
    showToast() {},
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.setPostAuthAction = () => {}
  authStore.consumePendingAction = () => ({
    source: 'settings',
    action: 'open-invite',
    route: '/pages/invite/index',
    payload: { via: 'quick-login' },
  })

  const page = createPage('../pages/login/index.js')
  page.navigateAfterAuth.call(page)

  assert.deepEqual(calls[0], {
    fn: 'navigateTo',
    payload: {
      url: '/pages/invite/index',
    },
  })
})

test('login page stores tab resume context before switching tab', () => {
  const calls = []
  let storedAction = null
  global.wx = {
    navigateTo(payload) {
      calls.push({ fn: 'navigateTo', payload })
    },
    switchTab(payload) {
      calls.push({ fn: 'switchTab', payload })
    },
    showToast() {},
    setStorageSync() {},
    getStorageSync() { return '' },
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.consumePendingAction = () => ({
    source: 'history',
    action: 'filter-history',
    route: '/pages/history/index',
    payload: { filter: 'completed' },
  })
  authStore.setPostAuthAction = (action) => {
    storedAction = action
  }

  const page = createPage('../pages/login/index.js')
  page.navigateAfterAuth.call(page)

  assert.deepEqual(storedAction, {
    source: 'history',
    action: 'filter-history',
    route: '/pages/history/index',
    payload: { filter: 'completed' },
  })
  assert.deepEqual(calls[0], {
    fn: 'switchTab',
    payload: {
      url: '/pages/history/index',
    },
  })
})

test('login page template should expose correct chinese copy', () => {
  const template = fs.readFileSync(
    path.join(__dirname, '../pages/login/index.wxml'),
    'utf8'
  )

  assert.equal(template.includes('赛隆视创'), true)
  assert.equal(template.includes('微信一键登录'), true)
  assert.equal(template.includes('完成快捷注册'), true)
  assert.equal(template.includes('一键获取微信手机号'), true)
})

test('login page finish auth persists token, clears invite code and navigates to pending route', async () => {
  const calls = []
  const storageBucket = new Map()
  global.wx = {
    login() {},
    navigateTo(payload) {
      calls.push({ fn: 'navigateTo', payload })
    },
    switchTab(payload) {
      calls.push({ fn: 'switchTab', payload })
    },
    showToast() {},
    setStorageSync(key, value) {
      storageBucket.set(key, value)
    },
    getStorageSync(key) {
      return storageBucket.get(key) || ''
    },
    removeStorageSync(key) {
      storageBucket.delete(key)
    },
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.hydrate = () => {}
  authStore.fetchCurrentUser = async () => ({ id: 9, username: 'wx_user' })
  authStore.consumePendingAction = () => ({
    source: 'settings',
    action: 'open-profile',
    route: '/pages/profile/index',
    payload: null,
  })
  authStore.setPostAuthAction = () => {}
  authStore.setWechatSession = () => {}

  delete require.cache[require.resolve('../utils/storage')]
  const storage = require('../utils/storage')
  storage.setShareInviteCode('INV555')

  const page = createPage('../pages/login/index.js')
  await page.finishWechatAuth.call(page, {
    status: 'authenticated',
    access_token: 'jwt-token-9',
    user: {
      id: 9,
      username: 'wx_user',
    },
  })

  assert.equal(storageBucket.get('cylon_video_auth_token'), 'jwt-token-9')
  assert.deepEqual(storageBucket.get('cylon_video_auth_user'), {
    id: 9,
    username: 'wx_user',
  })
  assert.equal(storage.getShareInviteCode(), '')
  assert.deepEqual(calls[0], {
    fn: 'navigateTo',
    payload: {
      url: '/pages/profile/index',
    },
  })
})
