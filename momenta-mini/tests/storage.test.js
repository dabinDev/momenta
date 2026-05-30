const test = require('node:test')
const assert = require('node:assert/strict')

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
}

const storage = require('../utils/storage')

test('setToken stores token and getToken reads it back', () => {
  storage.setToken('abc')
  assert.equal(storage.getToken(), 'abc')
})

test('setUser stores object and clearSession removes user and token', () => {
  storage.setToken('abc')
  storage.setUser({ id: 1, username: 'tester' })
  assert.deepEqual(storage.getUser(), { id: 1, username: 'tester' })
  storage.clearSession()
  assert.equal(storage.getToken(), '')
  assert.equal(storage.getUser(), null)
})

test('share invite code persists until consumed', () => {
  storage.setShareInviteCode(' INV123 ')
  assert.equal(storage.getShareInviteCode(), 'INV123')
  assert.equal(storage.consumeShareInviteCode(), 'INV123')
  assert.equal(storage.getShareInviteCode(), '')
})

test('post auth action persists until consumed', () => {
  storage.setPostAuthAction({
    route: '/pages/history/index',
    action: 'filter-history',
    payload: { filter: 'completed' },
  })
  assert.deepEqual(storage.getPostAuthAction(), {
    route: '/pages/history/index',
    action: 'filter-history',
    payload: { filter: 'completed' },
  })
  assert.deepEqual(storage.consumePostAuthAction(), {
    route: '/pages/history/index',
    action: 'filter-history',
    payload: { filter: 'completed' },
  })
  assert.equal(storage.getPostAuthAction(), null)
})
