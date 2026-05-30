const api = require('../../api/index')
const authStore = require('../../stores/auth')
const { showError, showInfo, promptQuickLogin } = require('../../utils/ui')
const { createProtectedActionContext } = require('../../utils/auth-guard')
const { mixinQuickAuthSheet } = require('../../utils/quick-auth-sheet')

Page(mixinQuickAuthSheet({
  data: {
    user: authStore.normalizeGuestUser(),
    latestRelease: null,
    isGuest: true,
  },

  async onShow() {
    authStore.hydrate()
    const hasToken = !!authStore.getToken()
    this.setData({
      user: hasToken
        ? authStore.getUser() || authStore.normalizeGuestUser()
        : authStore.normalizeGuestUser(),
      isGuest: !hasToken,
    })

    if (hasToken) {
      try {
        const user = await authStore.fetchCurrentUser()
        this.setData({
          user,
          isGuest: false,
        })
      } catch (_) {
        this.setData({
          user: authStore.getUser() || authStore.normalizeGuestUser(),
          isGuest: false,
        })
      }
    }

    this.setData({ latestRelease: null })
  },

  async ensureProtectedAction(action, payload, content) {
    authStore.hydrate()
    if (authStore.getToken()) {
      return true
    }

    authStore.setPendingAction(
      createProtectedActionContext({
        source: 'settings',
        action,
        route: '/pages/settings/index',
        payload: payload || null,
      })
    )

    const confirmed = await promptQuickLogin({
      page: this,
      content:
        content || '查看个人信息、邀请码、积分能力和其他个人数据前，需要先登录赛隆视创账号。',
    })
    if (confirmed) {
      wx.navigateTo({
        url: '/pages/login/index',
      })
    }
    return false
  },

  openProfile() {
    if (this.data.isGuest) {
      this.ensureProtectedAction('open-profile', null, '查看和编辑个人资料前，需要先登录赛隆视创账号。')
      return
    }
    wx.navigateTo({
      url: '/pages/profile/index',
    })
  },

  openPassword() {
    if (this.data.isGuest) {
      this.ensureProtectedAction('open-password', null, '修改密码前，需要先登录赛隆视创账号。')
      return
    }
    wx.navigateTo({
      url: '/pages/change-password/index',
    })
  },

  openInvite() {
    if (this.data.isGuest) {
      this.ensureProtectedAction('open-invite', null, '查看邀请码和邀请记录前，需要先登录赛隆视创账号。')
      return
    }
    wx.navigateTo({
      url: '/pages/invite/index',
    })
  },

  openRecharge() {
    if (this.data.isGuest) {
      this.ensureProtectedAction('open-recharge', null, '进入积分充值和支付能力前，需要先登录赛隆视创账号。')
      return
    }

    const user = this.data.user
    if (!user || !user.rechargeEnabled || !user.paymentEnabled) {
      showInfo('当前未开启积分充值功能')
      return
    }
    wx.navigateTo({
      url: '/pages/recharge/index',
    })
  },

  openReleaseInfo() {
    const latest = this.data.latestRelease && this.data.latestRelease.latest
    if (!latest || !(latest.download_url || latest.downloadUrl)) {
      showInfo('当前没有可用下载地址')
      return
    }
    wx.setClipboardData({
      data: latest.download_url || latest.downloadUrl,
    })
  },
}))
