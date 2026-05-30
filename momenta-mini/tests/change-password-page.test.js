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

test('change password page prevents submit when confirm password mismatches', async () => {
  const calls = []
  global.wx = {
    showToast(payload) {
      calls.push(payload)
    },
    navigateBack() {},
  }

  const page = createPage('../pages/change-password/index.js')
  page.data = {
    ...page.data,
    form: {
      old_password: 'oldpass1',
      new_password: 'newpass1',
      confirm_password: 'newpass2',
    },
  }

  await page.submit.call(page)

  assert.equal(calls.length, 1)
})

test('change password page submits new password and navigates back', async () => {
  const calls = []
  global.wx = {
    showToast(payload) {
      calls.push({ type: 'toast', payload })
    },
    navigateBack() {
      calls.push({ type: 'back' })
    },
  }
  global.setTimeout = (fn) => {
    fn()
    return 1
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.changePassword = async (payload) => {
    calls.push({ type: 'api', payload })
  }

  const page = createPage('../pages/change-password/index.js')
  page.data = {
    ...page.data,
    form: {
      old_password: 'oldpass1',
      new_password: 'newpass1',
      confirm_password: 'newpass1',
    },
  }

  await page.submit.call(page)

  assert.deepEqual(calls[0], {
    type: 'api',
    payload: {
      old_password: 'oldpass1',
      new_password: 'newpass1',
    },
  })
  assert.equal(calls.some((item) => item.type === 'back'), true)
})
