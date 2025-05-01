const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, ChannelType } = require('discord.js');
require('dotenv').config();

const client = new Client({
    intents: [
        GatewayIntentBits.Guilds,
        GatewayIntentBits.GuildMessages,
        GatewayIntentBits.MessageContent,
    ],
});

client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);

    const forumChannel = await client.channels.fetch(process.env.FORUM_CHANNEL_ID);

    if (forumChannel.type !== ChannelType.GuildForum) {
        console.error('The provided channel is not a forum channel.');
        return;
    }

    const embed = new EmbedBuilder()
        .setTitle("🌿 BetterAlt Premium Supplements")
        .setDescription([
            "🧠 **Original Pure Shilajit** — Energy, focus, and wellness boost.",
            "💎 *Premium Quality*   •  🌿 *100% Natural*   •  ✨ *Lab Tested*",
            "",
            "📊 **Affiliate Commission:** `25%`",
        ].join('\n'))
        .setImage("https://p19-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/003a084215e44d44a0e0e7b4dd11c9a0~tplv-omjb5zjo8w-resize-jpeg:300:300.jpeg")
        .setColor(0x00b4db)
        .addFields(
            { name: "📦 Request Free Sample", value: "[Click here](https://affiliate-us.tiktok.com/api/v1/share/AJ5CyVhknRXv)", inline: true },
            { name: "🛍️ TikTok Shop", value: "[Visit store](https://vt.tiktok.com/ZTjwnbND/)", inline: true }
        )
        .setFooter({ text: "BetterAlt • Premium Health Supplements" });

    const buttons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("📦 Get Free Sample")
            .setStyle(ButtonStyle.Link)
            .setURL("https://affiliate-us.tiktok.com/api/v1/share/AJ5CyVhknRXv"),
        new ButtonBuilder()
            .setLabel("🛍️ Shop Now")
            .setStyle(ButtonStyle.Link)
            .setURL("https://vt.tiktok.com/ZTjwnbND/")
    );

    const thread = await forumChannel.threads.create({
        name: "🌿 BetterAlt | Pure Shilajit - 100% Natural Supplement",
        message: {
            content: [
                "**Boost energy. Enhance focus. Feel better.**",
                "Discover our premium Shilajit supplement — trusted by creators and customers alike.",
                "",
                "👇 Browse the product details and explore your options below!"
            ].join('\n'),
            embeds: [embed],
            components: [buttons],
        },
        reason: "Launching enhanced product post with gallery",
    });

    console.log(`Thread created: ${thread.name}`);
});

client.login(process.env.DISCORD_TOKEN);
