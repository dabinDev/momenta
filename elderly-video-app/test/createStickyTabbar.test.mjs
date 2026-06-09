import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const css = readFileSync(new URL('../src/styles/base.css', import.meta.url), 'utf8')
const createPage = readFileSync(new URL('../src/pages/CreatePage.vue', import.meta.url), 'utf8')

function blockFor(selector) {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = css.match(new RegExp(`${escaped}\\s*\\{([^}]*)\\}`))
  return match?.[1] || ''
}

test('create tabbar stays inside the create page layout', () => {
  const tabbar = blockFor('.create-tabbar')

  assert.doesNotMatch(tabbar, /position:\s*fixed;/)
  assert.match(tabbar, /width:\s*100%;/)
  assert.match(tabbar, /margin:\s*0 0 16px;/)
})

test('create workspace does not reserve floating tabbar space', () => {
  const workspace = blockFor('.workspace--create')

  assert.match(workspace, /padding-top:\s*0;/)
})

test('create tabbar renders in the create page instead of teleporting to body', () => {
  assert.doesNotMatch(createPage, /<Teleport\s+to="body">[\s\S]*class="create-tabbar"/)
  assert.match(createPage, /<nav\s+class="create-tabbar"/)
})
