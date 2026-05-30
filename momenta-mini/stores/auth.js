const api = require('../api/index')
const storage = require('../utils/storage')

function normalizeGuestUser() {
  return {
    id: 0,
    username: '',
    alias: '',
    displayName: '游客',
    isGuest: true,
    pointsBalance: 0,
    totalPointsSpent: 0,
    totalPointsRecharged: 0,
    videoGenerationCost: 0,
    pointsEnabled: false,
    rechargeEnabled: false,
    paymentEnabled: false,
    paymentMethods: [],
  }
}

function normalizeUser(user) {
  if (!user || typeof user !== 'object') {
    return normalizeGuestUser()
  }

  const pointsSummary =
    user && typeof user.points_summary === 'object' ? user.points_summary : {}
  const featureFlags =
    user && typeof user.feature_flags === 'object' ? user.feature_flags : {}

  const pointsEnabled =
    (user && user.points_enabled) !== false &&
    featureFlags.points_enabled !== false &&
    pointsSummary.points_enabled !== false
  const rechargeEnabled =
    (user && user.recharge_enabled) === true ||
    featureFlags.recharge_enabled === true ||
    pointsSummary.recharge_enabled === true
  const paymentEnabled =
    (user && user.payment_enabled) === true || pointsSummary.payment_enabled === true

  return Object.assign({}, user, {
    displayName: String((user && (user.alias || user.username)) || '游客').trim() || '游客',
    isGuest: false,
    pointsBalance: Number((user && user.points_balance) ?? pointsSummary.points_balance ?? 0),
    totalPointsSpent: Number((user && user.total_points_spent) ?? pointsSummary.total_points_spent ?? 0),
    totalPointsRecharged: Number((user && user.total_points_recharged) ?? pointsSummary.total_points_recharged ?? 0),
    videoGenerationCost: Number((user && user.video_generation_cost) ?? pointsSummary.video_generation_cost ?? 0),
    pointsEnabled,
    rechargeEnabled: pointsEnabled && rechargeEnabled,
    paymentEnabled: pointsEnabled && rechargeEnabled && paymentEnabled,
    paymentMethods: Array.isArray(user && user.payment_methods)
      ? user.payment_methods
      : Array.isArray(pointsSummary.payment_methods)
        ? pointsSummary.payment_methods
        : [],
  })
}

let currentUser = null
let hydrated = false

function hydrate() {
  if (hydrated) {
    return
  }
  const savedUser = storage.getUser()
  currentUser = savedUser ? normalizeUser(savedUser) : null
  hydrated = true
}

function getUser() {
  hydrate()
  return currentUser
}

function getToken() {
  return storage.getToken()
}

function isLoggedIn() {
  return Boolean(getToken())
}

async function login(credentials) {
  const data = await api.login(credentials)
  storage.setToken((data && data.access_token) || '')
  return fetchCurrentUser()
}

async function fetchCurrentUser() {
  const profile = await api.getCurrentUser()
  currentUser = normalizeUser(profile)
  storage.setUser(currentUser)
  return currentUser
}

function logout() {
  currentUser = null
  storage.clearSession()
}

function getPendingAction() {
  return storage.getPendingAction()
}

function setPendingAction(action) {
  storage.setPendingAction(action)
}

function consumePendingAction() {
  const pendingAction = storage.getPendingAction()
  storage.setPendingAction(null)
  return pendingAction
}

function getPostAuthAction() {
  return storage.getPostAuthAction()
}

function setPostAuthAction(action) {
  storage.setPostAuthAction(action)
}

function consumePostAuthAction() {
  return storage.consumePostAuthAction()
}

function getWechatSession() {
  return storage.getWechatSession()
}

function setWechatSession(session) {
  storage.setWechatSession(session)
}

module.exports = {
  hydrate,
  getUser,
  getToken,
  isLoggedIn,
  login,
  fetchCurrentUser,
  logout,
  getPendingAction,
  setPendingAction,
  consumePendingAction,
  getPostAuthAction,
  setPostAuthAction,
  consumePostAuthAction,
  getWechatSession,
  setWechatSession,
  normalizeGuestUser,
  normalizeUser,
}
