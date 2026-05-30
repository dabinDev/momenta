const authStore = require('../../stores/auth')
const storage = require('../../utils/storage')
const api = require('../../api/index')
const { normalizeWechatAuthResult } = require('../../utils/wechat-auth')

function requestWechatLoginCode() {
  return new Promise((resolve, reject) => {
    wx.login({
      success(result) {
        const code = String((result && result.code) || '').trim()
        if (code) {
          resolve(code)
          return
        }
        reject(new Error('missing wechat login code'))
      },
      fail(error) {
        reject(error || new Error('wechat login failed'))
      },
    })
  })
}

Page({
  onLoad(options) {
    const inviteCode = String((options && options.inviteCode) || '').trim()
    if (inviteCode) {
      storage.setShareInviteCode(inviteCode)
    }
  },

  async onShow() {
    authStore.hydrate()
    if (authStore.getToken()) {
      try {
        await authStore.fetchCurrentUser()
      } catch (_) {
        // Keep the local session and allow the user to continue.
      }
    } else {
      await this.tryRestoreWechatSession()
    }
    wx.switchTab({
      url: '/pages/create/index',
    })
  },

  async tryRestoreWechatSession() {
    try {
      const code = await requestWechatLoginCode()
      const data = await api.wechatLogin({
        code,
        inviteCode: storage.getShareInviteCode(),
      })
      const normalized = normalizeWechatAuthResult(data)
      if (normalized.needsActivation || !normalized.accessToken) {
        return
      }
      storage.setToken(normalized.accessToken)
      if (normalized.user) {
        storage.setUser(normalized.user)
      }
      authStore.hydrate()
      await authStore.fetchCurrentUser()
    } catch (_) {
      // Guest preview should not be interrupted by silent login failures.
    }
  },
})
