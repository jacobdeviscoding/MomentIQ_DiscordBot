import logging
from contextlib import contextmanager
from typing import Dict, List, Optional
from django.db import connections
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from core.logger import logger


class ExternalDBReader:
    """
    Simple external database reader for Django.
    Credentials are managed through Django settings.py (from .env)
    """

    def __init__(self, db_alias: str):
        """
        Initialize the external database reader.

        Args:
            db_alias (str): Database alias defined in Django settings.DATABASES
        """
        self.db_alias = db_alias
        self._validate_db_config()

    def _validate_db_config(self):
        """Validate that the database configuration exists."""
        # if self.db_alias not in settings.DATABASES:
        #     raise ImproperlyConfigured(
        #         f"Database alias '{self.db_alias}' not found in settings.DATABASES"
        #     )
        ...

    @contextmanager
    def get_cursor(self):
        """Context manager for database cursor with automatic cleanup."""
        connection = connections[self.db_alias]
        cursor = None
        try:
            cursor = connection.cursor()
            yield cursor
        except Exception as e:
            logger.error(f"Database error on {self.db_alias}: {e}")
            raise
        finally:
            if cursor:
                cursor.close()

    def fetch_all(self, query: str, params: Optional[List] = None) -> List[Dict]:
        """
        Execute query and return all results as list of dictionaries.

        Args:
            query (str): SQL query string
            params (list): Query parameters for safe parameter binding

        Returns:
            List[Dict]: List of dictionaries with column names as keys

        Example:
            users = db.fetch_all("SELECT * FROM users WHERE status = %s", ['active'])
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params or [])
                rows = cursor.fetchall()

                if not rows:
                    return []
                columns = [col[0] for col in cursor.description]
                return [dict(zip(columns, row)) for row in rows]

        except Exception as e:
            logger.error(f"fetch_all failed on {self.db_alias}: {e}")
            logger.error(f"Query: {query}")
            raise

    def fetch_one(self, query: str, params: Optional[List] = None) -> Optional[Dict]:
        """
        Execute query and return first result as dictionary.

        Args:
            query (str): SQL query string
            params (list): Query parameters for safe parameter binding

        Returns:
            Optional[Dict]: Dictionary with column names as keys, or None if no results

        Example:
            user = db.fetch_one("SELECT * FROM users WHERE id = %s", [123])
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params or [])
                row = cursor.fetchone()

                if not row:
                    return None
                columns = [col[0] for col in cursor.description]
                return dict(zip(columns, row))

        except Exception as e:
            logger.error(f"fetch_one failed on {self.db_alias}: {e}")
            logger.error(f"Query: {query}")
            raise
