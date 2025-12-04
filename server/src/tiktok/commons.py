from django.conf import settings


def prepare_creator_auth_link(discord_id):
    return f"{settings.CREATOR_AUTH_WITH_APP_URL}?app_key={settings.APP_KEY}&state={discord_id}"


def prepare_partner_auth_link(discord_id):
    """
    Prepare TikTok Partner authorization link.

    Args:
        discord_id: Discord ID of the user

    Returns:
        str: Partner authorization URL
    """
    # Partner authorization URL: https://partner.us.tiktokshop.com/open/authorize?service_id=7498884683113563950
    partner_auth_url = "https://partner.us.tiktokshop.com/open/authorize"
    callback_url = "https://api.bemomentiq.com/v1/tiktok/auth/partner-callback/"
    return f"{partner_auth_url}?service_id={settings.APP_KEY}&state={discord_id}&redirect_uri={callback_url}"


def get_success_html():
    """Returns HTML content for successful authorization."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Authorization Complete</title>
    </head>
    <body>
        <h1>Authorization Successful</h1>
        <p>You can close this tab.</p>
        <script>
            window.close();
            if (!window.closed) {
                document.body.innerHTML += "<p>If the tab does not close automatically, please close it manually.</p>";
            }
        </script>
    </body>
    </html>
    """


def get_failure_html(error_message):
    """Returns HTML content for failed authorization with the given error message."""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Authorization Failed</title>
    </head>
    <body>
        <h1>Authorization Failed</h1>
        <p style="color: red;">Error: {error_message}</p>
        <p>Please try again or contact support.</p>
    </body>
    </html>
    """


def get_success_html_with_code(code, tiktok_username=None, discord_invite_url=None):
    """Returns HTML content for successful authorization with Discord invite button."""
    username_display = f"<p><strong>TikTok Account:</strong> {tiktok_username}</p>" if tiktok_username else ""

    # If we have a Discord invite URL, show the button; otherwise fall back to manual /link
    if discord_invite_url:
        next_step_html = f"""
            <div class="instructions">
                <p><strong>Next Step:</strong></p>
                <p>Click the button below to join our Discord server.<br>Your TikTok account will be automatically linked!</p>
                <a href="{discord_invite_url}" class="discord-btn" target="_blank">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" style="margin-right: 8px; vertical-align: middle;">
                        <path d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028 14.09 14.09 0 0 0 1.226-1.994.076.076 0 0 0-.041-.106 13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128 10.2 10.2 0 0 0 .372-.292.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127 12.299 12.299 0 0 1-1.873.892.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028 19.839 19.839 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z"/>
                    </svg>
                    Join Discord & Connect
                </a>
                <p style="font-size: 12px; color: #9ca3af; margin-top: 15px;">
                    Don't have Discord? No problem! You'll be prompted to create an account.
                </p>
            </div>
        """
    else:
        next_step_html = f"""
            <div class="instructions">
                <p><strong>Next Step:</strong></p>
                <p>Go to Discord and type:</p>
                <div class="command">/link {code}</div>
                <p style="font-size: 14px; color: #9ca3af;">This will connect your TikTok account to your Discord.</p>
            </div>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Authorization Successful</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            }}
            .container {{
                background: white;
                padding: 40px;
                border-radius: 16px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                text-align: center;
                max-width: 400px;
            }}
            h1 {{
                color: #10b981;
                margin-bottom: 10px;
            }}
            .tiktok-info {{
                background: #f0fdf4;
                border: 1px solid #86efac;
                border-radius: 8px;
                padding: 15px;
                margin: 15px 0;
            }}
            .instructions {{
                color: #6b7280;
                margin-top: 20px;
                line-height: 1.6;
            }}
            .discord-btn {{
                display: inline-flex;
                align-items: center;
                justify-content: center;
                background: #5865F2;
                color: white;
                padding: 14px 28px;
                border-radius: 8px;
                text-decoration: none;
                font-weight: 600;
                font-size: 16px;
                margin-top: 15px;
                transition: background 0.2s;
            }}
            .discord-btn:hover {{
                background: #4752C4;
            }}
            .command {{
                background: #1f2937;
                color: #10b981;
                padding: 10px 20px;
                border-radius: 8px;
                font-family: 'Courier New', monospace;
                margin: 10px 0;
                display: inline-block;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>✅ Authorization Successful!</h1>
            {username_display}
            <div class="tiktok-info">
                <p style="margin: 0; color: #166534;">🎉 Your TikTok account is ready to be connected!</p>
            </div>
            {next_step_html}
        </div>
    </body>
    </html>
    """
