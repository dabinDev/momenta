const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

test('tabbar config declares default and selected icons for all tabs', () => {
  const appJsonPath = path.join(__dirname, '..', 'app.json')
  const appConfig = JSON.parse(fs.readFileSync(appJsonPath, 'utf8'))
  const tabs = (appConfig.tabBar && appConfig.tabBar.list) || []

  assert.equal(appConfig.window.navigationBarTitleText, '赛隆视创')
  assert.equal(tabs.length, 3)
  assert.deepEqual(
    tabs.map((tab) => tab.text),
    ['创作', '历史', '我的']
  )
  tabs.forEach((tab) => {
    assert.ok(tab.iconPath, `missing iconPath for ${tab.pagePath}`)
    assert.ok(tab.selectedIconPath, `missing selectedIconPath for ${tab.pagePath}`)
    const iconAbsolutePath = path.join(__dirname, '..', tab.iconPath)
    const selectedAbsolutePath = path.join(__dirname, '..', tab.selectedIconPath)
    assert.ok(fs.existsSync(iconAbsolutePath), `missing file ${tab.iconPath}`)
    assert.ok(
      fs.existsSync(selectedAbsolutePath),
      `missing file ${tab.selectedIconPath}`
    )
    const iconStats = fs.statSync(iconAbsolutePath)
    const selectedStats = fs.statSync(selectedAbsolutePath)
    assert.ok(iconStats.size > 500, `icon file too small: ${tab.iconPath}`)
    assert.ok(selectedStats.size > 500, `icon file too small: ${tab.selectedIconPath}`)
  })
})
