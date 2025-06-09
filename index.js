
const {
  Client,
  GatewayIntentBits,
  EmbedBuilder,
  ActionRowBuilder,
  ButtonBuilder,
  ButtonStyle,
  Events,
  ModalBuilder,
  TextInputBuilder,
  TextInputStyle
} = require('discord.js');
require('dotenv').config();
const express = require('express');
const cors = require('cors');
const axios = require('axios');
const app = express();

// Get environment variables
const clientId = process.env.CLIENT_ID;
const clientSecret = process.env.CLIENT_SECRET;
const port = process.env.PORT || 53134;
const BACKEND_API_URL = process.env.BACKEND_API_URL;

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
// Add button interaction handler
client.on(Events.InteractionCreate, async interaction => {
  // Handle button interactions
  if (interaction.isButton()) {
    try {
      console.log(`Button clicked: ${interaction.customId} by ${interaction.user.tag}`);

      // Handle confirmation buttons (yes/no)
      if (interaction.customId.startsWith('yes_') || interaction.customId.startsWith('no_')) {
        try {
          // Extract the original customId and URL
          const isYes = interaction.customId.startsWith('yes_');
          const remainingPart = interaction.customId.substring(isYes ? 4 : 3); // Remove 'yes_' or 'no_'

          let url = null;
          let baseCustomId = remainingPart;
          if (remainingPart.includes('|url:')) {
            const parts = remainingPart.split('|url:');
            baseCustomId = parts[0];
            url = parts[1];
          }

          if (!isYes) {
            // User clicked "No" - just close the interaction
            await interaction.update({
              content: 'Action cancelled.',
              components: []
            });
            return;
          }

          // User clicked "Yes" - proceed with the action

          // Acknowledge the interaction immediately to prevent timeout
          await interaction.update({
            content: 'Processing your request...',
            components: []
          });

          try {
            console.log(`Verifying TikTok authorization for user ${interaction.user.id}`);

            const tikTokAuthResponse = await axios.get(
              `http://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
              { timeout: 3000 }
            );

            console.log('TikTok auth verification response:', tikTokAuthResponse.data);

            // If the API returns a URL, the user needs to authenticate
            if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
              // Send the auth URL to the user
              const authUrl = tikTokAuthResponse.data.data;

              // Create button for TikTok auth
              const authRow = new ActionRowBuilder().addComponents(
                new ButtonBuilder()
                  .setLabel("Authenticate with TikTok")
                  .setStyle(ButtonStyle.Link)
                  .setURL(authUrl)
              );

              await interaction.editReply({
                content: "You need to authenticate with TikTok before proceeding:",
                components: [authRow]
              });
              return;
            }

            // User is authenticated with TikTok, proceed with adding to showcase
            if (url) {
              try {
                console.log(`Adding product to showcase for user ${interaction.user.id}, product URL: ${url}`);
                
                // Call the API to add product to showcase
                const showcaseResponse = await axios.post(
                  `http://api.bemomentiq.com/v1/tiktok/creator/add-to-showcase/`,
                  {
                    add_type: "PRODUCT_ID",
                    product_ids: [url],
                    discord_id: interaction.user.id
                  },
                  { 
                    headers: { 'Content-Type': 'application/json' },
                    timeout: 5000 
                  }
                );
                
                console.log('Add to showcase response:', showcaseResponse.data);
                
                // Check if the request was successful
                if (showcaseResponse.data.success) {
                  await interaction.editReply({
                    content: `✅ Product successfully added to your TikTok showcase!`,
                    components: []
                  });
                } else {
                  await interaction.editReply({
                    content: `❌ Failed to add product to showcase: ${showcaseResponse.data.message || 'Unknown error'}`,
                    components: []
                  });
                }
              } catch (showcaseError) {
                console.error('Error adding to showcase:', showcaseError);
                await interaction.editReply({
                  content: `❌ Failed to add product to showcase. Please try again later.`,
                  components: []
                });
              }
            } else {
              // No URL, just acknowledge the interaction
              await interaction.editReply({
                content: `Thanks for confirming!`,
                components: []
              });
            }
          } catch (error) {
            console.error('Error processing confirmation:', error);
            await interaction.editReply({
              content: 'There was an error processing your request.',
              components: []
            });
          }
        } catch (error) {
          console.error('Error handling confirmation button:', error);

          // Try to respond to the user if possible
          if (!interaction.replied && !interaction.deferred) {
            await interaction.reply({
              content: 'There was an error processing your request.',
              ephemeral: true
            });
          } else {
            await interaction.editReply({
              content: 'There was an error processing your request.',
              components: []
            });
          }
        }
        return; // Important: return here to prevent the code below from executing
      }

      // Handle regular buttons (not confirmation buttons)
      if (interaction.isButton() && !interaction.customId.startsWith('yes_') && !interaction.customId.startsWith('no_')) {
        try {
          // Extract URL and base customId
          let url = null;
          let baseCustomId = interaction.customId;
          
          if (interaction.customId.includes('|url:')) {
            const parts = interaction.customId.split('|url:');
            baseCustomId = parts[0];
            url = parts[1];
          }
          
          // Log the interaction
          console.log(`User ${interaction.user.id} clicked button ${baseCustomId}`);
          
          // First, defer the reply to prevent timeout
          await interaction.deferReply({ ephemeral: true });
          
          console.log(`Verifying TikTok authorization for user ${interaction.user.tag}`);
          
          const tikTokAuthResponse = await axios.get(
            `http://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
            { timeout: 3000 }
          );
          
          console.log('TikTok auth verification response:', tikTokAuthResponse.data);
          
          // If the API returns a URL, the user needs to authenticate
          if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
            // Send the auth URL to the user
            const authUrl = tikTokAuthResponse.data.data;
            
            // Create button for TikTok auth
            const authRow = new ActionRowBuilder().addComponents(
              new ButtonBuilder()
                .setLabel("Authenticate with TikTok")
                .setStyle(ButtonStyle.Link)
                .setURL(authUrl)
            );
            
            await interaction.editReply({
              content: "We weren't able to verify your TikTok authorization.\nPlease complete the verification using this link:",
              components: [authRow]
            });
            return;
          }
          
          // Create the confirmation message
          const confirmRow = new ActionRowBuilder().addComponents(
            new ButtonBuilder()
              .setCustomId(`yes_${baseCustomId}${url ? `|url:${url}` : ''}`)
              .setLabel('Yes')
              .setStyle(ButtonStyle.Success),
            new ButtonBuilder()
              .setCustomId(`no_${baseCustomId}`)
              .setLabel('No')
              .setStyle(ButtonStyle.Danger)
          );
          
          // Show the confirmation message
          await interaction.editReply({
            content: url 
              ? `Are you sure you want to add to your showcase and request sample?` 
              : `Are you sure you want to proceed with ${baseCustomId}?`,
            components: [confirmRow]
          });
        } catch (error) {
          console.error('Error handling button interaction:', error);
          
          // Try to respond to the user if possible
          if (!interaction.replied && !interaction.deferred) {
            await interaction.reply({ 
              content: 'There was an error processing your request.', 
              ephemeral: true 
            });
          } else if (interaction.deferred) {
            await interaction.editReply({
              content: 'There was an error processing your request.'
            });
          }
        }
      }
    } catch (error) {
      console.error('Error handling button interaction:', error);

      // Try to respond to the user if possible
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({
          content: 'There was an error processing your request.',
          ephemeral: true
        });
      }
    }
  }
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
      buttons,
      products // Add products parameter
    } = req.body;

    // Log the request for debugging
    console.log('Received create-embed request:');
    console.log('- Buttons:', buttons);
    console.log('- Products:', products); // Add this to debug products

    // Validate required fields
    if (!channelId) {
      return res.status(400).json({ error: 'Channel ID is required' });
    }
    if (!title) {
      return res.status(400).json({ error: 'Title is required' });
    }
    if (!description) {
      return res.status(400).json({ error: 'Description is required' });
    }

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
      buttons,
      products // Pass products to the function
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
  buttons = [],
  products = []
) {
  try {
    // Log the channel ID for debugging
    console.log(`Attempting to fetch channel with ID: ${channelId}`);
    console.log(`Products received:`, products); // Debug products

    // Check if the channel ID is valid
    if (!channelId || typeof channelId !== 'string' && typeof channelId !== 'number') {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }

    const channel = await client.channels.fetch(channelId);

    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }

    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

    // Create the main embed
    const mainEmbed = new EmbedBuilder()
      .setTitle(title)
      .setDescription(description)
      .setColor(color || 0x00b4db);

    if (imageUrl) mainEmbed.setImage(imageUrl);
    if (thumbnailUrl) mainEmbed.setThumbnail(thumbnailUrl);

    // Add regular fields if provided
    if (fields && fields.length > 0) {
      fields.forEach(field => {
        if (field.name && field.value) {
          mainEmbed.addFields({
            name: field.name,
            value: field.value,
            inline: field.inline || false
          });
        }
      });
    }

    // Create product embeds if provided
    const productEmbeds = [];
    if (products && products.length > 0) {
      console.log(`Creating ${products.length} product embeds`); // Debug

      products.forEach((product, index) => {
        console.log(`Processing product ${index + 1}:`, product); // Debug

        if (product.name && product.description && product.imageUrl) {
          const productEmbed = new EmbedBuilder()
            .setTitle(product.name)
            .setDescription(product.description)
            .setThumbnail(product.imageUrl) // Changed from setImage to setThumbnail
            .setColor(color || 0x00b4db);

          productEmbeds.push(productEmbed);
          console.log(`Added product embed for ${product.name}`); // Debug
        } else {
          console.warn(`Product ${index + 1} is missing required fields`); // Debug
        }
      });
    } else {
      console.log('No products provided or products array is empty'); // Debug
    }

    // Create buttons if provided
    const actionRow = new ActionRowBuilder();
    if (buttons && buttons.length > 0) {
      buttons.forEach(button => {
        if (!button.label) {
          console.warn('Button missing label, skipping');
          return;
        }

        // Get the buttonId
        let customId = button.buttonId || button.customId;
        if (!customId) {
          console.warn('Button missing customId/buttonId, generating random ID');
          customId = `btn_${Math.random().toString(36).substring(2, 10)}`;
        }

        // Store URL in the customId if it exists
        if (button.url) {
          customId = `${customId}|url:${button.url}`;
        }

        // Map string style names to ButtonStyle enum
        let buttonStyle = ButtonStyle.Primary; // Default to Primary
        if (button.style) {
          if (typeof button.style === 'string') {
            switch (button.style.toUpperCase()) {
              case 'SECONDARY': buttonStyle = ButtonStyle.Secondary; break;
              case 'SUCCESS': buttonStyle = ButtonStyle.Success; break;
              case 'DANGER': buttonStyle = ButtonStyle.Danger; break;
              default: buttonStyle = ButtonStyle.Primary;
            }
          } else if (typeof button.style === 'number') {
            buttonStyle = button.style;
          }
        }

        // Create the button - always use Primary/Secondary/etc, never Link
        const discordButton = new ButtonBuilder()
          .setLabel(button.label)
          .setStyle(buttonStyle)
          .setCustomId(customId);

        // Add emoji if provided
        if (button.emoji) {
          discordButton.setEmoji(button.emoji);
        }

        actionRow.addComponents(discordButton);
      });
    }

    let message;

    // Combine all embeds
    const allEmbeds = [mainEmbed, ...productEmbeds];
    console.log(`Sending ${allEmbeds.length} embeds in total`); // Debug

    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: title,
        message: {
          content: description.substring(0, 100) + "...",
          embeds: allEmbeds,
          components: actionRow.components.length > 0 ? [actionRow] : []
        },
        reason: "Created via admin API"
      });

      console.log(`Created forum thread: ${thread.name} (${thread.id})`);
      message = await thread.fetchStarterMessage();
    } else if (channel.isTextBased()) {
      // For regular text channels
      const messageOptions = {
        embeds: allEmbeds
      };

      // Only add components if we have any
      if (actionRow.components.length > 0) {
        messageOptions.components = [actionRow];
      }

      console.log('Sending message with options:', JSON.stringify(messageOptions, null, 2).substring(0, 500) + '...'); // Debug
      message = await channel.send(messageOptions);
      console.log('Message sent successfully with ID:', message.id); // Debug
    } else {
      throw new Error(`Channel with ID ${channelId} cannot receive messages`);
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
