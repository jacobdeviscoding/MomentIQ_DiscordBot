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


def get_success_html_with_code(code, tiktok_username=None):
    """Returns HTML content for successful authorization with linking code."""
    username_display = f"<p><strong>TikTok Account:</strong> {tiktok_username}</p>" if tiktok_username else ""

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
            .code-box {{
                background: #f3f4f6;
                border: 2px dashed #6366f1;
                border-radius: 12px;
                padding: 20px;
                margin: 20px 0;
            }}
            .code {{
                font-size: 36px;
                font-weight: bold;
                letter-spacing: 8px;
                color: #6366f1;
                font-family: 'Courier New', monospace;
            }}
            .instructions {{
                color: #6b7280;
                margin-top: 20px;
                line-height: 1.6;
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
            .copy-btn {{
                background: #6366f1;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                cursor: pointer;
                margin-top: 10px;
            }}
            .copy-btn:hover {{
                background: #4f46e5;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>✅ Authorization Successful!</h1>
            {username_display}
            <div class="code-box">
                <p style="margin: 0 0 10px 0; color: #6b7280;">Your Link Code:</p>
                <div class="code" id="code">{code}</div>
                <button class="copy-btn" onclick="copyCode()">📋 Copy Code</button>
            </div>
            <div class="instructions">
                <p><strong>Next Step:</strong></p>
                <p>Go to Discord and type:</p>
                <div class="command">/link {code}</div>
                <p style="font-size: 14px; color: #9ca3af;">This will connect your TikTok account to your Discord.</p>
            </div>
        </div>
        <script>
            function copyCode() {{
                navigator.clipboard.writeText('{code}');
                document.querySelector('.copy-btn').textContent = '✓ Copied!';
                setTimeout(() => {{
                    document.querySelector('.copy-btn').textContent = '📋 Copy Code';
                }}, 2000);
            }}
        </script>
    </body>
    </html>
    """
