const test = require('node:test')
const assert = require('node:assert/strict')

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      const nextData = Object.assign({}, this.data)
      Object.keys(patch || {}).forEach((key) => {
        if (!key.includes('.')) {
          nextData[key] = patch[key]
          return
        }
        const segments = key.split('.')
        let cursor = nextData
        for (let index = 0; index < segments.length - 1; index += 1) {
          const segment = segments[index]
          cursor[segment] = Object.assign({}, cursor[segment] || {})
          cursor = cursor[segment]
        }
        cursor[segments[segments.length - 1]] = patch[key]
      })
      this.data = nextData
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

test('legacy register page no longer requires invite code to submit', async () => {
  const toastCalls = []
  const apiCalls = []
  global.wx = {
    showToast(payload) {
      toastCalls.push(payload)
    },
    navigateBack() {},
    setTimeout,
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.registerAccount = async (payload) => {
    apiCalls.push(payload)
    return {
      id: 1,
      username: payload.username,
    }
  }

  const page = createPage('../pages/register/index.js')
  page.data = {
    ...page.data,
    form: {
      username: 'legacy_user',
      email: 'legacy@example.com',
      password: 'secret123',
      invite_code: '',
      alias: 'legacy alias',
      phone: '13900000000',
    },
  }

  await page.submit.call(page)

  assert.equal(apiCalls.length, 1)
  assert.equal(apiCalls[0].invite_code, '')
  assert.equal(toastCalls.some((item) => item.title && String(item.title).includes('完整填写')), false)
})
