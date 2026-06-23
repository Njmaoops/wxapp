const MAX_IMAGE_UPLOAD_BYTES = 2 * 1024 * 1024;
const MAX_IMAGE_UPLOAD_MB = MAX_IMAGE_UPLOAD_BYTES / (1024 * 1024);

function validateImageFile(file) {
  if (!file || !file.tempFilePath) {
    return false;
  }

  if (typeof file.size === 'number' && file.size > MAX_IMAGE_UPLOAD_BYTES) {
    wx.showToast({
      title: `图片不能超过${MAX_IMAGE_UPLOAD_MB}MB`,
      icon: 'none'
    });
    return false;
  }

  return true;
}

module.exports = {
  MAX_IMAGE_UPLOAD_BYTES,
  MAX_IMAGE_UPLOAD_MB,
  validateImageFile
};
