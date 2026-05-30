const api = require('../../api/index')
const authStore = require('../../stores/auth')
const storage = require('../../utils/storage')
const { resolvePostAuthAction } = require('../../utils/auth-guard')
const { normalizeWechatAuthResult } = require('../../utils/wechat-auth')

function openMiniProgramLogin() {
  return new Promise((resolve, reject) => {
    wx.login({
      success(result) {
        if (result && result.code) {
          resolve(result.code)
          return
        }
        reject(new Error('未获取到微信登录凭证'))
      },
      fail(error) {
        reject(error || new Error('微信登录失败'))
      },
    })
  })
}

function maskPhone(phone) {
  const normalized = String(phone || '').replace(/\s+/g, '')
  if (normalized.length < 7) {
    return normalized
  }
  return `${normalized.slice(0, 3)}****${normalized.slice(-4)}`
}

function resolveWechatPhoneMessage(error) {
  const message = String((error && error.message) || '').trim()
  if (!message) {
    return '微信手机号获取失败'
  }
  return message
}

Page({
  data: {
    authMode: 'wechat',
    submitting: false,
    shareInviteCode: '',
    activation: {
      status: 'idle',
      expanded: false,
      inviteCode: '',
      alias: '',
      phone: '',
      phoneMasked: '',
      phoneAuthorized: false,
      avatarUrl: '',
    },
  },

  onLoad(options) {
    const inviteCode = String(
      (options && options.inviteCode) || storage.getShareInviteCode() || ''
    )
      .trim()
      .toUpperCase()

    if (inviteCode) {
      storage.setShareInviteCode(inviteCode)
      this.setData({
        shareInviteCode: inviteCode,
        'activation.inviteCode': inviteCode,
      })
    }
  },

  onActivationFieldInput(event) {
    const field = event.currentTarget.dataset.field
    this.setData({
      [`activation.${field}`]: event.detail.value,
    })
  },

  onNicknameInput(event) {
    const value = event && event.detail ? event.detail.value : ''
    this.setData({
      'activation.alias': value,
    })
  },

  onChooseAvatar(event) {
    const avatarUrl = event && event.detail ? event.detail.avatarUrl : ''
    if (!avatarUrl) {
      return
    }
    this.setData({
      'activation.avatarUrl': avatarUrl,
    })
  },

  async onGetPhoneNumber(event) {
    const detail = event && event.detail ? event.detail : {}
    const authorizationCode = String(detail.code || '').trim()
    const directPhoneNumber = String(detail.phoneNumber || '').trim()
    if (!authorizationCode && !directPhoneNumber) {
      return
    }

    const wechatSession = authStore.getWechatSession()
    if (!wechatSession || !wechatSession.session_token) {
      wx.showToast({
        title: '请先完成微信登录',
        icon: 'none',
      })
      return
    }

    try {
      const data = await api.bindWechatPhone({
        sessionToken: wechatSession.session_token,
        code: authorizationCode || undefined,
        phoneNumber: directPhoneNumber || undefined,
      })
      const phoneNumber = String((data && data.phone_number) || directPhoneNumber || '').trim()
      if (!phoneNumber) {
        return
      }
      this.setData({
        'activation.phone': phoneNumber,
        'activation.phoneMasked': maskPhone(phoneNumber),
        'activation.phoneAuthorized': true,
      })
    } catch (error) {
      wx.showToast({
        title: resolveWechatPhoneMessage(error),
        icon: 'none',
      })
    }
  },

  expandActivationForm() {
    this.setData({
      authMode: 'activate',
      'activation.expanded': true,
    })
  },

  async startWechatLogin() {
    if (this.data.submitting) {
      return
    }

    this.setData({ submitting: true })
    try {
      const code = await openMiniProgramLogin()
      const data = await api.wechatLogin({
        code,
        profile: {},
        inviteCode: this.data.shareInviteCode || this.data.activation.inviteCode,
      })
      const normalized = normalizeWechatAuthResult(data)
      if (normalized.needsActivation) {
        authStore.setWechatSession({
          session_token: normalized.sessionToken,
          status: normalized.status,
          profile: normalized.profile,
          invite_code: this.data.shareInviteCode || this.data.activation.inviteCode || '',
        })
        this.setData({
          authMode: 'activate',
          'activation.status': normalized.status,
          'activation.expanded': true,
          'activation.alias':
            normalized.profile && normalized.profile.nickname
              ? normalized.profile.nickname
              : this.data.activation.alias,
        })
        return
      }
      await this.finishWechatAuth(data)
    } catch (error) {
      wx.showToast({
        title: error.message || '微信登录失败',
        icon: 'none',
      })
    } finally {
      this.setData({ submitting: false })
    }
  },

  async submitActivation() {
    if (this.data.submitting) {
      return
    }

    const wechatSession = authStore.getWechatSession()
    if (!wechatSession || !wechatSession.session_token) {
      wx.showToast({
        title: '请先完成微信登录',
        icon: 'none',
      })
      return
    }

    const inviteCode =
      String(this.data.activation.inviteCode || this.data.shareInviteCode || '').trim().toUpperCase()

    this.setData({ submitting: true })
    try {
      const data = await api.activateWechatInvite({
        sessionToken: wechatSession.session_token,
        inviteCode,
        alias: this.data.activation.alias,
        phone: this.data.activation.phone,
      })
      await this.finishWechatAuth(data)
    } catch (error) {
      wx.showToast({
        title: error.message || '邀请码激活失败',
        icon: 'none',
      })
    } finally {
      this.setData({ submitting: false })
    }
  },

  async finishWechatAuth(data) {
    const normalized = normalizeWechatAuthResult(data)
    authStore.setWechatSession(null)
    storage.consumeShareInviteCode()
    if (normalized.accessToken) {
      wx.setStorageSync('cylon_video_auth_token', normalized.accessToken)
    }
    if (normalized.user) {
      wx.setStorageSync('cylon_video_auth_user', normalized.user)
    }
    authStore.hydrate()
    await authStore.fetchCurrentUser()
    this.navigateAfterAuth()
  },

  navigateAfterAuth() {
    const pendingAction = authStore.consumePendingAction()
    const nextAction = resolvePostAuthAction(pendingAction)
    if (nextAction.type === 'switchTab' && pendingAction && pendingAction.route) {
      authStore.setPostAuthAction(pendingAction)
    }
    if (nextAction.type === 'navigate') {
      wx.navigateTo({
        url: nextAction.url,
      })
      return
    }
    wx.switchTab({
      url: nextAction.url,
    })
  },
})
