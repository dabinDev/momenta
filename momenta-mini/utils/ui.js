function showError(error, fallbackMessage) {
  wx.showToast({
    title: (error && error.message) || fallbackMessage || '操作失败，请稍后重试',
    icon: 'none',
  })
}

function showInfo(message) {
  wx.showToast({
    title: message,
    icon: 'none',
  })
}

function showSuccess(message) {
  wx.showToast({
    title: message,
    icon: 'success',
  })
}

function confirm(options) {
  return new Promise((resolve) => {
    wx.showModal({
      title: options.title || '请确认',
      content: options.content || '',
      confirmText: options.confirmText || '确定',
      cancelText: options.cancelText || '取消',
      success(result) {
        resolve(Boolean(result.confirm))
      },
      fail() {
        resolve(false)
      },
    })
  })
}

function promptQuickLogin(options) {
  if (options && options.page && typeof options.page.openQuickAuthSheet === 'function') {
    return options.page.openQuickAuthSheet({
      visible: true,
      title: options.title || '快捷登录',
      content:
        options.content || '当前功能需要登录后使用。你可以通过微信快捷登录继续。',
      confirmText: options.confirmText || '去登录',
      cancelText: options.cancelText || '稍后再说',
    })
  }

  return new Promise((resolve) => {
    wx.showModal({
      title: (options && options.title) || '快捷登录',
      content:
        (options && options.content) ||
        '当前功能需要登录后使用。你可以通过微信快捷登录继续。',
      confirmText: (options && options.confirmText) || '去登录',
      cancelText: (options && options.cancelText) || '稍后再说',
      success(result) {
        resolve(Boolean(result.confirm))
      },
      fail() {
        resolve(false)
      },
    })
  })
}

module.exports = {
  showError,
  showInfo,
  showSuccess,
  confirm,
  promptQuickLogin,
}
