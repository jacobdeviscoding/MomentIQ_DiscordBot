
const {
  Client,
  GatewayIntentBits,
  ActionRowBuilder,
  ButtonBuilder,
  ButtonStyle,
  Events
} = require('discord.js');
require('dotenv').config();
const express = require('express');
const cors = require('cors');
const axios = require('axios');
const https = require('https');
const app = express();

// Create HTTPS agent that ignores SSL certificate errors (for development/testing)
const httpsAgent = new https.Agent({
  rejectUnauthorized: false
});

// Configure axios defaults to handle SSL certificate issues
axios.defaults.httpsAgent = httpsAgent;

// Get environment variables
const port = process.env.PORT || 53134;
const FORUM_CHANNEL_ID = process.env.FORUM_CHANNEL_ID;
const Notification_Channel_ID = '1430793289535066152';

// Create Discord client with necessary intents
const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildMessages
  ]
});
app.use(cors({
  origin: ['https://momentiq-admin.vercel.app', 'http://localhost:5173'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization'],
}));
// Add button interaction handler - only for auth button
client.on(Events.InteractionCreate, async interaction => {
  // Handle button interactions
  if (interaction.isButton()) {
    try {
      console.log(`Button clicked: ${interaction.customId} by ${interaction.user.tag}`);

      // Handle auth button from auth embed
      if (interaction.customId === 'auth_button') {
        try {
          console.log(`Auth button clicked by user: ${interaction.user.id} (${interaction.user.tag})`);

          // Defer the reply to prevent timeout
          await interaction.deferReply({ ephemeral: true });

          // Get the auth URL from the API
          const authUrl = `https://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`;
          console.log(`Calling auth API: ${authUrl}`);

          const tikTokAuthResponse = await axios.get(authUrl, { timeout: 10000 });

          console.log('TikTok auth verification response:', tikTokAuthResponse.data);

          // If the API returns a URL, the user needs to authenticate
          if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
            // Send the auth URL to the user
            const tiktokAuthUrl = tikTokAuthResponse.data.data;

            // Create button for TikTok auth
            const authRow = new ActionRowBuilder().addComponents(
              new ButtonBuilder()
                .setLabel("🔐 Authenticate with TikTok")
                .setStyle(ButtonStyle.Link)
                .setURL(tiktokAuthUrl)
            );

            await interaction.editReply({
              content: "Click the button below to authenticate with TikTok:",
              components: [authRow]
            });
            return;
          } else {
            // User is already authenticated
            await interaction.editReply({
              content: "✅ You're already authenticated with TikTok! You can now use all features."
            });
            return;
          }
        } catch (error) {
          console.error('Error handling auth button:', error);
          console.error('Error code:', error.code);
          console.error('Error message:', error.message);
          if (error.response) {
            console.error('Response status:', error.response.status);
            console.error('Response data:', error.response.data);
          }

          // Build appropriate error message
          let errorMessage = 'There was an error processing your request.';

          if (error.code === 'ECONNREFUSED') {
            errorMessage = '❌ Cannot connect to authentication server. The server may be down or unreachable. Please try again later.';
          } else if (error.message?.includes('certificate has expired') || error.code === 'CERT_HAS_EXPIRED') {
            errorMessage = '🔒 SSL certificate error occurred. Please contact support if this issue persists.';
          } else if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
            errorMessage = '⏱️ Request timed out. Please try again in a moment.';
          } else if (error.code === 'ENOTFOUND') {
            errorMessage = '❌ Cannot resolve authentication server address. Please check your internet connection.';
          }

          try {
            if (!interaction.replied && !interaction.deferred) {
              await interaction.reply({
                content: errorMessage,
                ephemeral: true
              });
            } else if (interaction.deferred) {
              await interaction.editReply({
                content: errorMessage
              });
            }
          } catch (replyError) {
            console.error('Error sending error reply:', replyError);
          }
        }
        return;
      }
    } catch (error) {
      console.error('Error handling button interaction:', error);

      // Build appropriate error message
      let errorMessage = 'There was an error processing your request.';
      if (error.message?.includes('certificate has expired') || error.code === 'CERT_HAS_EXPIRED') {
        errorMessage = '🔒 SSL certificate error occurred. Please contact support if this issue persists.';
      } else if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        errorMessage = '⏱️ Request timed out. Please try again in a moment.';
      }

      // Try to respond to the user if possible
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({
          content: errorMessage,
          ephemeral: true
        });
      }
    }
  }
});

// Initialize Discord client if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  // Discord bot login for local development
  client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);

    // Post auth embed to forum channel on startup
    if (FORUM_CHANNEL_ID) {
      try {
        console.log(`Posting auth embed to forum channel: ${FORUM_CHANNEL_ID}`);
        const defaultDescription = `🎯 Boost Your Commissions Automatically with Our Smart Workflow!

Hey creators! 👋
We've built a system that helps you maximize your TikTok Shop earnings effortlessly.
Once you authorize, our automation handles everything for you:

✨ Daily Sync: We track all your sample applications automatically.
🔍 Smart Matching: Finds products from ongoing campaigns that match your samples.
💰 Higher Commissions: Detects better commission offers and updates your showcase.
⚡ Instant Updates: Get notified whenever a product is replaced with a higher-earning one. You can check the update in <#${Notification_Channel_ID}> every day!
📈 More Revenue, Less Effort: You focus on creating, we handle the optimization.

Click below to get started 👇`;

        await createAndSendAuthEmbed(FORUM_CHANNEL_ID, defaultDescription);
        console.log('✅ Auth embed posted successfully to forum channel');
      } catch (error) {
        console.error('❌ Error posting auth embed to forum channel:', error);
      }
    }
  });

  client.login(process.env.DISCORD_TOKEN);
}

// Setup Express server for admin website API
app.use(express.json());

// Function to ensure Discord client is logged in
async function ensureClientLoggedIn() {
  if (!client.isReady()) {
    // Only attempt login if not already logged in
    await client.login(process.env.DISCORD_TOKEN);
    console.log(`Bot logged in as ${client.user.tag}`);
  }
  return client;
}



// API endpoint to post authorization embed to a channel
// app.post('/api/post-auth-embed', async (req, res) => {
//   try {
//     const {
//       channelId,
//       description
//     } = req.body;

//     // Validate required fields
//     if (!channelId) {
//       return res.status(400).json({ error: 'Channel ID is required' });
//     }

//     // Use default description if not provided
//     const embedDescription = description || `🎯 Boost Your Commissions Automatically with Our Smart Workflow!

// Hey creators! 👋
// We've built a system that helps you maximize your TikTok Shop earnings effortlessly.
// Once you authorize, our automation handles everything for you:

// ✨ Daily Sync: We track all your sample applications automatically.
// 🔍 Smart Matching: Finds products from ongoing campaigns that match your samples.
// 💰 Higher Commissions: Detects better commission offers and updates your showcase.
// ⚡ Instant Updates: Get notified in the channel whenever a product is replaced with a higher-earning one. You can check the update in <#${channelId}> every day!
// 📈 More Revenue, Less Effort: You focus on creating, we handle the optimization.

// Click below to get started 👇`;

//     // Validate admin authentication (implement proper auth)
//     if (!req.headers.authorization) {
//       return res.status(401).json({ error: 'Unauthorized' });
//     }

//     // Ensure client is logged in (important for serverless)
//     await ensureClientLoggedIn();

//     // Create and send auth embed to Discord
//     const message = await createAndSendAuthEmbed(channelId, embedDescription);

//     res.status(200).json({ success: true, messageId: message.id });
//   } catch (error) {
//     console.error('Error posting auth embed:', error);
//     res.status(500).json({ error: 'Failed to post auth embed: ' + error.message });
//   }
// });

// Function to create and send auth message to Discord
// async function createAndSendAuthEmbed(channelId, description) {
//   try {
//     console.log(`Attempting to fetch channel with ID: ${channelId}`);

//     // Check if the channel ID is valid
//     if (!channelId || (typeof channelId !== 'string' && typeof channelId !== 'number')) {
//       throw new Error(`Invalid channel ID format: ${channelId}`);
//     }

//     const channel = await client.channels.fetch(channelId);

//     if (!channel) {
//       throw new Error(`Channel not found with ID: ${channelId}`);
//     }

//     console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

//     // Check bot permissions in the channel
//     if (channel.isTextBased()) {
//       const botMember = await channel.guild.members.fetch(client.user.id);
//       const permissions = channel.permissionsFor(botMember);
//       console.log('Bot permissions in channel:', {
//         sendMessages: permissions.has('SendMessages'),
//         embedLinks: permissions.has('EmbedLinks'),
//         useExternalEmojis: permissions.has('UseExternalEmojis'),
//         createPublicThreads: permissions.has('CreatePublicThreads'),
//         createPrivateThreads: permissions.has('CreatePrivateThreads'),
//         sendMessagesInThreads: permissions.has('SendMessagesInThreads')
//       });
//     }

//     // Create auth button
//     const authButton = new ButtonBuilder()
//       .setCustomId('auth_button')
//       .setLabel('🔐 Authorize with TikTok')
//       .setStyle(ButtonStyle.Primary);

//     const authRow = new ActionRowBuilder().addComponents(authButton);

//     let message;

//     // Check if it's a forum channel
//     if (channel.type === 15) { // 15 is the channel type for forum channels
//       // For forum channels, create a thread
//       const thread = await channel.threads.create({
//         name: 'TikTok Authorization',
//         message: {
//           content: description,
//           components: [authRow]
//         },
//         reason: "Created via admin API"
//       });

//       console.log(`Created forum thread: ${thread.name} (${thread.id})`);
//       message = await thread.fetchStarterMessage();
//     } else if (channel.isTextBased()) {
//       // For regular text channels
//       message = await channel.send({
//         content: description,
//         components: [authRow]
//       });
//       console.log('Auth message sent successfully with ID:', message.id);
//     } else {
//       throw new Error(`Channel with ID ${channelId} cannot receive messages`);
//     }

//     return message;
//   } catch (error) {
//     console.error('Error sending auth message:', error);
//     throw error;
//   }
// }

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.status(200).json({ status: 'ok' });
});

// Start Express server if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  app.listen(port, () => console.log(`Admin API running at http://localhost:${port}`));
}

// Export the Express app for Vercel
module.exports = app;
