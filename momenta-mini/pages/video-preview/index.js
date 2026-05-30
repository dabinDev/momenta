const { downloadTaskVideo, saveVideoToAlbum } = require('../../utils/download')
const { showError, showSuccess } = require('../../utils/ui')

Page({
  data: {
    taskId: '',
    url: '',
    downloading: false,
  },

  onLoad(options) {
    this.setData({
      taskId: options.taskId || '',
      url: decodeURIComponent(options.url || ''),
    })
  },

  async downloadAndSave() {
    if (this.data.downloading || !this.data.taskId) {
      return
    }
    this.setData({ downloading: true })
    try {
      const tempFilePath = await downloadTaskVideo(this.data.taskId)
      await saveVideoToAlbum(tempFilePath)
      showSuccess('视频已保存到相册')
    } catch (error) {
      showError(error, '下载或保存失败')
    } finally {
      this.setData({ downloading: false })
    }
  },

  onShareAppMessage() {
    return {
      title: '赛隆视创视频预览',
      path: `/pages/video-preview/index?taskId=${this.data.taskId}&url=${encodeURIComponent(this.data.url)}`,
    }
  },
})
