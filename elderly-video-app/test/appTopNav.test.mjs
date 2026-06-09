import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const css = readFileSync(new URL('../src/styles/base.css', import.meta.url), 'utf8')

function blockFor(selector) {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = css.match(new RegExp(`${escaped}\\s*\\{([^}]*)\\}`))
  return match?.[1] || ''
}

function blocksFor(selector) {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return [...css.matchAll(new RegExp(`${escaped}\\s*\\{([^}]*)\\}`, 'g'))].map((match) => match[1])
}

test('main app nav floats at the bottom of the viewport', () => {
  const nav = blockFor('.bottom-nav')

  assert.match(nav, /position:\s*fixed;/)
  assert.match(nav, /bottom:\s*calc\(/)
  assert.match(nav, /left:\s*50%;/)
  assert.match(nav, /transform:\s*translateX\(-50%\);/)
})

test('app shell reserves bottom space for the floating main nav', () => {
  const shells = blocksFor('.app-shell')

  assert.ok(shells.some((shell) => /padding-bottom:\s*calc\((?:104|96)px \+ env\(safe-area-inset-bottom\)\);/.test(shell)))
  assert.ok(shells.every((shell) => !/padding-top:\s*calc\(\d+px \+ env\(safe-area-inset-top\)\);/.test(shell)))
})
