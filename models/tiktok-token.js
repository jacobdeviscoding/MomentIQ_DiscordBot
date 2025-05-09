const mongoose = require('mongoose');

const TikTokTokenSchema = new mongoose.Schema({
  userId: {
    type: String,
    required: true,
    unique: true
  },
  accessToken: {
    type: String,
    required: true
  },
  accessTokenExpireIn: {
    type: Number,
    required: true
  },
  refreshToken: {
    type: String,
    required: true
  },
  refreshTokenExpireIn: {
    type: Number,
    required: true
  },
  openId: {
    type: String,
    required: true
  },
  sellerName: String,
  sellerBaseRegion: String,
  userType: Number,
  grantedScopes: [String],
  createdAt: {
    type: Date,
    default: Date.now
  },
  updatedAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('TikTokToken', TikTokTokenSchema);