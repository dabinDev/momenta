function downloadTaskVideo(taskId) {
  const app = getApp()
  const token = wx.getStorageSync('cylon_video_auth_token') || ''
  return new Promise((resolve, reject) => {
    wx.downloadFile({
      url: `${app.globalData.apiBaseUrl}/api/tasks/${taskId}/download`,
      header: token
        ? {
            Authorization: `Bearer ${token}`,
            token,
          }
        : {},
      success(result) {
        if (result.statusCode >= 400) {
          reject(new Error('下载失败，请稍后重试'))
          return
        }
        resolve(result.tempFilePath)
      },
      fail(error) {
        reject(new Error(error.errMsg || '下载失败，请稍后重试'))
      },
    })
  })
}

function saveVideoToAlbum(filePath) {
  return new Promise((resolve, reject) => {
    wx.saveVideoToPhotosAlbum({
      filePath,
      success() {
        resolve(true)
      },
      fail(error) {
        reject(new Error(error.errMsg || '保存失败，请稍后重试'))
      },
    })
  })
}

module.exports = {
  downloadTaskVideo,
  saveVideoToAlbum,
}
