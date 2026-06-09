import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const source = readFileSync(new URL('../src/views/system/app-config/index.vue', import.meta.url), 'utf8')

test('global app config exposes complete image generation connection fields', () => {
  assert.match(source, /label="图片服务地址"[\s\S]*globalForm\.image_base_url/)
  assert.match(source, /label="图片服务 SK"[\s\S]*globalForm\.image_api_key/)
  assert.match(source, /label="图片生成模型"[\s\S]*globalForm\.image_model/)
})

test('private app config exposes complete image generation override fields', () => {
  assert.match(source, /label="专属图片服务地址"[\s\S]*privateForm\.image_base_url/)
  assert.match(source, /label="专属图片服务 SK"[\s\S]*privateForm\.image_api_key/)
  assert.match(source, /label="专属图片模型"[\s\S]*privateForm\.image_model/)
})
