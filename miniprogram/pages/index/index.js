const app = getApp()

Page({
  data: {
    url: '',
  },
  onLoad(options) {
    const url = decodeURIComponent(options.url || app.globalData.h5Url || '')
    this.setData({ url })
  },
})
