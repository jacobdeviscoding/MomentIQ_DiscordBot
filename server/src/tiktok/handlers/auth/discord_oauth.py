"""
Discord OAuth2 handler for auto-linking TikTok accounts.
Allows users to connect their Discord account after TikTok authorization.
"""
import requests
from urllib.parse import urlencode
from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from rest_framework import status
from core.responses import ResponseMixin, Response
from core.logger import logger
from tiktok.commons import get_success_html, get_failure_html


class DiscordOAuthHandler(ResponseMixin):
    """Handle Discord OAuth2 flow for auto-linking."""
    
    DISCORD_API_URL = "https://discord.com/api/v10"
    DISCORD_OAUTH_URL = "https://discord.com/oauth2/authorize"
    DISCORD_TOKEN_URL = "https://discord.com/api/oauth2/token"
    
    def discord_oauth_start(self, request):
        """
        Start Discord OAuth2 flow.
        Redirects user to Discord authorization page.
        """
        auth_code = request.query_params.get("auth_code")
        
        if not auth_code:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="auth_code is required",
            )
        
        # Build Discord OAuth2 URL
        params = {
            "client_id": settings.DISCORD_CLIENT_ID,
            "redirect_uri": settings.DISCORD_OAUTH_REDIRECT_URI,
            "response_type": "code",
            "scope": "identify",  # We only need to identify the user
            "state": auth_code,  # Pass our auth_code as state to link later
        }
        
        oauth_url = f"{self.DISCORD_OAUTH_URL}?{urlencode(params)}"
        logger.info(f"🔗 Starting Discord OAuth for auth_code: {auth_code}")
        
        return HttpResponseRedirect(oauth_url)
    
    def discord_oauth_callback(self, request):
        """
        Handle Discord OAuth2 callback.
        Exchange code for token, get user info, and link accounts.
        """
        code = request.query_params.get("code")
        state = request.query_params.get("state")  # This is our auth_code
        error = request.query_params.get("error")
        
        if error:
            logger.warning(f"Discord OAuth error: {error}")
            html_content = get_failure_html("Discord authorization was cancelled or failed.")
            return HttpResponse(html_content, content_type="text/html")
        
        if not code or not state:
            html_content = get_failure_html("Missing authorization code or state.")
            return HttpResponse(html_content, content_type="text/html")
        
        try:
            # Exchange code for access token
            token_data = self._exchange_code_for_token(code)
            if not token_data:
                html_content = get_failure_html("Failed to get Discord access token.")
                return HttpResponse(html_content, content_type="text/html")
            
            access_token = token_data.get("access_token")
            
            # Get Discord user info
            user_info = self._get_discord_user(access_token)
            if not user_info:
                html_content = get_failure_html("Failed to get Discord user info.")
                return HttpResponse(html_content, content_type="text/html")
            
            discord_id = user_info.get("id")
            discord_username = user_info.get("username")
            
            logger.info(f"🎯 Discord OAuth successful: {discord_username} ({discord_id}) for auth_code: {state}")
            
            # Now link the TikTok account to this Discord user
            from tiktok.handlers.auth.creator import TiktokAuthHandler
            
            # Create a mock request with the required parameters
            class MockRequest:
                def __init__(self, data, query_params):
                    self.data = data
                    self.query_params = query_params
            
            mock_request = MockRequest(
                data={"code": state, "discord_id": discord_id},
                query_params={"code": state, "discord_id": discord_id}
            )
            
            # Call the link handler
            link_response = TiktokAuthHandler().tiktok_link_code(mock_request)
            
            # Check if linking was successful
            if hasattr(link_response, 'data') and link_response.data.get('success'):
                tiktok_username = link_response.data.get('data', {}).get('tiktok_username', 'your TikTok account')
                html_content = self._get_success_html(discord_username, tiktok_username)
            else:
                error_msg = link_response.data.get('errors', 'Failed to link accounts') if hasattr(link_response, 'data') else 'Failed to link accounts'
                html_content = get_failure_html(f"Could not link accounts: {error_msg}")
            
            return HttpResponse(html_content, content_type="text/html")
            
        except Exception as e:
            logger.error(f"Discord OAuth callback error: {e}")
            html_content = get_failure_html(f"An error occurred: {str(e)}")
            return HttpResponse(html_content, content_type="text/html")
    
    def _exchange_code_for_token(self, code):
        """Exchange Discord OAuth code for access token."""
        try:
            data = {
                "client_id": settings.DISCORD_CLIENT_ID,
                "client_secret": settings.DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.DISCORD_OAUTH_REDIRECT_URI,
            }
            
            response = requests.post(
                self.DISCORD_TOKEN_URL,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if response.status_code == 200:
                return response.json()
            
            logger.error(f"Discord token exchange failed: {response.text}")
            return None
            
        except Exception as e:
            logger.error(f"Discord token exchange error: {e}")
            return None
    
    def _get_discord_user(self, access_token):
        """Get Discord user info using access token."""
        try:
            response = requests.get(
                f"{self.DISCORD_API_URL}/users/@me",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            if response.status_code == 200:
                return response.json()
            
            logger.error(f"Discord user fetch failed: {response.text}")
            return None
            
        except Exception as e:
            logger.error(f"Discord user fetch error: {e}")
            return None

    def _get_success_html(self, discord_username, tiktok_username):
        """Generate success HTML for linked accounts."""
        return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Account Linked Successfully!</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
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
                    max-width: 450px;
                }}
                h1 {{
                    color: #10b981;
                    margin-bottom: 10px;
                }}
                .success-icon {{
                    font-size: 64px;
                    margin-bottom: 20px;
                }}
                .account-info {{
                    background: #f0fdf4;
                    border: 1px solid #86efac;
                    border-radius: 8px;
                    padding: 20px;
                    margin: 20px 0;
                }}
                .account-row {{
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 10px 0;
                }}
                .discord-badge {{
                    background: #5865F2;
                    color: white;
                    padding: 5px 12px;
                    border-radius: 20px;
                    font-weight: 500;
                }}
                .tiktok-badge {{
                    background: #000;
                    color: white;
                    padding: 5px 12px;
                    border-radius: 20px;
                    font-weight: 500;
                }}
                .link-icon {{
                    margin: 0 15px;
                    color: #10b981;
                    font-size: 24px;
                }}
                .message {{
                    color: #6b7280;
                    margin-top: 20px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success-icon">🎉</div>
                <h1>Account Linked!</h1>
                <div class="account-info">
                    <div class="account-row">
                        <span class="discord-badge">Discord: {discord_username}</span>
                        <span class="link-icon">🔗</span>
                        <span class="tiktok-badge">TikTok: @{tiktok_username}</span>
                    </div>
                </div>
                <p class="message">
                    Your accounts are now connected!<br>
                    You can close this window and return to Discord.
                </p>
            </div>
        </body>
        </html>
        """

