import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  buildHistoryQuery,
  getHistoryItemType,
  getHistoryTypeLabel,
} from '../src/utils/historyItems.js'

test('history item type maps backend task types to copy image video', () => {
  assert.equal(getHistoryItemType({ task_type: 'copywriting' }), 'copy')
  assert.equal(getHistoryItemType({ task_type: 'image_generation' }), 'image')
  assert.equal(getHistoryItemType({ task_type: 'text_to_video' }), 'video')
  assert.equal(getHistoryItemType({ task_type: 'custom' }), 'video')
})

test('history type labels are user facing', () => {
  assert.equal(getHistoryTypeLabel({ task_type: 'copywriting' }), '文案创作')
  assert.equal(getHistoryTypeLabel({ task_type: 'image_generation' }), '图片创作')
  assert.equal(getHistoryTypeLabel({ task_type: 'simple' }), '视频创作')
})

test('history query keeps status and type filters independent', () => {
  assert.deepEqual(buildHistoryQuery({ page: 2, pageSize: 8, status: 'failed', type: 'image' }), {
    page: 2,
    limit: 8,
    filter: 'failed',
    type: 'image',
  })
})
