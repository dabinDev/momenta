const test = require('node:test')
const assert = require('node:assert/strict')

function createStorageStub() {
  const bucket = new Map()
  return {
    getStorageSync(key) {
      return bucket.get(key)
    },
    setStorageSync(key, value) {
      bucket.set(key, value)
    },
    removeStorageSync(key) {
      bucket.delete(key)
    },
  }
}

test('normalizeUser marks guest visitor when no profile exists', () => {
  global.wx = createStorageStub()
  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')

  assert.equal(authStore.normalizeUser(null).isGuest, true)
  assert.equal(authStore.normalizeUser(null).displayName, '游客')
})

test('setPendingAction and consumePendingAction round-trip through storage', () => {
  global.wx = createStorageStub()
  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')

  const pendingAction = {
    source: 'create',
    action: 'submit-task',
    route: '/pages/create/index',
    payload: { mode: 'simple' },
  }

  authStore.setPendingAction(pendingAction)
  assert.deepEqual(authStore.getPendingAction(), pendingAction)
  assert.deepEqual(authStore.consumePendingAction(), pendingAction)
  assert.equal(authStore.getPendingAction(), null)
})

test('setWechatSession tracks activation state before full login', () => {
  global.wx = createStorageStub()
  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')

  authStore.setWechatSession({
    session_token: 'wechat-session',
    status: 'needs_invite_activation',
    profile: {
      nickname: '赛隆用户',
    },
  })

  assert.deepEqual(authStore.getWechatSession(), {
    session_token: 'wechat-session',
    status: 'needs_invite_activation',
    profile: {
      nickname: '赛隆用户',
    },
  })
})
