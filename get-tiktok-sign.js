const crypto = require("crypto");

// Function to generate TikTok Shop API signature
function generateSign(path, params, app_secret, body = null) {
  // Step 1: Extract and sort query parameters (excluding sign and access_token)
  const excludeKeys = ["access_token", "sign"];
  const sortedParams = Object.keys(params)
    .filter((key) => !excludeKeys.includes(key))
    .sort()
    .map((key) => ({ key, value: params[key] }));

  // Step 2: Concatenate parameters as {key}{value}
  const paramString = sortedParams
    .map(({ key, value }) => `${key}${value}`)
    .join("");

  // Step 3: Append to API request path
  let signString = `${path}${paramString}`;

  // Step 4: Append request body if it exists
  if (body) {
    const bodyString = typeof body === "string" ? body : JSON.stringify(body);
    signString += bodyString;
  }

  // Step 5: Wrap with app_secret
  signString = `${app_secret}${signString}${app_secret}`;

  // Step 6: Create HMAC-SHA256 hash
  const hmac = crypto.createHmac("sha256", app_secret);
  hmac.update(signString);
  return hmac.digest("hex");
}

// Your values
const app_key = process.env.TIKTOK_APP_KEY;
const app_secret = process.env.TIKTOK_APP_SECRET;
const timestamp = "1623812664";
const path = "/authorization/202405/shops";

// Parameters for the request
const params = {
  app_key: app_key,
  timestamp: timestamp,
};

// Generate the sign
const sign = generateSign(path, params, app_secret);
console.log("Generated sign:", sign);

// Complete URL with sign
console.log(
  `https://open-api.tiktokglobalshop.com${path}?app_key=${app_key}&sign=${sign}&timestamp=${timestamp}`
);

// Complete curl command
console.log(`curl -X GET 'https://open-api.tiktokglobalshop.com${path}?app_key=${app_key}&sign=${sign}&timestamp=${timestamp}' \\
-H 'x-tts-access-token: TTP_pwSm2AAAAABmmtFz1xlyKMnwg74T2GJ5s0uQbS8jPjb_GkdFVCxPqzQXSyuyfXdQa0AqyDsea2tYFNVf4XeqgZHFfPyv0Vs659QqyLYfsGzanZ5XZAin3_ZkcIxxS0_In6u6XDeU96k' \\
-H 'content-type: application/json'`);
