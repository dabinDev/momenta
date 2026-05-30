const TOKEN_KEY = 'cylon_video_auth_token'
const USER_KEY = 'cylon_video_auth_user'
const RELEASE_KEY = 'cylon_video_latest_release'
const PENDING_ACTION_KEY = 'cylon_video_pending_action'
const POST_AUTH_ACTION_KEY = 'cylon_video_post_auth_action'
const WECHAT_SESSION_KEY = 'cylon_video_wechat_session'
const SHARE_INVITE_CODE_KEY = 'cylon_video_share_invite_code'

function readJson(key) {
  try {
    return wx.getStorageSync(key) || null
  } catch (_) {
    return null
  }
}

function writeJson(key, value) {
  if (!value) {
    wx.removeStorageSync(key)
    return
  }
  wx.setStorageSync(key, value)
}

function getToken() {
  try {
    return wx.getStorageSync(TOKEN_KEY) || ''
  } catch (_) {
    return ''
  }
}

function setToken(token) {
  if (!token) {
    wx.removeStorageSync(TOKEN_KEY)
    return
  }
  wx.setStorageSync(TOKEN_KEY, token)
}

function getUser() {
  return readJson(USER_KEY)
}

function setUser(user) {
  writeJson(USER_KEY, user)
}

function getLatestRelease() {
  return readJson(RELEASE_KEY)
}

function setLatestRelease(release) {
  writeJson(RELEASE_KEY, release)
}

function getPendingAction() {
  return readJson(PENDING_ACTION_KEY)
}

function setPendingAction(action) {
  writeJson(PENDING_ACTION_KEY, action)
}

function getPostAuthAction() {
  return readJson(POST_AUTH_ACTION_KEY)
}

function setPostAuthAction(action) {
  writeJson(POST_AUTH_ACTION_KEY, action)
}

function consumePostAuthAction() {
  const action = getPostAuthAction()
  wx.removeStorageSync(POST_AUTH_ACTION_KEY)
  return action
}

function getWechatSession() {
  return readJson(WECHAT_SESSION_KEY)
}

function setWechatSession(session) {
  writeJson(WECHAT_SESSION_KEY, session)
}

function getShareInviteCode() {
  try {
    return String(wx.getStorageSync(SHARE_INVITE_CODE_KEY) || '').trim()
  } catch (_) {
    return ''
  }
}

function setShareInviteCode(code) {
  const normalized = String(code || '').trim().toUpperCase()
  if (!normalized) {
    wx.removeStorageSync(SHARE_INVITE_CODE_KEY)
    return
  }
  wx.setStorageSync(SHARE_INVITE_CODE_KEY, normalized)
}

function consumeShareInviteCode() {
  const code = getShareInviteCode()
  wx.removeStorageSync(SHARE_INVITE_CODE_KEY)
  return code
}

function clearSession() {
  wx.removeStorageSync(TOKEN_KEY)
  wx.removeStorageSync(USER_KEY)
  wx.removeStorageSync(RELEASE_KEY)
  wx.removeStorageSync(PENDING_ACTION_KEY)
  wx.removeStorageSync(POST_AUTH_ACTION_KEY)
  wx.removeStorageSync(WECHAT_SESSION_KEY)
}

module.exports = {
  TOKEN_KEY,
  USER_KEY,
  RELEASE_KEY,
  PENDING_ACTION_KEY,
  POST_AUTH_ACTION_KEY,
  WECHAT_SESSION_KEY,
  SHARE_INVITE_CODE_KEY,
  getToken,
  setToken,
  getUser,
  setUser,
  getLatestRelease,
  setLatestRelease,
  getPendingAction,
  setPendingAction,
  getPostAuthAction,
  setPostAuthAction,
  consumePostAuthAction,
  getWechatSession,
  setWechatSession,
  getShareInviteCode,
  setShareInviteCode,
  consumeShareInviteCode,
  clearSession,
}
