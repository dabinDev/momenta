const api = require('../../api/index')

Page({
  data: {
    form: {
      username: '',
      email: '',
      new_password: '',
    },
    submitting: false,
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
    if (!form.username || !form.email || !form.new_password) {
      wx.showToast({
        title: '请完整填写信息',
        icon: 'none',
      })
      return
    }
    this.setData({ submitting: true })
    try {
      await api.forgotPassword(form)
      wx.showToast({
        title: '密码已重置',
        icon: 'success',
      })
      setTimeout(() => {
        wx.navigateBack()
      }, 400)
    } catch (error) {
      wx.showToast({
        title: error.message || '重置失败',
        icon: 'none',
      })
    } finally {
      this.setData({ submitting: false })
    }
  },
})
