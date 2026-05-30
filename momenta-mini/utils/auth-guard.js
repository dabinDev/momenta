const TAB_ROUTES = new Set([
  '/pages/create/index',
  '/pages/history/index',
  '/pages/settings/index',
])

function createProtectedActionContext({ source, action, route, payload }) {
  return {
    source: String(source || '').trim() || 'create',
    action: String(action || '').trim(),
    route: String(route || '').trim() || '/pages/create/index',
    payload: payload || null,
  }
}

function buildGuardResult({ requiresAuth, isAuthenticated, action, payload }) {
  if (!requiresAuth || isAuthenticated) {
    return {
      allowed: true,
      requiresAuth: Boolean(requiresAuth),
      action,
      pendingAction: null,
    }
  }

  return {
    allowed: false,
    requiresAuth: true,
    action,
    pendingAction: {
      action,
      payload: payload || null,
    },
  }
}

function resolvePostAuthAction(context) {
  if (!context || !context.route) {
    return {
      type: 'switchTab',
      url: '/pages/create/index',
      action: '',
      payload: null,
    }
  }

  if (TAB_ROUTES.has(context.route)) {
    return {
      type: 'switchTab',
      url: context.route,
      action: context.action,
      payload: context.payload || null,
    }
  }

  return {
    type: 'navigate',
    url: context.route,
    action: context.action,
    payload: context.payload || null,
  }
}

module.exports = {
  TAB_ROUTES,
  createProtectedActionContext,
  buildGuardResult,
  resolvePostAuthAction,
}
