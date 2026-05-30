function recordOnce(maxDurationMs) {
  const recorderManager = wx.getRecorderManager()

  return new Promise((resolve, reject) => {
    let settled = false

    function cleanup() {
      recorderManager.offStop(handleStop)
      recorderManager.offError(handleError)
    }

    function handleStop(result) {
      if (settled) {
        return
      }
      settled = true
      cleanup()
      resolve(result.tempFilePath || '')
    }

    function handleError(error) {
      if (settled) {
        return
      }
      settled = true
      cleanup()
      reject(new Error((error && error.errMsg) || '录音失败，请稍后重试'))
    }

    recorderManager.onStop(handleStop)
    recorderManager.onError(handleError)

    recorderManager.start({
      duration: maxDurationMs || 60000,
      sampleRate: 16000,
      numberOfChannels: 1,
      encodeBitRate: 96000,
      format: 'mp3',
    })

    setTimeout(() => {
      recorderManager.stop()
    }, maxDurationMs || 60000)
  })
}

module.exports = {
  recordOnce,
}
