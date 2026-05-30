const api = require('../../api/index')

Page({
  data: {
    form: {
      username: '',
      email: '',
      password: '',
      invite_code: '',
      alias: '',
      phone: '',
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
    if (!form.username || !form.email || !form.password) {
      wx.showToast({
        title: '请完整填写注册信息',
        icon: 'none',
      })
      return
    }
    this.setData({ submitting: true })
    try {
      await api.registerAccount(form)
      wx.showToast({
        title: '注册成功',
        icon: 'success',
      })
      setTimeout(() => {
        wx.navigateBack()
      }, 400)
    } catch (error) {
      wx.showToast({
        title: error.message || '注册失败',
        icon: 'none',
      })
    } finally {
      this.setData({ submitting: false })
    }
  },
})
