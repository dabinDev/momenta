const api = require('../../api/index')
const authStore = require('../../stores/auth')
const { showError, showSuccess, showInfo } = require('../../utils/ui')

Page({
  data: {
    form: {
      alias: '',
      email: '',
      phone: '',
    },
    submitting: false,
  },

  onShow() {
    authStore.hydrate()
    const user = authStore.getUser()
    if (!user) {
      return
    }
    this.setData({
      form: {
        alias: user.alias || '',
        email: user.email || '',
        phone: user.phone || '',
      },
    })
  },

  onFieldInput(event) {
    const field = event.currentTarget.dataset.field
    this.setData({
      [`form.${field}`]: event.detail.value,
    })
  },

  async submit() {
    if (this.data.submitting) {
      return
    }

    const form = this.data.form
    if (!form.alias || !form.email) {
      showInfo('请至少填写昵称和邮箱')
      return
    }

    this.setData({ submitting: true })
    try {
      await api.updateCurrentProfile(form)
      await authStore.fetchCurrentUser()
      showSuccess('资料已更新')
      setTimeout(() => {
        wx.navigateBack()
      }, 400)
    } catch (error) {
      showError(error, '更新资料失败')
    } finally {
      this.setData({ submitting: false })
    }
  },
})
