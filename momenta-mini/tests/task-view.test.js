const test = require('node:test')
const assert = require('node:assert/strict')

const {
  buildPaginationState,
  buildPointsLabel,
  normalizeTask,
} = require('../utils/task-view')

test('buildPointsLabel prefers refund label when task was refunded', () => {
  assert.equal(
    buildPointsLabel({
      points_cost: 10,
      points_refunded: true,
    }),
    '已退回 10 积分'
  )
})

test('normalizeTask builds display labels from backend payload', () => {
  const normalized = normalizeTask({
    id: 1,
    status: 'completed',
    display_text: '测试视频',
    duration: 20,
    created_at: '2026-05-24T10:00:00',
    points_cost: 15,
    creation_mode: 'custom',
    video_url: 'https://example.com/video.mp4',
  })

  assert.equal(normalized.displayTitle, '测试视频')
  assert.equal(normalized.statusMeta.label, '已完成')
  assert.equal(normalized.durationLabel, '20 秒')
  assert.equal(normalized.pointsLabel, '已扣 15 积分')
  assert.equal(normalized.modeLabel, '自定义')
  assert.equal(normalized.playableUrl, 'https://example.com/video.mp4')
})

test('buildPaginationState exposes previous and next availability', () => {
  const state = buildPaginationState(2, 25, 10)
  assert.deepEqual(state, {
    page: 2,
    total: 25,
    limit: 10,
    totalPages: 3,
    canPrev: true,
    canNext: true,
  })
})
