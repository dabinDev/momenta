const api = require('../../api/index')
const { showError, showInfo, showSuccess } = require('../../utils/ui')

function getPrimaryInviteCode(overview) {
  return overview && overview.primary_invite_code && overview.primary_invite_code.code
}

Page({
  data: {
    loading: false,
    overview: null,
  },

  async onShow() {
    this.setData({ loading: true })
    try {
      const overview = await api.fetchInviteOverview()
      this.setData({ overview })
    } catch (error) {
      showError(error, '读取邀请信息失败')
    } finally {
      this.setData({ loading: false })
    }
  },

  copyInviteCode() {
    const code = getPrimaryInviteCode(this.data.overview)
    if (!code) {
      showInfo('当前没有可用邀请码')
      return
    }

    wx.setClipboardData({
      data: code,
      success() {
        showSuccess('邀请码已复制')
      },
    })
  },

  copyInviteLink() {
    const code = getPrimaryInviteCode(this.data.overview)
    if (!code) {
      showInfo('当前没有可用邀请码')
      return
    }

    wx.setClipboardData({
      data: `/pages/launch/index?inviteCode=${encodeURIComponent(code)}`,
      success() {
        showSuccess('分享路径已复制')
      },
    })
  },

  onShareAppMessage() {
    const code = getPrimaryInviteCode(this.data.overview)
    const query = code ? `?inviteCode=${encodeURIComponent(code)}` : ''
    return {
      title: '赛隆视创',
      path: `/pages/launch/index${query}`,
    }
  },
})
