const test = require('node:test')
const assert = require('node:assert/strict')

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      this.data = Object.assign({}, this.data, patch)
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

test('video preview page downloads and saves current task video', async () => {
  const calls = []
  global.wx = {
    showToast(payload) {
      calls.push({ type: 'toast', payload })
    },
  }

  delete require.cache[require.resolve('../utils/download')]
  const downloadUtils = require('../utils/download')
  downloadUtils.downloadTaskVideo = async (taskId) => {
    calls.push({ type: 'download', taskId })
    return 'wxfile://temp/video.mp4'
  }
  downloadUtils.saveVideoToAlbum = async (filePath) => {
    calls.push({ type: 'save', filePath })
    return true
  }

  const page = createPage('../pages/video-preview/index.js')
  page.onLoad.call(page, {
    taskId: 'task-9',
    url: encodeURIComponent('https://example.com/video.mp4'),
  })

  await page.downloadAndSave.call(page)

  assert.deepEqual(calls[0], {
    type: 'download',
    taskId: 'task-9',
  })
  assert.deepEqual(calls[1], {
    type: 'save',
    filePath: 'wxfile://temp/video.mp4',
  })
  assert.equal(page.data.downloading, false)
})
