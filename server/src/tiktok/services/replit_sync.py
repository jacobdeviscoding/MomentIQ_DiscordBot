"""
Service for syncing TikTok auth data to external Replit PostgreSQL database.

Syncs to the existing tiktok_accounts table in Replit with schema:
- id (UUID primary key)
- user_id (references users table)
- tiktok_open_id (creator_user_id or shop_id)
- username, display_name, avatar_url
- account_type ('creator' | 'shop' | 'agency')
- user_type, seller_type, register_region, selection_region
- shop_cipher, permissions
- is_primary
- access_token_encrypted, refresh_token_encrypted
- refresh_token_expires_at, token_expires_at
- scopes, status, linked_at, last_sync_at, updated_at

Tokens are encrypted using AES-256-GCM before storage to match the Replit app's
encryption format (salt:iv:authTag:ciphertext).
"""
import logging
from datetime import datetime
import psycopg2
from django.conf import settings

from tiktok.utils.crypto import encrypt_tokens, validate_encryption_key

logger = logging.getLogger(__name__)


class ReplitDBSyncService:
    """
    Service to sync seller and creator auth info to Replit PostgreSQL database.
    Uses the existing tiktok_accounts table.
    Tokens are encrypted using AES-256-GCM before storage.
    """

    def __init__(self):
        self.connection_string = getattr(settings, 'REPLIT_DATABASE_URL', None)
        self.encryption_key = getattr(settings, 'REPLIT_ENCRYPTION_KEY', None)

        # Validate encryption key on init
        if self.encryption_key and not validate_encryption_key(self.encryption_key):
            logger.warning("REPLIT_ENCRYPTION_KEY must be at least 32 characters")
            self.encryption_key = None

    def _get_connection(self):
        """Get a connection to the Replit PostgreSQL database."""
        if not self.connection_string:
            logger.warning("REPLIT_DATABASE_URL not configured, skipping sync")
            return None

        if not self.encryption_key:
            logger.warning("REPLIT_ENCRYPTION_KEY not configured, skipping sync")
            return None

        try:
            conn = psycopg2.connect(self.connection_string)
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to Replit DB: {e}")
            return None

    def _encrypt_tokens(self, access_token: str, refresh_token: str) -> tuple:
        """
        Encrypt tokens using AES-256-GCM.

        Returns:
            Tuple of (encrypted_access_token, encrypted_refresh_token)
        """
        return encrypt_tokens(access_token, refresh_token, self.encryption_key)

    def _get_or_create_user_id(self, cursor, discord_id: str) -> str:
        """
        Get existing user_id from Replit users table by discord_id,
        or return None if user doesn't exist.

        Args:
            cursor: Database cursor
            discord_id: Discord ID to look up

        Returns:
            str: User ID if found, None otherwise
        """
        if not discord_id:
            return None

        try:
            # Try to find user by discord_id in the users table
            cursor.execute("""
                SELECT id FROM users WHERE discord_id = %s LIMIT 1
            """, (discord_id,))
            result = cursor.fetchone()
            if result:
                return result[0]
            return None
        except Exception as e:
            logger.warning(f"Could not look up user by discord_id: {e}")
            return None

    def sync_seller_auth(self, seller_auth_info) -> bool:
        """
        Sync seller auth info to Replit DB tiktok_accounts table.

        NOTE: Seller auth does not have a discord_id link, so we cannot determine
        the user_id for the Replit users table. This method will skip syncing
        for new records but can update existing records that already have a user_id.

        Args:
            seller_auth_info: SellerAuthInfo model instance

        Returns:
            bool: True if sync successful, False otherwise
        """
        conn = self._get_connection()
        if not conn:
            return False

        try:
            with conn.cursor() as cursor:
                now = datetime.utcnow()
                tiktok_open_id = seller_auth_info.shop_id

                # Encrypt tokens before storing
                encrypted_access, encrypted_refresh = self._encrypt_tokens(
                    seller_auth_info.access_token,
                    seller_auth_info.refresh_token or ""
                )

                # Check if record exists (can only update existing, not insert new)
                cursor.execute(
                    "SELECT id, user_id FROM tiktok_accounts WHERE tiktok_open_id = %s",
                    (tiktok_open_id,)
                )
                existing = cursor.fetchone()

                if existing:
                    # Update existing record (user_id already set)
                    cursor.execute("""
                        UPDATE tiktok_accounts SET
                            username = %s,
                            display_name = %s,
                            shop_cipher = %s,
                            access_token_encrypted = %s,
                            refresh_token_encrypted = %s,
                            token_expires_at = %s,
                            refresh_token_expires_at = %s,
                            status = %s,
                            last_sync_at = %s,
                            updated_at = %s
                        WHERE tiktok_open_id = %s
                    """, (
                        seller_auth_info.shop_name,
                        seller_auth_info.shop_name,
                        seller_auth_info.shop_cipher,
                        encrypted_access,
                        encrypted_refresh,
                        seller_auth_info.access_expiry_time,
                        seller_auth_info.refresh_expiry_time,
                        'active',
                        now,
                        now,
                        tiktok_open_id,
                    ))
                    logger.info(f"✅ Updated seller auth in Replit DB: {seller_auth_info.shop_name}")
                else:
                    # Cannot insert new seller records - no discord_id to link to user
                    # user_id is required (NOT NULL) in Replit tiktok_accounts table
                    logger.warning(
                        f"⚠️ Skipping seller sync to Replit DB: {seller_auth_info.shop_name} "
                        f"- No existing record and cannot determine user_id (seller has no discord_id)"
                    )
                    return False

                conn.commit()
                return True

        except Exception as e:
            logger.error(f"❌ Failed to sync seller auth to Replit DB: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()

    def sync_creator_auth(self, creator) -> bool:
        """
        Sync creator auth info to Replit DB tiktok_accounts table.

        Args:
            creator: TTCreator model instance

        Returns:
            bool: True if sync successful, False otherwise
        """
        conn = self._get_connection()
        if not conn:
            return False

        try:
            # Get discord_id string from the related User object
            discord_id = creator.discord_id.discord_id if creator.discord_id else None

            if not discord_id:
                logger.warning(f"⚠️ Skipping creator sync: {creator.username} - No discord_id")
                return False

            with conn.cursor() as cursor:
                now = datetime.utcnow()
                tiktok_open_id = creator.creator_user_id

                # Encrypt tokens before storing
                encrypted_access, encrypted_refresh = self._encrypt_tokens(
                    creator.access_token,
                    creator.refresh_token or ""
                )

                # Try to find matching user in Replit users table by discord_id
                user_id = self._get_or_create_user_id(cursor, discord_id)

                # Check if record exists
                cursor.execute(
                    "SELECT id, user_id FROM tiktok_accounts WHERE tiktok_open_id = %s",
                    (tiktok_open_id,)
                )
                existing = cursor.fetchone()

                if existing:
                    # Update existing record
                    cursor.execute("""
                        UPDATE tiktok_accounts SET
                            user_id = COALESCE(%s, user_id),
                            username = %s,
                            display_name = %s,
                            avatar_url = %s,
                            access_token_encrypted = %s,
                            refresh_token_encrypted = %s,
                            token_expires_at = %s,
                            refresh_token_expires_at = %s,
                            status = %s,
                            last_sync_at = %s,
                            updated_at = %s
                        WHERE tiktok_open_id = %s
                    """, (
                        user_id,
                        creator.username,
                        creator.username,
                        getattr(creator, 'avatar_url', None),
                        encrypted_access,
                        encrypted_refresh,
                        creator.access_expiry_time,
                        creator.refresh_expiry_time,
                        'active',
                        now,
                        now,
                        tiktok_open_id,
                    ))
                    logger.info(f"✅ Updated creator auth in Replit DB: {creator.username}")
                else:
                    # For new records, user_id is required (NOT NULL in Replit)
                    if not user_id:
                        logger.warning(
                            f"⚠️ Skipping creator sync to Replit DB: {creator.username} "
                            f"(discord_id: {discord_id}) - User not found in Replit users table. "
                            f"User needs to sign up on Replit platform first."
                        )
                        return False

                    # Insert new record
                    cursor.execute("""
                        INSERT INTO tiktok_accounts (
                            id,
                            user_id,
                            tiktok_open_id,
                            username,
                            display_name,
                            avatar_url,
                            account_type,
                            user_type,
                            access_token_encrypted,
                            refresh_token_encrypted,
                            token_expires_at,
                            refresh_token_expires_at,
                            status,
                            linked_at,
                            last_sync_at,
                            updated_at
                        ) VALUES (
                            gen_random_uuid(),
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                    """, (
                        user_id,
                        tiktok_open_id,
                        creator.username,
                        creator.username,
                        getattr(creator, 'avatar_url', None),
                        'creator',
                        'TIKTOK_SHOP_CREATOR',
                        encrypted_access,
                        encrypted_refresh,
                        creator.access_expiry_time,
                        creator.refresh_expiry_time,
                        'active',
                        now,
                        now,
                        now,
                    ))
                    logger.info(f"✅ Inserted creator auth to Replit DB: {creator.username}")

                conn.commit()
                return True

        except Exception as e:
            logger.error(f"❌ Failed to sync creator auth to Replit DB: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()

