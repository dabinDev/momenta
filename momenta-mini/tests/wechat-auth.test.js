const test = require('node:test')
const assert = require('node:assert/strict')

const {
  buildWechatLoginPayload,
  buildInviteActivationPayload,
  buildAccountBindPayload,
  normalizeWechatAuthResult,
} = require('../utils/wechat-auth')

test('buildWechatLoginPayload keeps mini program login code and optional profile', () => {
  assert.deepEqual(
    buildWechatLoginPayload({
      code: 'wx-code',
      profile: { nickname: 'Momenta' },
      inviteCode: 'INV-9',
    }),
    {
      code: 'wx-code',
      profile: { nickname: 'Momenta' },
      invite_code: 'INV-9',
    }
  )
})

test('buildInviteActivationPayload trims invite code and nickname', () => {
  assert.deepEqual(
    buildInviteActivationPayload({
      sessionToken: 'session-1',
      inviteCode: ' ABC123 ',
      alias: '  小明  ',
      phone: '13800000000',
    }),
    {
      session_token: 'session-1',
      invite_code: 'ABC123',
      alias: '小明',
      phone: '13800000000',
    }
  )
})

test('buildInviteActivationPayload allows empty invite code for non-reward activation', () => {
  assert.deepEqual(
    buildInviteActivationPayload({
      sessionToken: 'session-2',
      inviteCode: '',
      alias: '  微信用户  ',
      phone: '',
    }),
    {
      session_token: 'session-2',
      invite_code: undefined,
      alias: '微信用户',
      phone: undefined,
    }
  )
})

test('buildAccountBindPayload supports account binding flow', () => {
  assert.deepEqual(
    buildAccountBindPayload({
      sessionToken: 'session-2',
      username: 'legacy-user',
      password: 'secret',
    }),
    {
      session_token: 'session-2',
      username: 'legacy-user',
      password: 'secret',
    }
  )
})

test('normalizeWechatAuthResult identifies activated users', () => {
  assert.deepEqual(
    normalizeWechatAuthResult({
      status: 'authenticated',
      access_token: 'jwt-token',
      user: {
        id: 1,
        username: 'bound-user',
      },
    }),
    {
      status: 'authenticated',
      accessToken: 'jwt-token',
      sessionToken: '',
      needsActivation: false,
      user: {
        id: 1,
        username: 'bound-user',
      },
      profile: null,
    }
  )
})

test('normalizeWechatAuthResult identifies invite activation branch', () => {
  assert.deepEqual(
    normalizeWechatAuthResult({
      status: 'needs_invite_activation',
      session_token: 'pending-session',
      profile: {
        nickname: '新用户',
      },
    }),
    {
      status: 'needs_invite_activation',
      accessToken: '',
      sessionToken: 'pending-session',
      needsActivation: true,
      user: null,
      profile: {
        nickname: '新用户',
      },
    }
  )
})
