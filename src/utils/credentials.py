"""Secure credential storage using Windows Credential Manager."""

import logging
from typing import Optional, Tuple

try:
    import keyring
    KEYRING_AVAILABLE = True
except ImportError:
    KEYRING_AVAILABLE = False

_LOGGER = logging.getLogger(__name__)

# Service name for credential storage
SERVICE_NAME = "ACInfinityController"
USERNAME_KEY = "ac_infinity_email"


class CredentialManager:
    """Manages secure storage of AC Infinity credentials using Windows Credential Manager."""
    
    @staticmethod
    def is_available() -> bool:
        """Check if secure credential storage is available."""
        return KEYRING_AVAILABLE
    
    @staticmethod
    def save_credentials(email: str, password: str) -> bool:
        """
        Save credentials to Windows Credential Manager.
        
        Args:
            email: AC Infinity account email
            password: AC Infinity account password
            
        Returns:
            True if saved successfully, False otherwise
        """
        if not KEYRING_AVAILABLE:
            _LOGGER.warning("keyring module not available - credentials cannot be saved securely")
            return False
        
        try:
            # Store email as the username identifier
            keyring.set_password(SERVICE_NAME, "email", email)
            # Store password with email as the key
            keyring.set_password(SERVICE_NAME, email, password)
            _LOGGER.info("Credentials saved securely to Windows Credential Manager")
            return True
        except Exception as e:
            _LOGGER.error(f"Failed to save credentials: {e}")
            return False
    
    @staticmethod
    def load_credentials() -> Optional[Tuple[str, str]]:
        """
        Load credentials from Windows Credential Manager.
        
        Returns:
            Tuple of (email, password) if found, None otherwise
        """
        if not KEYRING_AVAILABLE:
            _LOGGER.warning("keyring module not available - cannot load credentials")
            return None
        
        try:
            # Get the stored email
            email = keyring.get_password(SERVICE_NAME, "email")
            if not email:
                _LOGGER.debug("No saved credentials found")
                return None
            
            # Get the password for that email
            password = keyring.get_password(SERVICE_NAME, email)
            if not password:
                _LOGGER.debug("Email found but no password stored")
                return None
            
            _LOGGER.info(f"Loaded saved credentials for {email}")
            return (email, password)
        except Exception as e:
            _LOGGER.error(f"Failed to load credentials: {e}")
            return None
    
    @staticmethod
    def delete_credentials() -> bool:
        """
        Delete stored credentials from Windows Credential Manager.
        
        Returns:
            True if deleted successfully, False otherwise
        """
        if not KEYRING_AVAILABLE:
            return False
        
        try:
            # Get the stored email first
            email = keyring.get_password(SERVICE_NAME, "email")
            if email:
                # Delete the password
                try:
                    keyring.delete_password(SERVICE_NAME, email)
                except keyring.errors.PasswordDeleteError:
                    pass
                # Delete the email record
                try:
                    keyring.delete_password(SERVICE_NAME, "email")
                except keyring.errors.PasswordDeleteError:
                    pass
            _LOGGER.info("Credentials deleted from Windows Credential Manager")
            return True
        except Exception as e:
            _LOGGER.error(f"Failed to delete credentials: {e}")
            return False
    
    @staticmethod
    def has_saved_credentials() -> bool:
        """Check if credentials are saved."""
        if not KEYRING_AVAILABLE:
            return False
        
        try:
            email = keyring.get_password(SERVICE_NAME, "email")
            return email is not None
        except Exception:
            return False

