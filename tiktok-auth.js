const express = require('express');
const axios = require('axios');
const crypto = require('crypto');
require('dotenv').config();

const router = express.Router();

// TikTok Shop API configuration
const TIKTOK_APP_KEY = process.env.TIKTOK_APP_KEY;
const TIKTOK_APP_SECRET = process.env.TIKTOK_APP_SECRET;
const TIKTOK_AUTH_URL = 'https://shop.tiktok.com/alliance/creator/auth';
const TIKTOK_TOKEN_URL = 'https://auth.tiktok-shops.com/api/v2/token/get';
const TIKTOK_REFRESH_URL = 'https://auth.tiktok-shops.com/api/v2/token/refresh';
const TIKTOK_API_BASE = 'https://open-api.tiktokglobalshop.com';
const REDIRECT_URL = process.env.NODE_ENV === 'production' 
  ? 'https://yourdomain.com/tiktok/callback' 
  : 'http://localhost:8000/tiktok/callback';

// Database mock - replace with your actual database implementation
const userTokens = {};

// Generate TikTok Shop API signature
function generateSign(path, params, app_secret, body = null) {
  // Step 1: Extract and sort query parameters (excluding sign and access_token)
  const excludeKeys = ["access_token", "sign"];
  const sortedParams = Object.keys(params)
    .filter(key => !excludeKeys.includes(key))
    .sort()
    .map(key => ({ key, value: params[key] }));
  
  // Step 2: Concatenate parameters as {key}{value}
  const paramString = sortedParams
    .map(({ key, value }) => `${key}${value}`)
    .join("");
  
  // Step 3: Append to API request path
  let signString = `${path}${paramString}`;
  
  // Step 4: Append request body if it exists
  if (body) {
    const bodyString = typeof body === 'string' ? body : JSON.stringify(body);
    signString += bodyString;
  }
  
  // Step 5: Wrap with app_secret
  signString = `${app_secret}${signString}${app_secret}`;
  
  // Step 6: Create HMAC-SHA256 hash
  const hmac = crypto.createHmac("sha256", app_secret);
  hmac.update(signString);
  return hmac.digest("hex");
}

// Check if token is expired (with 5 minute buffer)
function isTokenExpired(expireTimestamp) {
  const currentTime = Math.floor(Date.now() / 1000);
  return currentTime >= (expireTimestamp - 300); // 5 minute buffer
}

// Get valid access token (refresh if needed)
async function getValidAccessToken(userId) {
  const userToken = userTokens[userId];
  
  if (!userToken) {
    throw new Error('User not authenticated with TikTok');
  }
  
  // Check if access token is expired
  if (isTokenExpired(userToken.access_token_expire_in)) {
    // If refresh token is also expired, user needs to re-authenticate
    if (isTokenExpired(userToken.refresh_token_expire_in)) {
      throw new Error('TikTok authentication expired. Please re-authenticate.');
    }
    
    // Refresh the token
    try {
      const refreshedToken = await refreshAccessToken(userToken.refresh_token);
      
      // Update user tokens in database
      userTokens[userId] = {
        ...refreshedToken,
        updated_at: new Date()
      };
      
      return refreshedToken.access_token;
    } catch (error) {
      console.error('Error refreshing token:', error);
      throw new Error('Failed to refresh TikTok token');
    }
  }
  
  // Return existing valid token
  return userToken.access_token;
}

// Get access token using auth code
async function getAccessToken(authCode) {
  try {
    const response = await axios.get(TIKTOK_TOKEN_URL, {
      params: {
        app_key: TIKTOK_APP_KEY,
        app_secret: TIKTOK_APP_SECRET,
        auth_code: authCode,
        grant_type: 'authorized_code'
      }
    });
    
    if (response.data.code !== 0) {
      throw new Error(`TikTok API error: ${response.data.message}`);
    }
    
    return response.data.data;
  } catch (error) {
    console.error('Error getting access token:', error);
    throw error;
  }
}

// Refresh access token
async function refreshAccessToken(refreshToken) {
  try {
    const response = await axios.get(TIKTOK_REFRESH_URL, {
      params: {
        app_key: TIKTOK_APP_KEY,
        app_secret: TIKTOK_APP_SECRET,
        refresh_token: refreshToken,
        grant_type: 'refresh_token'
      }
    });
    
    if (response.data.code !== 0) {
      throw new Error(`TikTok API error: ${response.data.message}`);
    }
    
    return response.data.data;
  } catch (error) {
    console.error('Error refreshing token:', error);
    throw error;
  }
}

// Add product to creator's showcase
async function addShowcaseProduct(userId, productLink) {
  try {
    const accessToken = await getValidAccessToken(userId);
    const path = '/affiliate_creator/202405/showcases/products/add';
    const timestamp = Math.floor(Date.now() / 1000).toString();
    
    const params = {
      app_key: TIKTOK_APP_KEY,
      timestamp: timestamp
    };
    
    const body = {
      add_type: "PRODUCT_LINK",
      product_link: productLink
    };
    
    const sign = generateSign(path, params, TIKTOK_APP_SECRET, body);
    
    const response = await axios({
      method: 'POST',
      url: `${TIKTOK_API_BASE}${path}`,
      params: {
        ...params,
        sign: sign
      },
      headers: {
        'Content-Type': 'application/json',
        'x-tts-access-token': accessToken
      },
      data: body
    });
    
    return response.data;
  } catch (error) {
    console.error('Error adding showcase product:', error);
    throw error;
  }
}

// Routes

// Redirect to TikTok auth page
router.get('/auth', (req, res) => {
  const { userId } = req.query;
  
  if (!userId) {
    return res.status(400).send('User ID is required');
  }
  
  // Store userId in session or as state parameter
  const state = Buffer.from(JSON.stringify({ userId })).toString('base64');
  
  const authUrl = `${TIKTOK_AUTH_URL}?app_key=${TIKTOK_APP_KEY}&state=${state}`;
  res.redirect(authUrl);
});

// Handle TikTok auth callback
router.get('/callback', async (req, res) => {
  const { code, state, app_key } = req.query;
  
  if (!code) {
    return res.status(400).send('Authorization code not provided');
  }
  
  try {
    // Decode state to get userId
    const { userId } = JSON.parse(Buffer.from(state, 'base64').toString());
    
    // Exchange code for token
    const tokenData = await getAccessToken(code);
    
    // Store token data in database
    userTokens[userId] = {
      ...tokenData,
      created_at: new Date()
    };
    
    // Redirect to success page
    res.redirect(`/tiktok/success?userId=${userId}`);
  } catch (error) {
    console.error('TikTok callback error:', error);
    res.status(500).send(`Authentication failed: ${error.message}`);
  }
});

// Success page
router.get('/success', (req, res) => {
  const { userId } = req.query;
  res.send(`
    <h1>TikTok Authentication Successful!</h1>
    <p>Your TikTok Shop account has been connected.</p>
    <p>User ID: ${userId}</p>
    <p>You can close this window now.</p>
  `);
});

// API endpoint to add product to showcase
router.post('/api/showcase/add', async (req, res) => {
  const { userId, productLink } = req.body;
  
  if (!userId || !productLink) {
    return res.status(400).json({ error: 'User ID and product link are required' });
  }
  
  try {
    const result = await addShowcaseProduct(userId, productLink);
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

module.exports = router;