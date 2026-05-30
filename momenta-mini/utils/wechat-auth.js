function buildWechatLoginPayload({ code, profile, inviteCode }) {
  return {
    code: String(code || '').trim(),
    profile: profile || undefined,
    invite_code: String(inviteCode || '').trim() || undefined,
  }
}

function buildInviteActivationPayload({ sessionToken, inviteCode, alias, phone }) {
  const normalizedInviteCode = String(inviteCode || '').trim()
  const normalizedAlias = String(alias || '').trim()
  const normalizedPhone = String(phone || '').trim()
  return {
    session_token: String(sessionToken || '').trim(),
    invite_code: normalizedInviteCode || undefined,
    alias: normalizedAlias || undefined,
    phone: normalizedPhone || undefined,
  }
}

function buildAccountBindPayload({ sessionToken, username, password }) {
  return {
    session_token: String(sessionToken || '').trim(),
    username: String(username || '').trim(),
    password: String(password || '').trim(),
  }
}

function normalizeWechatAuthResult(payload) {
  const status = String((payload && payload.status) || '').trim() || 'needs_invite_activation'
  return {
    status,
    accessToken: String((payload && payload.access_token) || '').trim(),
    sessionToken: String((payload && payload.session_token) || '').trim(),
    needsActivation: status !== 'authenticated',
    user: payload && payload.user ? payload.user : null,
    profile: payload && payload.profile ? payload.profile : null,
  }
}

module.exports = {
  buildWechatLoginPayload,
  buildInviteActivationPayload,
  buildAccountBindPayload,
  normalizeWechatAuthResult,
}
