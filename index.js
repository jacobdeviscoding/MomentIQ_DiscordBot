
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
const https = require('https');
const app = express();

// Create HTTPS agent that ignores SSL certificate errors (for development/testing)
const httpsAgent = new https.Agent({
  rejectUnauthorized: false
});

// Configure axios defaults to handle SSL certificate issues
axios.defaults.httpsAgent = httpsAgent;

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

      // Handle product button interactions FIRST (for modal display)
      // Check if it's a product button (either product_X format or custom affiliateLink)
      const productData = global.lastProductData || [];
      let product = null;
      let productIndex = -1;

      // First try to find by combined affiliateLink_productId_gmv_approvalRate
      if (productData.length > 0) {
        productIndex = productData.findIndex(p => {
          // Check if customId starts with the product's affiliateLink_productId
          if (p.affiliateLink && p.productId) {
            const baseId = `${p.affiliateLink}_${p.productId}`;
            return interaction.customId.startsWith(baseId);
          }
          return p.affiliateLink === interaction.customId;
        });
        if (productIndex !== -1) {
          product = productData[productIndex];
        }
      }

      // If not found by affiliateLink, try the old product_X format
      if (!product && interaction.customId.startsWith('product_')) {
        productIndex = parseInt(interaction.customId.split('_')[1]) - 1;
        if (productData[productIndex]) {
          product = productData[productIndex];
        }
      }

      // If we found a product, show the modal
      if (product) {
        console.log(`Product button clicked: ${interaction.customId} by ${interaction.user.tag}`);
        console.log(`Found product at index ${productIndex}:`, product);

        // Create a modal with product details (like thread.js)
        const modal = new ModalBuilder()
          .setCustomId(`product_modal_${productIndex + 1}`)
          .setTitle(`${product.name || 'Product'}${product.price ? ` - ${product.price}` : ''}`);

        // Add product information to modal - showing all details
        const descriptionInput = new TextInputBuilder()
          .setCustomId('description')
          .setLabel('Product Description')
          .setStyle(TextInputStyle.Paragraph)
          .setValue(product.description || 'No description available')
          .setRequired(false);

        const priceInput = new TextInputBuilder()
          .setCustomId('price')
          .setLabel('Price & Commission')
          .setStyle(TextInputStyle.Short)
          .setValue(`Price: ${product.price || 'TBD'} | Commission: ${product.commission || 'TBD'}`)
          .setRequired(false);

        const statsInput = new TextInputBuilder()
          .setCustomId('stats')
          .setLabel('Product Stats')
          .setStyle(TextInputStyle.Short)
          .setValue(`Rating: ⭐${product.rating || 'N/A'} | Sold: ${product.sold || '0'}+ units`)
          .setRequired(false);

        // Add inputs to modal
        modal.addComponents(
          new ActionRowBuilder().addComponents(descriptionInput),
          new ActionRowBuilder().addComponents(priceInput),
          new ActionRowBuilder().addComponents(statsInput)
        );

        // Show the modal
        await interaction.showModal(modal);
        return; // Important: return here to prevent other handlers from running
      }

      // Handle sample request buttons
      if (interaction.customId.startsWith('request_sample_')) {
        const parts = interaction.customId.split('_');
        const productIndex = parseInt(parts[2]);
        const expectedUserId = parts[3]; // User ID from custom ID
        const affiliateLink = parts[4]; // Affiliate Link from custom ID
        const productId = parts[5]; // Product ID from custom ID
        const actualUserId = interaction.user.id; // User ID from interaction
        const productData = global.lastProductData || [];
        const product = productData[productIndex];

        console.log(`🎯 Sample request button clicked by user: ${interaction.user.id} (${interaction.user.tag})`);
        console.log(`📦 Product: ${product?.name || 'Unknown'} (Index: ${productIndex})`);
        console.log(`🔐 Expected User ID: ${expectedUserId}, Actual User ID: ${actualUserId}`);
        console.log(`⏰ Timestamp: ${new Date().toISOString()}`);

        // Verify user ID matches (security check)
        if (expectedUserId !== actualUserId) {
          console.error(`❌ Security error: User ID mismatch! Expected: ${expectedUserId}, Actual: ${actualUserId}`);
          await interaction.reply({
            content: 'Security error: User mismatch detected. Please try again.',
            ephemeral: true
          });
          return;
        }

        if (!product) {
          await interaction.reply({
            content: 'Product information not found.',
            ephemeral: true
          });
          return;
        }

        // First, acknowledge the interaction to prevent timeout
        await interaction.deferUpdate();

        try {
          console.log(`🔐 Processing sample request for verified user ${interaction.user.id}, product: ${product.name}`);

          // Use productId if available, otherwise use product name
          const productId = product.productId || product.name;

          // Call API to process the sample request (user is already verified from modal submission)
          const showcaseResponse = await axios.post(
            `https://api.bemomentiq.com/v1/tiktok/creator/add-to-showcase/`,
            {
              add_type: "PRODUCT_ID",
              product_ids: [productId],
              discord_id: interaction.user.id
            },
            {
              headers: { 'Content-Type': 'application/json' },
              timeout: 5000
            }
          );

          console.log('✅ Sample request API response:', showcaseResponse.data);

          // Check if the request was successful
          if (showcaseResponse.data.success) {
            console.log(`✅ Sample request successful for user ${interaction.user.id}, product: ${product.name}`);
            await interaction.editReply({
              content: `✅ Your sample request for **${product.name}** has been submitted! We'll process your request and contact you soon.`,
              components: []
            });
          } else {
            console.log(`❌ Sample request failed for user ${interaction.user.id}: ${showcaseResponse.data.message || 'Unknown error'}`);
            await interaction.editReply({
              content: `❌ Failed to process sample request: ${showcaseResponse.data.message || 'Unknown error'}`,
              components: []
            });
          }
        } catch (requestError) {
          console.error(`❌ Error processing sample request for user ${interaction.user.id}:`, requestError);
          await interaction.editReply({
            content: `❌ Failed to process your sample request. Please try again later.`,
            components: []
          });
        }
        return; // Important: return here
      }

      // Handle cancel request button
      if (interaction.customId === 'cancel_request') {
        await interaction.update({
          content: 'Request cancelled.',
          components: [],
          ephemeral: true
        });
        return;
      }

      // Handle TikTok Unauthorize button
      if (interaction.customId === 'tiktok_unauthorize') {
        try {
          await interaction.deferReply({ ephemeral: true });

          const discordId = interaction.user.id;
          console.log(`🔓 Unauthorize button clicked by user ${interaction.user.tag} (${discordId})`);

          // Call the unauthorize API
          const unauthorizeResponse = await axios.delete(
            `https://api.bemomentiq.com/v1/tiktok/auth/unauthorize/?discord_id=${discordId}`,
            { timeout: 10000 }
          );

          console.log('Unauthorize response:', unauthorizeResponse.data);

          if (unauthorizeResponse.data.success) {
            const authLink = unauthorizeResponse.data.data;
            const message = unauthorizeResponse.data.message;

            // Create button for re-authorization
            const authRow = new ActionRowBuilder().addComponents(
              new ButtonBuilder()
                .setLabel("🔗 Un-authorize with TikTok")
                .setStyle(ButtonStyle.Link)
                .setURL(authLink)
            );

            await interaction.editReply({
              content: `✅ ${message}\n\nClick the button below to unauthorize:`,
              components: [authRow]
            });
          } else {
            await interaction.editReply({
              content: `❌ Failed to unauthorize: ${unauthorizeResponse.data.message || 'Unknown error'}`,
              components: []
            });
          }
        } catch (error) {
          console.error('Error handling unauthorize button:', error);

          let errorMessage = '❌ Failed to process unauthorize request.';
          if (error.response) {
            errorMessage += `\nError: ${error.response.data?.message || error.response.statusText}`;
          } else if (error.message) {
            errorMessage += `\nError: ${error.message}`;
          }

          if (!interaction.replied && !interaction.deferred) {
            await interaction.reply({ content: errorMessage, ephemeral: true });
          } else {
            await interaction.editReply({ content: errorMessage, components: [] });
          }
        }
        return;
      }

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
              `https://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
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

                // Parse the combined buttonId (affiliateLink_productId_gmv_approvalRate)
                const parts = baseCustomId.split('_');
                const affiliateLink = parts[0];
                const productId = parts[1];
                const gmvValue = parts[2] || "0";
                const approvalRate = parts[3] || "0";

                console.log('🔍 Debug - Parsed from customId:', { affiliateLink, productId, gmvValue, approvalRate });

                console.log(`Extracted data - Affiliate Link: ${affiliateLink}, Product ID: ${productId}, GMV: ${gmvValue}, Approval Rate: ${approvalRate}`);

                // Call the API using explicit axios configuration to force POST
                const showcaseResponse = await axios({
                  method: 'POST',
                  url: `https://api.bemomentiq.com/v1/tiktok/creator/add-to-showcase/`,
                  data: {
                    brand_stats: {
                      last_30d_gmv: gmvValue
                    },
                    discord_id: interaction.user.id,
                    products: [
                      {
                        link: `https://affiliate-us.tiktok.com/api/v1/share/${affiliateLink}`,
                        id: productId,
                        commission_rate: approvalRate
                      }
                    ]
                  },
                  headers: {
                    'Content-Type': 'application/json'
                  },
                  timeout: 30000 // Increased timeout to 30 seconds
                });
                
                console.log('Add to showcase response:', showcaseResponse.status, showcaseResponse.data);

                // Check if the request was successful (same logic as sample request)
                if (showcaseResponse.data.success) {
                  console.log(`✅ Product successfully added to showcase for user ${interaction.user.id}`);
                  await interaction.editReply({
                    content: `✅ Product successfully added to your TikTok showcase!`,
                    components: []
                  });
                } else {
                  console.log(`❌ Failed to add product to showcase for user ${interaction.user.id}: ${showcaseResponse.data.message || 'Unknown error'}`);
                  await interaction.editReply({
                    content: `❌ Failed to add product to showcase: ${showcaseResponse.data.message || 'Unknown error'}`,
                    components: []
                  });
                }
              } catch (showcaseError) {
                console.error('Error adding to showcase:', showcaseError);

                // Build detailed error message with status code and details
                let errorMessage = '❌ Failed to add product to showcase.\n';

                // Check if it's a timeout error
                if (showcaseError.code === 'ECONNABORTED' || showcaseError.message?.includes('timeout')) {
                  errorMessage = '⏱️ Request timed out while adding product to showcase. The server is taking longer than expected to respond. Please try again in a moment.';
                } else if (showcaseError.message?.includes('certificate has expired') || showcaseError.code === 'CERT_HAS_EXPIRED') {
                  errorMessage = '🔒 SSL certificate error occurred. Please contact support if this issue persists.';
                } else if (showcaseError.response) {
                  const status = showcaseError.response.status;
                  const statusText = showcaseError.response.statusText;
                  const errorData = showcaseError.response.data;

                  errorMessage += `Status: ${status} ${statusText}\n`;

                  if (errorData) {
                    if (typeof errorData === 'string') {
                      errorMessage += `Error: ${errorData}`;
                    } else if (errorData.detail) {
                      errorMessage += `Error: ${errorData.detail}`;
                    } else if (errorData.message) {
                      errorMessage += `Error: ${errorData.message}`;
                    } else {
                      errorMessage += `Error: ${JSON.stringify(errorData)}`;
                    }
                  }
                } else if (showcaseError.message) {
                  errorMessage += `Error: ${showcaseError.message}`;
                } else {
                  errorMessage += 'Unknown error occurred.';
                }

                await interaction.editReply({
                  content: errorMessage,
                  components: []
                });
              }
            } else {
              // No URL, but we still have the baseCustomId (combined affiliateLink_productId_gmv_approvalRate)
              if (baseCustomId && baseCustomId.includes('_')) {
                try {
                  // Parse the combined buttonId (affiliateLink_productId_gmv_approvalRate)
                  const parts = baseCustomId.split('_');
                  const affiliateLink = parts[0];
                  const productId = parts[1];
                  const gmvValue = parts[2] || "0";
                  const approvalRate = parts[3] || "0";

                  console.log('🔍 Debug (baseCustomId) - Parsed from customId:', { affiliateLink, productId, gmvValue, approvalRate });

                  console.log(`Processing baseCustomId - Affiliate Link: ${affiliateLink}, Product ID: ${productId}, GMV: ${gmvValue}, Approval Rate: ${approvalRate}`);

                  // Call the API using explicit axios configuration to force POST
                  const showcaseResponse = await axios({
                    method: 'POST',
                    url: `https://api.bemomentiq.com/v1/tiktok/creator/add-to-showcase/`,
                    data: {
                      brand_stats: {
                        last_30d_gmv: gmvValue
                      },
                      discord_id: interaction.user.id,
                      products: [
                        {
                          link: `https://affiliate-us.tiktok.com/api/v1/share/${affiliateLink}`,
                          id: productId,
                          commission_rate: approvalRate
                        }
                      ]
                    },
                    headers: {
                      'Content-Type': 'application/json'
                    },
                    timeout: 30000 // Increased timeout to 30 seconds
                  });

                  console.log('Add to showcase response (baseCustomId):', showcaseResponse.status, showcaseResponse.data);

                  // Check if the request was successful (same logic as sample request)
                  if (showcaseResponse.data.success) {
                    console.log(`✅ Product successfully added to showcase for user ${interaction.user.id} (baseCustomId)`);
                    await interaction.editReply({
                      content: `✅ Product successfully added to your TikTok showcase!`,
                      components: []
                    });
                  } else {
                    console.log(`❌ Failed to add product to showcase for user ${interaction.user.id} (baseCustomId): ${showcaseResponse.data.message || 'Unknown error'}`);
                    await interaction.editReply({
                      content: `❌ Failed to add product to showcase: ${showcaseResponse.data.message || 'Unknown error'}`,
                      components: []
                    });
                  }
                } catch (showcaseError) {
                  console.error('Error adding to showcase (baseCustomId):', showcaseError);

                  // Build detailed error message with status code and details
                  let errorMessage = '❌ Failed to add product to showcase.\n';

                  // Check if it's a timeout error
                  if (showcaseError.code === 'ECONNABORTED' || showcaseError.message?.includes('timeout')) {
                    errorMessage = '⏱️ Request timed out while adding product to showcase. The server is taking longer than expected to respond. Please try again in a moment.';
                  } else if (showcaseError.message?.includes('certificate has expired') || showcaseError.code === 'CERT_HAS_EXPIRED') {
                    errorMessage = '🔒 SSL certificate error occurred. Please contact support if this issue persists.';
                  } else if (showcaseError.response) {
                    const status = showcaseError.response.status;
                    const statusText = showcaseError.response.statusText;
                    const errorData = showcaseError.response.data;

                    errorMessage += `Status: ${status} ${statusText}\n`;

                    if (errorData) {
                      if (typeof errorData === 'string') {
                        errorMessage += `Error: ${errorData}`;
                      } else if (errorData.detail) {
                        errorMessage += `Error: ${errorData.detail}`;
                      } else if (errorData.message) {
                        errorMessage += `Error: ${errorData.message}`;
                      } else {
                        errorMessage += `Error: ${JSON.stringify(errorData)}`;
                      }
                    }
                  } else if (showcaseError.message) {
                    errorMessage += `Error: ${showcaseError.message}`;
                  } else {
                    errorMessage += 'Unknown error occurred.';
                  }

                  await interaction.editReply({
                    content: errorMessage,
                    components: []
                  });
                }
              } else {
                // No valid data, just acknowledge the interaction
                await interaction.editReply({
                  content: `Thanks for confirming!`,
                  components: []
                });
              }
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
            `https://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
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
              : `Are you sure you want to request a sample?`,
            components: [confirmRow]
          });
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
          } else if (interaction.deferred) {
            await interaction.editReply({
              content: errorMessage
            });
          }
        }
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



  // Handle modal submissions (like thread.js)
  if (interaction.isModalSubmit() && interaction.customId.startsWith('product_modal_')) {
    try {
      const productIndex = parseInt(interaction.customId.split('_')[2]) - 1;
      const productData = global.lastProductData || [];
      const product = productData[productIndex];

      if (!product) {
        await interaction.reply({
          content: 'Product information not found.',
          ephemeral: true
        });
        return;
      }

      // Log user information for tracking (like thread.js)
      console.log(`🔍 Modal submitted by user: ${interaction.user.id} (${interaction.user.tag})`);
      console.log(`📦 Product: ${product.name} (Index: ${productIndex})`);
      console.log(`⏰ Timestamp: ${new Date().toISOString()}`);

      // Defer the reply to prevent timeout
      await interaction.deferReply({ ephemeral: true });

      try {
        console.log(`🔐 Verifying TikTok authorization for user ${interaction.user.id}`);

        // Check if user is authenticated with TikTok
        const tikTokAuthResponse = await axios.get(
          `https://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
          { timeout: 3000 }
        );

        console.log('✅ TikTok auth verification response:', tikTokAuthResponse.data);

        // If the API returns a URL, the user needs to authenticate
        if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
          console.log(`❌ User ${interaction.user.id} needs to authenticate with TikTok`);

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
            content: `Hi ${interaction.user.username}! You need to authenticate with TikTok before requesting a sample:`,
            components: [authRow]
          });
          return;
        }

        console.log(`✅ User ${interaction.user.id} is authenticated with TikTok`);

        // User is verified, show confirmation
        const confirmRow = new ActionRowBuilder().addComponents(
          new ButtonBuilder()
            .setCustomId(`request_sample_${productIndex}_${interaction.user.id}_${product.affiliateLink || 'default'}_${product.productId || 'default'}_0_0`) // Include affiliate link, product ID, and placeholder GMV/approval rate
            .setLabel('Request Sample')
            .setStyle(ButtonStyle.Success),
          new ButtonBuilder()
            .setCustomId('cancel_request')
            .setLabel('Cancel')
            .setStyle(ButtonStyle.Secondary)
        );

        await interaction.editReply({
          content: `Hi ${interaction.user.username}! Would you like to request a sample of **${product.name}**?`,
          components: [confirmRow]
        });

      } catch (authError) {
        console.error(`❌ Error verifying TikTok authorization for user ${interaction.user.id}:`, authError);
        await interaction.editReply({
          content: 'There was an error processing your request. Please try again later.'
        });
      }

    } catch (error) {
      console.error('Error handling modal submission:', error);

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
    return;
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

    // Add regular fields first (like GMV and Approval rate) - formatted as single lines
    if (fields && fields.length > 0) {
      console.log(`Adding ${fields.length} regular fields to main embed`);

      // Combine all fields into a single field with formatted lines
      const fieldLines = fields.map(field => {
        if (field.name && field.value) {
          return `${field.name}: ${field.value}`;
        }
        return null;
      }).filter(line => line !== null);

      if (fieldLines.length > 0) {
        mainEmbed.addFields({
          name: '\u200B', // Invisible character
          value: fieldLines.join('\n'),
          inline: false
        });
      }
    }

    // Create product fields for main embed (like thread.js)
    const productFields = [];
    const validProducts = products.filter(p => p.name && p.imageUrl);

    // Store ALL product data and fields globally for interaction handlers (not just valid ones)
    // This ensures button indices match the original product array
    global.lastProductData = products;
    global.lastFieldsData = fields; // Store fields for GMV and approval rate
    console.log(`Stored ${products.length} products globally:`, products.map(p => ({ name: p.name, hasImage: !!p.imageUrl })));
    console.log(`🔍 Stored ${fields?.length || 0} fields globally:`, JSON.stringify(fields, null, 2));

    if (validProducts.length > 0) {
      console.log(`Creating product fields for ${validProducts.length} products`);



      validProducts.forEach((product, index) => {
        // Format: Product Title, Price, Earn, Rating with sold count
        let productInfo = `\n`;
        if (product.price) productInfo += `Price: ${product.price}\n`;
        if (product.commission) productInfo += `Earn: ${product.commission} 💸\n`;

        // Format rating with sold count: Rating: 4.8 (4.4k)
        if (product.rating) {
          let ratingText = `Rating: ${product.rating}`;
          if (product.sold) {
            const soldNum = parseInt(product.sold);
            if (soldNum >= 1000) {
              ratingText += ` (${(soldNum / 1000).toFixed(1)}k)`;
            } else {
              ratingText += ` (${product.sold})`;
            }
          }
          productInfo += ratingText;
        }

        productFields.push({
          name: `${index + 1}️⃣ ${product.name}`,
          value: productInfo || 'Product info',
          inline: true
        });
      });
    }

    // Add product fields to main embed (after regular fields)
    if (productFields.length > 0) {
      console.log(`Adding ${productFields.length} product fields to main embed`);
      mainEmbed.addFields(productFields);
    }

    // Create image gallery embeds (like thread.js)
    const imageEmbeds = [];
    const galleryUrl = 'https://momentiq.com'; // Gallery grouping URL

    if (validProducts.length > 0) {
      console.log(`Creating image gallery for ${validProducts.length} products`);

      // Set main embed image to first product and add gallery URL
      mainEmbed.setImage(validProducts[0].imageUrl);
      mainEmbed.setURL(galleryUrl);
      mainEmbed.setFooter({ text: "Click on the image to view all products" });

      // Create additional image embeds for gallery (starting from second product)
      // Show all images in the gallery
      validProducts.slice(1).forEach((product, index) => {
        const actualIndex = index + 1; // Since we start from second product

        // Format: Price, Earn, Rating with sold count
        let productDescription = '';
        if (product.price) productDescription += `Price: ${product.price}\n`;
        if (product.commission) productDescription += `Earn: ${product.commission} 💸\n`;

        // Format rating with sold count: Rating: 4.8 (4.4k)
        if (product.rating) {
          let ratingText = `Rating: ${product.rating}`;
          if (product.sold) {
            const soldNum = parseInt(product.sold);
            if (soldNum >= 1000) {
              ratingText += ` (${(soldNum / 1000).toFixed(1)}k)`;
            } else {
              ratingText += ` (${product.sold})`;
            }
          }
          productDescription += ratingText;
        }

        const imageEmbed = new EmbedBuilder()
          .setURL(galleryUrl) // Same URL to group with main embed
          .setTitle(`${actualIndex + 1}️⃣ ${product.name}`)
          .setDescription(productDescription)
          .setImage(product.imageUrl)
          .setColor(color || 0x00b4db);

        imageEmbeds.push(imageEmbed);
      });
    }

    // Create product buttons (like thread.js)
    const productButtons = [];
    if (validProducts.length > 0) {
      console.log(`Creating product buttons for ${validProducts.length} products`);

      // Define smooth color styles for buttons (cycling through available Discord button styles)
      const buttonStyles = [
        ButtonStyle.Primary,    // Blue
        ButtonStyle.Success,    // Green
        ButtonStyle.Secondary,  // Gray
        ButtonStyle.Danger,     // Red
        ButtonStyle.Primary,    // Blue (repeat for 5th)
        ButtonStyle.Success     // Green (repeat for 6th)
      ];

      // Create buttons in rows of 3
      const buttonsPerRow = 3;
      for (let i = 0; i < validProducts.length; i += buttonsPerRow) {
        const actionRow = new ActionRowBuilder();

        for (let j = i; j < Math.min(i + buttonsPerRow, validProducts.length); j++) {
          const product = validProducts[j];
          const buttonLabel = `${j + 1}️⃣ ${product.name}${product.price ? ` - ${product.price}` : ''}`;

          // Truncate label if too long (Discord limit is 80 characters)
          const truncatedLabel = buttonLabel.length > 80 ? buttonLabel.substring(0, 77) + '...' : buttonLabel;

          // Extract GMV and approval rate from fields for this button
          let gmvValue = "0";
          let approvalRate = "0";

          if (fields && fields.length > 0) {
            fields.forEach(field => {
              if (field.name && field.value) {
                if (field.name.includes('30 Day GMV') || field.name.includes('GMV')) {
                  const match = field.value.match(/\$?(\d+)/);
                  if (match) gmvValue = match[1];
                }
                if (field.name.includes('Approval rate') || field.name.toLowerCase().includes('approval')) {
                  const match = field.value.match(/(\d+)/);
                  if (match) approvalRate = match[1];
                }
              }
            });
          }

          // Use combined affiliateLink_productId_gmv_approvalRate format
          const customId = (product.affiliateLink && product.productId)
            ? `${product.affiliateLink}_${product.productId}_${gmvValue}_${approvalRate}`
            : product.affiliateLink || `product_${j + 1}`;

          // Use different color for each button (cycling through styles)
          const buttonStyle = buttonStyles[j % buttonStyles.length];

          const productButton = new ButtonBuilder()
            .setLabel(truncatedLabel)
            .setStyle(buttonStyle)
            .setCustomId(customId);

          actionRow.addComponents(productButton);
        }

        productButtons.push(actionRow);
      }
    }

    // Create regular buttons if provided (in addition to product buttons)
    const regularButtons = [];
    if (buttons && buttons.length > 0) {
      const actionRow = new ActionRowBuilder();

      buttons.forEach(button => {
        if (!button.label) {
          console.warn('Button missing label, skipping');
          return;
        }

        // Extract GMV and approval rate from fields for regular buttons
        let gmvValue = "0";
        let approvalRate = "0";

        if (fields && fields.length > 0) {
          fields.forEach(field => {
            if (field.name && field.value) {
              if (field.name.includes('30 Day GMV') || field.name.includes('GMV')) {
                const match = field.value.match(/\$?(\d+)/);
                if (match) gmvValue = match[1];
              }
              if (field.name.includes('Approval rate') || field.name.toLowerCase().includes('approval')) {
                const match = field.value.match(/(\d+)/);
                if (match) approvalRate = match[1];
              }
            }
          });
        }

        // Get the combined affiliateLink_productId_gmv_approvalRate or fallback
        let customId = (button.affiliateLink && button.productId)
          ? `${button.affiliateLink}_${button.productId}_${gmvValue}_${approvalRate}`
          : button.affiliateLink || button.customId;
        if (!customId) {
          console.warn('Button missing customId/affiliateLink, generating random ID');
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

      if (actionRow.components.length > 0) {
        regularButtons.push(actionRow);
      }
    }

    let message;

    // Combine all embeds (main embed + image gallery embeds)
    const allEmbeds = [mainEmbed, ...imageEmbeds];
    console.log(`Sending ${allEmbeds.length} embeds in total (1 main + ${imageEmbeds.length} gallery)`); // Debug

    // Combine all components (product buttons + regular buttons)
    const allComponents = [...productButtons, ...regularButtons];
    console.log(`Sending ${allComponents.length} component rows`); // Debug

    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: title,
        message: {
          content: description.substring(0, 100) + "...",
          embeds: allEmbeds,
          components: allComponents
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
      if (allComponents.length > 0) {
        messageOptions.components = allComponents;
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

// Endpoint to send TikTok Unauthorize message to a channel
app.post('/api/send-unauthorize-message', async (req, res) => {
  try {
    const { channel_id } = req.body;
    const targetChannelId = channel_id || '1439040643728150699'; // Default channel

    console.log(`📤 Sending unauthorize message to channel ${targetChannelId}`);

    const channel = await client.channels.fetch(targetChannelId);
    if (!channel) {
      return res.status(404).json({ success: false, error: 'Channel not found' });
    }

    // Create the embed
    const embed = new EmbedBuilder()
      .setTitle('🔓 TikTok Account Management')
      .setDescription(
        '**Need to switch TikTok accounts?**\n\n' +
        'Click the button below to unauthorize your current TikTok account. ' +
        'You will receive a new authorization link to connect a different account.'
      )
      .setColor(0xFF6B6B)
      .setFooter({ text: 'This action will disconnect your current TikTok account' });

    // Create the unauthorize button
    const actionRow = new ActionRowBuilder().addComponents(
      new ButtonBuilder()
        .setCustomId('tiktok_unauthorize')
        .setLabel('🔓 Unauthorize TikTok')
        .setStyle(ButtonStyle.Danger)
    );

    const message = await channel.send({
      embeds: [embed],
      components: [actionRow]
    });

    console.log(`✅ Unauthorize message sent to channel ${targetChannelId}, message ID: ${message.id}`);

    res.json({
      success: true,
      message_id: message.id,
      channel_id: targetChannelId
    });
  } catch (error) {
    console.error('Error sending unauthorize message:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Start Express server if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  app.listen(port, () => console.log(`Admin API running at http://localhost:${port}`));
}

// Export the Express app for Vercel
module.exports = app;
