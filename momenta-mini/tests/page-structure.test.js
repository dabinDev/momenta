const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

const sourcePages = [
  'launch',
  'login',
  'register',
  'forgot-password',
  'create',
  'history',
  'settings',
  'invite',
  'recharge',
  'profile',
  'change-password',
  'video-preview',
]

test('all mini program pages declare required source files', () => {
  const pagesDir = path.join(__dirname, '..', 'pages')

  sourcePages.forEach((pageName) => {
    const pageDir = path.join(pagesDir, pageName)
    assert.equal(fs.existsSync(pageDir), true, `missing page directory: ${pageName}`)
    assert.equal(fs.existsSync(path.join(pageDir, 'index.js')), true, `missing index.js for ${pageName}`)
    assert.equal(fs.existsSync(path.join(pageDir, 'index.wxml')), true, `missing index.wxml for ${pageName}`)
    assert.equal(fs.existsSync(path.join(pageDir, 'index.wxss')), true, `missing index.wxss for ${pageName}`)
  })
})

test('mini program launch package hides legacy account and payment pages', () => {
  const appJsonPath = path.join(__dirname, '..', 'app.json')
  const appConfig = JSON.parse(fs.readFileSync(appJsonPath, 'utf8'))
  const exposedPages = new Set(appConfig.pages || [])

  assert.equal(exposedPages.has('pages/register/index'), false)
  assert.equal(exposedPages.has('pages/forgot-password/index'), false)
  assert.equal(exposedPages.has('pages/change-password/index'), false)
  assert.equal(exposedPages.has('pages/recharge/index'), false)
})
