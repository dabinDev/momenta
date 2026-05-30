const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      this.data = Object.assign({}, this.data, patch)
    },
  })
}

function createPage(modulePath) {
  let pageConfig = null
  global.Page = (config) => {
    pageConfig = attachSetData(config)
    return pageConfig
  }
  delete require.cache[require.resolve(modulePath)]
  require(modulePath)
  return pageConfig
}

test('invite page share payload includes invite code in mini program path', () => {
  global.wx = {
    setClipboardData() {},
    showToast() {},
  }

  const page = createPage('../pages/invite/index.js')
  page.data.overview = {
    primary_invite_code: {
      code: 'INV123',
    },
  }

  const sharePayload = page.onShareAppMessage()
  assert.deepEqual(sharePayload, {
    title: '赛隆视创',
    path: '/pages/launch/index?inviteCode=INV123',
  })
})

test('invite page copies invite code and share link', () => {
  const clipboardCalls = []
  global.wx = {
    setClipboardData(payload) {
      clipboardCalls.push(payload)
      if (payload && typeof payload.success === 'function') {
        payload.success()
      }
    },
    showToast() {},
  }

  const page = createPage('../pages/invite/index.js')
  page.data.overview = {
    primary_invite_code: {
      code: 'INV123',
    },
  }

  page.copyInviteCode.call(page)
  page.copyInviteLink.call(page)

  assert.equal(clipboardCalls.length, 2)
  assert.equal(clipboardCalls[0].data, 'INV123')
  assert.equal(clipboardCalls[1].data, '/pages/launch/index?inviteCode=INV123')
})

test('invite page template should expose correct chinese copy', () => {
  const template = fs.readFileSync(
    path.join(__dirname, '../pages/invite/index.wxml'),
    'utf8'
  )

  assert.equal(template.includes('邀请中心'), true)
  assert.equal(template.includes('我的邀请码'), true)
  assert.equal(template.includes('立即分享给好友'), true)
})
