const test = require('node:test')
const assert = require('node:assert/strict')

const {
  buildGuardResult,
  createProtectedActionContext,
  resolvePostAuthAction,
} = require('../utils/auth-guard')

test('buildGuardResult returns allow for public action', () => {
  assert.deepEqual(
    buildGuardResult({
      requiresAuth: false,
      isAuthenticated: false,
      action: 'browse-create',
    }),
    {
      allowed: true,
      requiresAuth: false,
      action: 'browse-create',
      pendingAction: null,
    }
  )
})

test('buildGuardResult returns pending action when auth is required', () => {
  assert.deepEqual(
    buildGuardResult({
      requiresAuth: true,
      isAuthenticated: false,
      action: 'submit-task',
      payload: { mode: 'simple' },
    }),
    {
      allowed: false,
      requiresAuth: true,
      action: 'submit-task',
      pendingAction: {
        action: 'submit-task',
        payload: { mode: 'simple' },
      },
    }
  )
})

test('createProtectedActionContext keeps source tab and target route', () => {
  assert.deepEqual(
    createProtectedActionContext({
      source: 'history',
      action: 'open-history-detail',
      route: '/pages/history/index',
      payload: { taskId: 8 },
    }),
    {
      source: 'history',
      action: 'open-history-detail',
      route: '/pages/history/index',
      payload: { taskId: 8 },
    }
  )
})

test('resolvePostAuthAction falls back to create tab when no pending action exists', () => {
  assert.deepEqual(resolvePostAuthAction(null), {
    type: 'switchTab',
    url: '/pages/create/index',
    action: '',
    payload: null,
  })
})

test('resolvePostAuthAction resumes pending route action when present', () => {
  assert.deepEqual(
    resolvePostAuthAction({
      source: 'settings',
      action: 'open-invite',
      route: '/pages/invite/index',
      payload: { via: 'guest-sheet' },
    }),
    {
      type: 'navigate',
      url: '/pages/invite/index',
      action: 'open-invite',
      payload: { via: 'guest-sheet' },
    }
  )
})

test('resolvePostAuthAction uses switchTab for tab routes', () => {
  assert.deepEqual(
    resolvePostAuthAction({
      source: 'history',
      action: 'filter-history',
      route: '/pages/history/index',
      payload: { filter: 'all' },
    }),
    {
      type: 'switchTab',
      url: '/pages/history/index',
      action: 'filter-history',
      payload: { filter: 'all' },
    }
  )
})
