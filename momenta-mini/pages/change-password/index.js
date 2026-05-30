const api = require('../../api/index')
const { showError, showSuccess, showInfo } = require('../../utils/ui')

Page({
  data: {
    form: {
      old_password: '',
      new_password: '',
      confirm_password: '',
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
    if (!form.old_password || !form.new_password || !form.confirm_password) {
      showInfo('请完整填写密码信息')
      return
    }
    if (form.new_password !== form.confirm_password) {
      showInfo('两次输入的新密码不一致')
      return
    }
    this.setData({ submitting: true })
    try {
      await api.changePassword({
        old_password: form.old_password,
        new_password: form.new_password,
      })
      showSuccess('密码修改成功')
      setTimeout(() => {
        wx.navigateBack()
      }, 400)
    } catch (error) {
      showError(error, '修改密码失败')
    } finally {
      this.setData({ submitting: false })
    }
  },
})
