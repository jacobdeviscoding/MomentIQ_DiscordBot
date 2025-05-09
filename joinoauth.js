const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, Events } = require('discord.js');
require('dotenv').config();
const { request } = require('undici');
const express = require('express');

// Get environment variables
const clientId = process.env.CLIENT_ID;
const clientSecret = process.env.CLIENT_SECRET;
const port = process.env.PORT || 53134;

// Add GuildMembers intent to listen for member join events
const client = new Client({ 
  intents: [
    GatewayIntentBits.Guilds, 
    GatewayIntentBits.GuildMessages,
    GatewayIntentBits.GuildMembers
  ] 
});

// Setup Express server for OAuth
const app = express();

// Handle new member joins
client.on(Events.GuildMemberAdd, async (member) => {
  console.log(`New member joined: ${member.user.tag}`);
  
  // Save user to database
  const userData = {
    id: member.user.id,
    username: member.user.username,
    joinedAt: member.joinedAt,
    // Add other relevant fields
  };
  
  try {
    // Save to database (implement your database logic here)
    await saveUserToDatabase(userData);
    
    // Send DM with authentication link
    await member.send({
      content: `Welcome to BetterAlt! Please authenticate with Discord and TikTok:`,
      components: [
        new ActionRowBuilder().addComponents(
          new ButtonBuilder()
            .setLabel("Authenticate")
            .setStyle(ButtonStyle.Link)
            .setURL(`http://localhost:${port}/auth?userId=${member.user.id}`)
        )
      ]
    });
  } catch (error) {
    console.error("Error processing new member:", error);
  }
});

// OAuth routes
app.get('/auth', (req, res) => {
  const { userId } = req.query;
  // Store userId in session or as state parameter
  const state = Buffer.from(JSON.stringify({ userId })).toString('base64');
  
  res.redirect(`https://discord.com/oauth2/authorize?client_id=${clientId}&response_type=code&redirect_uri=http%3A%2F%2Flocalhost%3A${port}%2Fcallback&scope=identify&state=${state}`);
});

app.get('/callback', async (req, res) => {
  const { code, state } = req.query;
  const { userId } = JSON.parse(Buffer.from(state, 'base64').toString());
  
  if (code) {
    try {
      // Exchange code for token
      const tokenResponse = await request('https://discord.com/api/oauth2/token', {
        method: 'POST',
        body: new URLSearchParams({
          client_id: clientId,
          client_secret: clientSecret,
          code,
          grant_type: 'authorization_code',
          redirect_uri: `http://localhost:${port}/callback`,
          scope: 'identify',
        }).toString(),
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      });

      const oauthData = await tokenResponse.body.json();
      
      // Get user data
      const userResult = await request('https://discord.com/api/users/@me', {
        headers: {
          authorization: `${oauthData.token_type} ${oauthData.access_token}`,
        },
      });
      
      const userData = await userResult.body.json();
      
      // Update user in database with verified status
      await updateUserVerification(userId, userData);
      
      // Redirect to TikTok auth
      res.redirect(`/tiktok-auth?userId=${userId}`);
    } catch (error) {
      console.error("OAuth error:", error);
      res.status(500).send("Authentication failed");
    }
  } else {
    res.status(400).send("No code provided");
  }
});

// TikTok auth route (you'll need to implement TikTok's OAuth flow)
app.get('/tiktok-auth', (req, res) => {
  const { userId } = req.query;
  // Redirect to TikTok OAuth (you'll need to register a TikTok app)
  // This is a placeholder - implement actual TikTok OAuth
  res.send(`
    <h1>TikTok Authentication</h1>
    <p>User ID: ${userId}</p>
    <p>TikTok authentication would happen here.</p>
    <a href="/auth-complete?userId=${userId}">Complete Authentication</a>
  `);
});

app.get('/auth-complete', async (req, res) => {
  const { userId } = req.query;
  
  // Update user with TikTok verification
  await updateTikTokVerification(userId);
  
  res.send("Authentication complete! You can close this window.");
  
  // Notify the user via DM
  try {
    const guild = client.guilds.cache.first();
    const member = await guild.members.fetch(userId);
    await member.send("Your Discord and TikTok accounts have been verified!");
  } catch (error) {
    console.error("Error sending DM:", error);
  }
});

// Database functions (implement these with your database of choice)
async function saveUserToDatabase(userData) {
  // Implement database storage logic
  console.log("Saving user to database:", userData);
}

async function updateUserVerification(userId, userData) {
  // Update user with verified Discord status
  console.log("Updating user verification:", userId, userData);
}

async function updateTikTokVerification(userId) {
  // Update user with verified TikTok status
  console.log("Updating TikTok verification for user:", userId);
}

// Start Express server
app.listen(port, () => console.log(`Auth server running at http://localhost:${port}`));

client.once('ready', async () => {
  console.log(`Bot logged in as ${client.user.tag}`);

  const channel = await client.channels.fetch(process.env.CHANNEL_ID);

  const embed = new EmbedBuilder()
    .setTitle("🌿 BetterAlt Premium Supplements")
    .setDescription([
      "🧠 **Original Pure Shilajit** — Energy, focus, and wellness boost.",
      "💎 *Premium Quality*   •  🌿 *100% Natural*   •  ✨ *Lab Tested*",
      "",
      "📊 **Affiliate Commission:** `25%`",
    ].join('\n'))
    .setThumbnail("https://p19-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/003a084215e44d44a0e0e7b4dd11c9a0~tplv-omjb5zjo8w-resize-jpeg:300:300.jpeg")
    .setImage("https://p19-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/003a084215e44d44a0e0e7b4dd11c9a0~tplv-omjb5zjo8w-resize-jpeg:300:300.jpeg")
    .setColor(0x00b4db)
    .addFields(
      { name: "📦 Request Free Sample", value: "Get your sample [here](https://affiliate-us.tiktok.com/api/v1/share/AJ5CyVhknRXv)", inline: true },
      { name: "🛍️ TikTok Shop", value: "Visit our [store](https://vt.tiktok.com/ZTjwnbND/)", inline: true }
    )
    .setFooter({ text: "BetterAlt • Premium Health Supplements" });

  const buttons = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setLabel("📦 Get Free Sample")
      // .setCustomId("BetterAlt Premium Supplements: free sample")
      .setStyle(ButtonStyle.Link)
      .setURL("https://affiliate-us.tiktok.com/api/v1/share/AJ5CyVhknRXv"),
    new ButtonBuilder()
      .setLabel("🛍️ Shop Now")
      // .setCustomId("BetterAlt Premium Supplements: shop now")
      .setStyle(ButtonStyle.Link)
      .setURL("https://vt.tiktok.com/ZTjwnbND/")
  );

  await channel.send({
    embeds: [embed], components: [buttons]
  });

  console.log('Embed posted!');
});

client.login(process.env.DISCORD_TOKEN);
