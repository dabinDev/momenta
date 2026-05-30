const DEFAULT_SHEET_STATE = {
  visible: false,
  title: '快捷登录',
  content: '当前功能需要登录后使用。你可以通过微信快捷登录继续。',
  confirmText: '去登录',
  cancelText: '稍后再说',
}

function createQuickAuthSheetState(overrides) {
  return Object.assign({}, DEFAULT_SHEET_STATE, overrides || {})
}

function mixinQuickAuthSheet(pageConfig) {
  const nextConfig = pageConfig || {}
  const nextData = Object.assign({}, nextConfig.data || {})
  nextData.quickAuthSheet = createQuickAuthSheetState(nextData.quickAuthSheet)
  nextConfig.data = nextData
  nextConfig._quickAuthSheetResolver = null

  nextConfig.openQuickAuthSheet = function openQuickAuthSheet(options) {
    if (typeof this._quickAuthSheetResolver === 'function') {
      this._quickAuthSheetResolver(false)
    }

    const state = createQuickAuthSheetState(options)
    this.setData({
      quickAuthSheet: state,
    })

    return new Promise((resolve) => {
      this._quickAuthSheetResolver = resolve
    })
  }

  nextConfig.closeQuickAuthSheet = function closeQuickAuthSheet(result) {
    const resolver = this._quickAuthSheetResolver
    this._quickAuthSheetResolver = null
    this.setData({
      quickAuthSheet: createQuickAuthSheetState({
        visible: false,
        title: this.data.quickAuthSheet && this.data.quickAuthSheet.title
          ? this.data.quickAuthSheet.title
          : DEFAULT_SHEET_STATE.title,
        content: this.data.quickAuthSheet && this.data.quickAuthSheet.content
          ? this.data.quickAuthSheet.content
          : DEFAULT_SHEET_STATE.content,
        confirmText: this.data.quickAuthSheet && this.data.quickAuthSheet.confirmText
          ? this.data.quickAuthSheet.confirmText
          : DEFAULT_SHEET_STATE.confirmText,
        cancelText: this.data.quickAuthSheet && this.data.quickAuthSheet.cancelText
          ? this.data.quickAuthSheet.cancelText
          : DEFAULT_SHEET_STATE.cancelText,
      }),
    })
    if (typeof resolver === 'function') {
      resolver(Boolean(result))
    }
  }

  nextConfig.cancelQuickAuthSheet = function cancelQuickAuthSheet() {
    this.closeQuickAuthSheet(false)
  }

  nextConfig.confirmQuickAuthSheet = function confirmQuickAuthSheet() {
    this.closeQuickAuthSheet(true)
  }

  return nextConfig
}

module.exports = {
  DEFAULT_SHEET_STATE,
  createQuickAuthSheetState,
  mixinQuickAuthSheet,
}
