
const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle } = require('discord.js');
require('dotenv').config();

const client = new Client({
    intents: [
        GatewayIntentBits.Guilds,
        GatewayIntentBits.GuildMessages,
        GatewayIntentBits.MessageContent,
        GatewayIntentBits.GuildMessageReactions
    ]
});

// Store product images
const productImages = [
    "https://www.shutterstock.com/shutterstock/photos/2587578947/display_1500/stock-photo-young-adult-woman-asia-people-live-stream-vlog-talk-old-used-shirt-second-hand-sell-go-green-happy-2587578947.jpg",
    "https://www.shutterstock.com/shutterstock/photos/2289125611/display_1500/stock-photo-sme-owner-go-green-net-zero-retail-store-live-stream-talk-on-phone-showing-eco-care-plastic-free-2289125611.jpg",
    "https://www.shutterstock.com/shutterstock/photos/2070498956/display_1500/stock-photo--asia-vlogger-woman-influencer-2070498956.jpg",
    "https://www.shutterstock.com/shutterstock/photos/2258138507/display_1500/stock-photo-sme-owner-go-green-net-zero-retail-store-live-stream-talk-on-phone-showing-eco-care-plastic-free-2258138507.jpg",
    "https://www.shutterstock.com/shutterstock/photos/2070498902/display_1500/stock-photo--asia-vlogger-woman-influencer-2070498902.jpg",
    "https://www.shutterstock.com/shutterstock/photos/2568526591/display_1500/stock-photo-asia-girl-vlogger-youtuber-influencer-review-eco-friendly-reuse-product-glass-box-bottle-mesh-bag-2568526591.jpg"
];

// Add product details
const productDetails = [
    {
        name: "Premium Shilajit",
        price: "$29.99",
        commission: "$7.50 (25%)",
        rating: "4.8",
        sold: 850,
        description: "Original Pure Shilajit — Energy, focus, and wellness boost. 100% natural and lab-tested for purity. Contains 85+ minerals and fulvic acid for optimal absorption."
    },
    {
        name: "Organic Ashwagandha",
        price: "$39.99",
        commission: "$10.00 (25%)",
        rating: "4.7",
        sold: 1200,
        description: "Premium Organic Ashwagandha — Stress relief and immune support. Our KSM-66 extract is the highest concentration full-spectrum extract available, with extensive clinical trials."
    },
    {
        name: "Vitamin D3+K2",
        price: "$24.99",
        commission: "$6.25 (25%)",
        rating: "4.9",
        sold: 950,
        description: "Essential Vitamin D3+K2 — Bone health and immune support. Our MK-7 form of K2 ensures optimal calcium absorption and cardiovascular health support."
    },
    {
        name: "Omega-3 Fish Oil",
        price: "$34.99",
        commission: "$8.75 (25%)",
        rating: "4.8",
        sold: 1500,
        description: "Ultra-Pure Omega-3 — Heart and brain health. Molecularly distilled for purity, with high EPA and DHA content for maximum benefits."
    },
    {
        name: "Probiotics Complex",
        price: "$32.99",
        commission: "$8.25 (25%)",
        rating: "4.6",
        sold: 1100,
        description: "Advanced Probiotics — Gut health and immune support. Contains 50 billion CFU and 15 diverse strains with delayed-release technology for optimal effectiveness."
    },
    {
        name: "Turmeric Curcumin",
        price: "$27.99",
        commission: "$7.00 (25%)",
        rating: "4.7",
        sold: 980,
        description: "Premium Turmeric Curcumin — Joint health and anti-inflammatory support. Enhanced with BioPerine for maximum absorption and effectiveness."
    }
];

client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);
    const channel = await client.channels.fetch(process.env.CHANNEL_ID);
    await sendProductEmbed(channel, 0);
});

// Function to send or update product embed with current image
async function sendProductEmbed(channel, currentImageIndex) {
    // Create fields for products
    const productFields = productDetails.map((product, index) => {
        let valueText = `💵 ${product.commission} ⭐${product.rating}`;
        if (product.sold >= 1000) {
            valueText += ` 📦${(product.sold / 1000).toFixed(1)}k+`;
        }

        return {
            name: `P${index + 1}: ${product.price}`,
            value: valueText,
            inline: true
        };
    });

    const mainEmbed = new EmbedBuilder()
        .setTitle("🌿 BetterAlt Premium Supplements")
        .setDescription("💎 **Premium Quality** • 🌿 **100% Natural**")
        .setImage(productImages[currentImageIndex])
        .setThumbnail("https://api.ellecanada.com/app/uploads/2023/03/tiktok-viral-beauty.png")
        .setColor(0x02b4db)
        .addFields(productFields)
        .setFooter({ text: `BetterAlt • Image ${currentImageIndex + 1}/${productImages.length}` });

    // Navigation buttons
    const galleryButtons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("◀️ Previous")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId(`prev_image:${currentImageIndex}`)
            .setDisabled(currentImageIndex === 0),
        new ButtonBuilder()
            .setLabel("Next ▶️")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId(`next_image:${currentImageIndex}`)
            .setDisabled(currentImageIndex === productImages.length - 1)
    );

    // Product detail buttons
    const detailButtons1 = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("P1 Details")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_details:0"),
        new ButtonBuilder()
            .setLabel("P2 Details")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_details:1"),
        new ButtonBuilder()
            .setLabel("P3 Details")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_details:2")
    );

    const detailButtons2 = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("P4 Details")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_details:3"),
        new ButtonBuilder()
            .setLabel("P5 Details")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_details:4"),
        new ButtonBuilder()
            .setLabel("P6 Details")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_details:5")
    );

    // Action buttons
    const actionButtons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("📦 Get Free Sample")
            .setStyle(ButtonStyle.Primary)
            .setCustomId("get_free_sample"),
        new ButtonBuilder()
            .setLabel("🛍️ Shop Now")
            .setStyle(ButtonStyle.Primary)
            .setCustomId("shop_now")
    );

    await channel.send({
        embeds: [mainEmbed],
        components: [galleryButtons, detailButtons1, detailButtons2, actionButtons]
    });

    console.log(`Product embed sent with image ${currentImageIndex + 1}`);
}

// Handle button interactions
client.on('interactionCreate', async interaction => {
    if (!interaction.isButton()) return;

    const customId = interaction.customId;

    if (customId.startsWith('prev_image:') || customId.startsWith('next_image:')) {
        // Image navigation logic (unchanged)
        const currentIndex = parseInt(customId.split(':')[1]);

        let newIndex = currentIndex;
        if (customId.startsWith('prev_image:')) {
            newIndex = Math.max(0, currentIndex - 1);
        } else {
            newIndex = Math.min(productImages.length - 1, currentIndex + 1);
        }

        // Create updated embed with new image
        const productFields = productDetails.map((product, index) => {
            let valueText = `💵 ${product.commission} ⭐${product.rating}`;
            if (product.sold >= 1000) {
                valueText += ` 📦${(product.sold / 1000).toFixed(1)}k+`;
            }

            return {
                name: `P${index + 1}: ${product.price}`,
                value: valueText,
                inline: true
            };
        });

        const updatedEmbed = new EmbedBuilder()
            .setTitle("🌿 BetterAlt Premium Supplements")
            .setDescription("💎 **Premium Quality** • 🌿 **100% Natural**")
            .setImage(productImages[newIndex])
            .setThumbnail("https://api.ellecanada.com/app/uploads/2023/03/tiktok-viral-beauty.png")
            .setColor(0x02b4db)
            .addFields(productFields)
            .setFooter({ text: `BetterAlt • Image ${newIndex + 1}/${productImages.length}` });

        // Updated navigation buttons
        const updatedGalleryButtons = new ActionRowBuilder().addComponents(
            new ButtonBuilder()
                .setLabel("◀️ Previous")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId(`prev_image:${newIndex}`)
                .setDisabled(newIndex === 0),
            new ButtonBuilder()
                .setLabel("Next ▶️")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId(`next_image:${newIndex}`)
                .setDisabled(newIndex === productImages.length - 1)
        );

        // Keep other buttons the same
        const detailButtons1 = new ActionRowBuilder().addComponents(
            new ButtonBuilder()
                .setLabel("P1 Details")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId("product_details:0"),
            new ButtonBuilder()
                .setLabel("P2 Details")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId("product_details:1"),
            new ButtonBuilder()
                .setLabel("P3 Details")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId("product_details:2")
        );

        const detailButtons2 = new ActionRowBuilder().addComponents(
            new ButtonBuilder()
                .setLabel("P4 Details")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId("product_details:3"),
            new ButtonBuilder()
                .setLabel("P5 Details")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId("product_details:4"),
            new ButtonBuilder()
                .setLabel("P6 Details")
                .setStyle(ButtonStyle.Secondary)
                .setCustomId("product_details:5")
        );

        const actionButtons = new ActionRowBuilder().addComponents(
            new ButtonBuilder()
                .setLabel("📦 Get Free Sample")
                .setStyle(ButtonStyle.Primary)
                .setCustomId("get_free_sample"),
            new ButtonBuilder()
                .setLabel("🛍️ Shop Now")
                .setStyle(ButtonStyle.Primary)
                .setCustomId("shop_now")
        );

        // Update the message
        await interaction.update({
            embeds: [updatedEmbed],
            components: [updatedGalleryButtons, detailButtons1, detailButtons2, actionButtons]
        });
    } else if (customId.startsWith('product_details:')) {
        // Show product details modal
        const productIndex = parseInt(customId.split(':')[1]);
        const product = productDetails[productIndex];

        // Create modal with product details
        const modal = new ModalBuilder()
            .setCustomId(`product_modal:${productIndex}`)
            .setTitle(`${product.name} Details`);

        // Add product information to modal
        const descriptionInput = new TextInputBuilder()
            .setCustomId('description')
            .setLabel('Product Description')
            .setStyle(TextInputStyle.Paragraph)
            .setValue(product.description)
            .setRequired(false);

        const priceInput = new TextInputBuilder()
            .setCustomId('price')
            .setLabel('Price & Commission')
            .setStyle(TextInputStyle.Short)
            .setValue(`Price: ${product.price} | Commission: ${product.commission}`)
            .setRequired(false);

        const statsInput = new TextInputBuilder()
            .setCustomId('stats')
            .setLabel('Product Stats')
            .setStyle(TextInputStyle.Short)
            .setValue(`Rating: ⭐${product.rating} | Sold: ${product.sold}+ units`)
            .setRequired(false);

        // Add inputs to modal
        modal.addComponents(
            new ActionRowBuilder().addComponents(descriptionInput),
            new ActionRowBuilder().addComponents(priceInput),
            new ActionRowBuilder().addComponents(statsInput)
        );

        // Show the modal
        await interaction.showModal(modal);
    } else if (customId === "get_free_sample") {
        await interaction.reply({ content: "Processing your free sample request...", ephemeral: true });
        // Add your sample request logic here
    } else if (customId === "shop_now") {
        await interaction.reply({ content: "Taking you to our shop...", ephemeral: true });
        // Add your shop redirect logic here
    }
});

client.login(process.env.DISCORD_TOKEN);
