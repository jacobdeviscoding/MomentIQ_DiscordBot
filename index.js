const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle } = require('discord.js');
require('dotenv').config();
const express = require('express');
const cors = require('cors');

// Get environment variables
const clientId = process.env.CLIENT_ID;
const clientSecret = process.env.CLIENT_SECRET;
const port = process.env.PORT || 53134;

// Create Discord client with necessary intents
const client = new Client({ 
  intents: [
    GatewayIntentBits.Guilds, 
    GatewayIntentBits.GuildMessages
  ] 
});

// Initialize Discord client if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  // Discord bot login for local development
  client.once('ready', () => {
    console.log(`Bot logged in as ${client.user.tag}`);
  });
  
  client.login(process.env.DISCORD_TOKEN);
}

// Setup Express server for admin website API
const app = express();
app.use(express.json());
app.use(cors()); // Enable CORS for your Vercel frontend

// Function to ensure Discord client is logged in
async function ensureClientLoggedIn() {
  if (!client.isReady()) {
    // Only attempt login if not already logged in
    await client.login(process.env.DISCORD_TOKEN);
    console.log(`Bot logged in as ${client.user.tag}`);
  }
  return client;
}

// API endpoint for admin to create embeds
app.post('/api/create-embed', async (req, res) => {
  try {
    const { 
      channelId, 
      title, 
      description, 
      imageUrl, 
      thumbnailUrl,
      color,
      fields,
      buttons
    } = req.body;
    
    // Validate admin authentication (implement proper auth)
    // This is a placeholder - implement actual auth
    if (!req.headers.authorization) {
      return res.status(401).json({ error: 'Unauthorized' });
    }
    
    // Ensure client is logged in (important for serverless)
    await ensureClientLoggedIn();
    
    // Create and send embed to Discord
    const embed = await createAndSendEmbed(
      channelId, 
      title, 
      description, 
      imageUrl,
      thumbnailUrl,
      color,
      fields,
      buttons
    );
    
    res.status(200).json({ success: true, embedId: embed.id });
  } catch (error) {
    console.error('Error creating embed:', error);
    res.status(500).json({ error: 'Failed to create embed: ' + error.message });
  }
});

// Function to create and send embed to Discord
async function createAndSendEmbed(
  channelId, 
  title, 
  description, 
  imageUrl,
  thumbnailUrl,
  color = 0x00b4db,
  fields = [],
  buttons = []
) {
  try {
    // Log the channel ID for debugging
    console.log(`Attempting to fetch channel with ID: ${channelId}`);
    
    // Check if the channel ID is valid
    if (!channelId || typeof channelId !== 'string' && typeof channelId !== 'number') {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }
    
    const channel = await client.channels.fetch(channelId);
    
    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }
    
    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);
    
    // Create the embed
    const embed = new EmbedBuilder()
      .setTitle(title)
      .setDescription(description)
      .setColor(color);
      
    if (imageUrl) embed.setImage(imageUrl);
    if (thumbnailUrl) embed.setThumbnail(thumbnailUrl);
    
    // Add fields if provided
    if (fields && fields.length > 0) {
      fields.forEach(field => {
        embed.addFields({ 
          name: field.name, 
          value: field.value, 
          inline: field.inline || false 
        });
      });
    }
    
    // Create buttons if provided
    const actionRow = new ActionRowBuilder();
    if (buttons && buttons.length > 0) {
      buttons.forEach(button => {
        actionRow.addComponents(
          new ButtonBuilder()
            .setLabel(button.label)
            .setStyle(ButtonStyle.Link)
            .setURL(button.url)
        );
      });
    }
    
    let message;
    
    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: title, // Use the embed title as the thread name
        message: {
          content: description.substring(0, 100) + "...", // Short preview of description
          embeds: [embed],
          components: buttons.length > 0 ? [actionRow] : []
        },
        reason: "Created via admin API"
      });
      
      console.log(`Created forum thread: ${thread.name} (${thread.id})`);
      message = await thread.fetchStarterMessage();
    } else if (channel.isTextBased()) {
      // For regular text channels
      message = await channel.send({
        embeds: [embed],
        components: buttons.length > 0 ? [actionRow] : []
      });
    } else {
      throw new Error(`Channel with ID ${channelId} cannot receive messages (not a text channel or forum)`);
    }
    
    return message;
  } catch (error) {
    console.error('Error sending embed:', error);
    throw error;
  }
}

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
