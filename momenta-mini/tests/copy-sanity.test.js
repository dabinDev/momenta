const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

const files = [
  '../app.json',
  '../pages/create/index.wxml',
  '../pages/history/index.wxml',
  '../pages/settings/index.wxml',
  '../pages/register/index.wxml',
  '../pages/forgot-password/index.wxml',
  '../pages/change-password/index.wxml',
  '../pages/recharge/index.wxml',
  '../pages/video-preview/index.wxml',
  '../pages/invite/index.wxml',
  '../pages/profile/index.wxml',
  '../pages/create/index.js',
  '../pages/history/index.js',
  '../pages/settings/index.js',
  '../pages/register/index.js',
  '../pages/forgot-password/index.js',
  '../pages/invite/index.js',
  '../pages/profile/index.js',
  '../stores/auth.js',
]

const bannedTokens = ['璧涢殕', '娓稿', '鍒涗綔', '鍘嗗彶', '璐﹀彿', '鐧诲綍', '閭€', '澶辫触']

test('core mini program pages should not contain known garbled copy tokens', () => {
  files.forEach((relativePath) => {
    const absolutePath = path.join(__dirname, relativePath)
    const content = fs.readFileSync(absolutePath, 'utf8')
    bannedTokens.forEach((token) => {
      assert.equal(
        content.includes(token),
        false,
        `${relativePath} still contains garbled token: ${token}`
      )
    })
  })
})
