import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  CREATE_TABS,
  buildImageCreationPayload,
  canConsumePointsForCreation,
  creationCostLabel,
  hasImageCreationSignal,
} from '../src/utils/createTabs.js'

test('create tabs are ordered as copy image video', () => {
  assert.deepEqual(
    CREATE_TABS.map((tab) => tab.key),
    ['copy', 'image', 'video']
  )
})

test('image creation payload trims prompt and maps uploaded image paths', () => {
  const payload = buildImageCreationPayload({
    prompt: '  warm tea cup  ',
    uploadedImages: [
      { path: '/media/a.png' },
      { url: 'https://example.com/b.png' },
      {},
      null,
    ],
  })

  assert.deepEqual(payload, {
    prompt: 'warm tea cup',
    images: ['/media/a.png', 'https://example.com/b.png'],
  })
})

test('image creation signal accepts either prompt or reference images', () => {
  assert.equal(hasImageCreationSignal({ prompt: '  ', images: [] }), false)
  assert.equal(hasImageCreationSignal({ prompt: 'tea cup', images: [] }), true)
  assert.equal(hasImageCreationSignal({ prompt: '', images: ['/media/a.png'] }), true)
})

test('copy is free and image costs one point', () => {
  assert.equal(creationCostLabel('copy', { pointsEnabled: true }), '免费')
  assert.equal(creationCostLabel('image', { pointsEnabled: true }), '1积分')
  assert.equal(creationCostLabel('image', { pointsEnabled: false }), '')
})

test('image point guard redirects to recharge when balance is insufficient', () => {
  assert.deepEqual(
    canConsumePointsForCreation('image', {
      pointsEnabled: true,
      pointsBalance: 0,
      rechargeEnabled: true,
      paymentEnabled: true,
    }),
    { ok: false, reason: 'recharge', cost: 1 }
  )
  assert.deepEqual(
    canConsumePointsForCreation('copy', {
      pointsEnabled: true,
      pointsBalance: 0,
      rechargeEnabled: true,
      paymentEnabled: true,
    }),
    { ok: true, reason: '', cost: 0 }
  )
})
