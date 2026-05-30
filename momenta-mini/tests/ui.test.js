const test = require('node:test')
const assert = require('node:assert/strict')

function createWxStub() {
  return {
    _calls: [],
    showModal(payload) {
      this._calls.push({ fn: 'showModal', payload })
      if (payload && typeof payload.success === 'function') {
        payload.success({ confirm: true, cancel: false })
      }
    },
    showToast(payload) {
      this._calls.push({ fn: 'showToast', payload })
    },
  }
}

test('promptQuickLogin prefers page-level quick auth sheet when available', async () => {
  global.wx = createWxStub()
  delete require.cache[require.resolve('../utils/ui')]
  const ui = require('../utils/ui')

  let capturedOptions = null
  const page = {
    openQuickAuthSheet(options) {
      capturedOptions = options
      return Promise.resolve(true)
    },
  }

  const confirmed = await ui.promptQuickLogin({
    page,
    title: '快捷登录',
    content: '继续前请先登录',
  })

  assert.equal(confirmed, true)
  assert.equal(global.wx._calls.length, 0)
  assert.deepEqual(capturedOptions, {
    visible: true,
    title: '快捷登录',
    content: '继续前请先登录',
    confirmText: '去登录',
    cancelText: '稍后再说',
  })
})
