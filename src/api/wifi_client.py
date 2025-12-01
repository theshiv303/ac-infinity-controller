"""Wi-Fi API client for AC Infinity AI Controllers."""

import json
import logging
from typing import Any, Optional
from urllib.parse import urlencode

import aiohttp
import async_timeout

from .constants import (
    API_HOST,
    API_URL_LOGIN,
    API_URL_GET_DEVICE_INFO_LIST_ALL,
    API_URL_GET_DEV_MODE_SETTING,
    API_URL_ADD_DEV_MODE,
    API_URL_MODE_AND_SETTINGS,
    API_URL_GET_DEV_SETTING,
    API_URL_UPDATE_ADV_SETTING,
    ControllerPropertyKey,
    DevicePropertyKey,
    DeviceControlKey,
    SensorPropertyKey,
    AI_CONTROLLER_TYPES,
    AtType,
)

_LOGGER = logging.getLogger(__name__)


class ACInfinityClientError(Exception):
    """Base exception for AC Infinity client errors."""
    pass


class ACInfinityAuthError(ACInfinityClientError):
    """Authentication error."""
    pass


class ACInfinityConnectionError(ACInfinityClientError):
    """Connection error."""
    pass


class ACInfinityWiFiClient:
    """HTTP client for AC Infinity Wi-Fi API (used by AI Controllers)."""

    def __init__(self, email: str, password: str, host: str = API_HOST) -> None:
        """
        Initialize the Wi-Fi client.
        
        Args:
            email: AC Infinity account email
            password: AC Infinity account password
            host: API host URL (default: AC Infinity server)
        """
        self._host = host
        self._email = email
        self._password = password
        self._user_id: Optional[str] = None
        self._session: Optional[aiohttp.ClientSession] = None

    async def login(self) -> bool:
        """
        Log in to the AC Infinity API.
        
        Returns:
            True if login successful
            
        Raises:
            ACInfinityAuthError: If authentication fails
            ACInfinityConnectionError: If connection fails
        """
        headers = self._create_headers(use_auth_token=False)
        
        # AC Infinity API truncates passwords to 25 characters
        normalized_password = self._password[:25]
        
        try:
            # Note: "appPasswordl" is NOT a typo - AC Infinity's API actually uses this key
            response = await self._post(
                API_URL_LOGIN,
                {"appEmail": self._email, "appPasswordl": normalized_password},
                headers,
            )
            self._user_id = response["data"]["appId"]
            _LOGGER.info("Successfully logged in to AC Infinity API")
            return True
        except ACInfinityAuthError:
            _LOGGER.error("Authentication failed - check email and password")
            raise
        except Exception as e:
            _LOGGER.error(f"Login failed: {e}")
            raise ACInfinityConnectionError(f"Failed to connect: {e}")

    def is_logged_in(self) -> bool:
        """Check if client is logged in."""
        return self._user_id is not None

    async def get_controllers(self) -> list[dict[str, Any]]:
        """
        Get all controllers associated with the account.
        
        Returns:
            List of controller data dictionaries
        """
        if not self.is_logged_in():
            raise ACInfinityClientError("Not logged in")

        headers = self._create_headers(use_auth_token=True)
        body = await self._post(
            API_URL_GET_DEVICE_INFO_LIST_ALL,
            {"userId": self._user_id},
            headers,
        )
        return body["data"]

    async def get_device_settings(self, controller_id: str | int, device_port: int) -> dict[str, Any]:
        """
        Get settings for a specific device port.
        
        Args:
            controller_id: Controller device ID
            device_port: Port number on the controller
            
        Returns:
            Device settings dictionary
        """
        if not self.is_logged_in():
            raise ACInfinityClientError("Not logged in")

        headers = self._create_headers(use_auth_token=True)
        body = await self._post(
            API_URL_GET_DEV_MODE_SETTING,
            {"devId": controller_id, "port": device_port},
            headers,
        )
        return body["data"]

    async def set_device_speed(
        self,
        controller_id: str | int,
        device_port: int,
        speed: int,
        is_ai_controller: bool = False
    ) -> None:
        """
        Set the fan speed for a device.
        
        Args:
            controller_id: Controller device ID
            device_port: Port number on the controller
            speed: Speed level (0-10)
            is_ai_controller: Whether this is an AI controller
        """
        if speed < 0 or speed > 10:
            raise ValueError("Speed must be between 0 and 10")

        key_values = {DeviceControlKey.ON_SPEED: speed}
        
        if is_ai_controller:
            await self._update_ai_device(controller_id, device_port, key_values)
        else:
            await self._update_device_controls(controller_id, device_port, key_values)

    async def set_device_mode(
        self,
        controller_id: str | int,
        device_port: int,
        mode: int,
        is_ai_controller: bool = False
    ) -> None:
        """
        Set the operating mode for a device.
        
        Args:
            controller_id: Controller device ID
            device_port: Port number on the controller
            mode: Mode type (AtType constant)
            is_ai_controller: Whether this is an AI controller
        """
        key_values = {DeviceControlKey.AT_TYPE: mode}
        
        if is_ai_controller:
            await self._update_ai_device(controller_id, device_port, key_values)
        else:
            await self._update_device_controls(controller_id, device_port, key_values)

    async def _update_device_controls(
        self,
        controller_id: str | int,
        device_port: int,
        key_values: dict[str, Any]
    ) -> None:
        """Update device controls for non-AI controllers."""
        if not self.is_logged_in():
            raise ACInfinityClientError("Not logged in")

        headers = self._create_headers(use_auth_token=True)
        
        # Get existing values first
        body = await self._post(
            API_URL_GET_DEV_MODE_SETTING,
            {"devId": controller_id, "port": device_port},
            headers,
        )
        existing_values = body["data"]
        
        # Merge with new values
        updated = self._transfer_values(key_values, existing_values)
        
        await self._post(f"{API_URL_ADD_DEV_MODE}?{urlencode(updated)}", None, headers)

    async def _update_ai_device(
        self,
        controller_id: str | int,
        device_port: int,
        key_values: dict[str, Any]
    ) -> None:
        """Update device controls for AI controllers."""
        if not self.is_logged_in():
            raise ACInfinityClientError("Not logged in")

        _LOGGER.info(f"Updating AI device: controller={controller_id}, port={device_port}, values={key_values}")
        
        headers = self._create_headers(use_auth_token=True, use_min_version=True)
        
        # Get existing values
        body = await self._post(
            API_URL_GET_DEV_MODE_SETTING,
            {"devId": controller_id, "port": device_port},
            headers,
        )
        existing_values = body["data"]
        
        # Helper to get value or default, handling None
        def get_val(key, default=0):
            val = existing_values.get(key)
            return val if val is not None else default
        
        # Build update payload with required fields
        update_payload = {
            "devId": str(controller_id),
            "port": device_port,
            "externalPort": get_val("externalPort", device_port),
            "atType": get_val("atType", 2),  # Default to ON mode
            "onSpead": get_val("onSpead", 0),
            "offSpead": get_val("offSpead", 0),
            "onSelfSpead": get_val("onSelfSpead", 0),
            "surplus": get_val("surplus", 0),
            "modeType": get_val("modeType", 0),
            "settingMode": get_val("settingMode", 0),
            "masterPort": get_val("masterPort", 0),
            "subDeviceType": get_val("subDeviceType", 0),
            "subDeviceId": get_val("subDeviceId", 0),
            "loadType": get_val("loadType", 0),
            "powerState": get_val("powerState", 0),
            "loadState": get_val("loadState", 0),
            "speak": get_val("speak", 0),
        }
        
        # Apply the new values
        for key, value in key_values.items():
            if value is not None:
                update_payload[key] = value
        
        # Track if we need to restore schedule mode after speed change
        was_in_schedule_mode = False
        
        # Always update all speed-related fields for consistency
        if DeviceControlKey.ON_SPEED in key_values:
            speed = key_values[DeviceControlKey.ON_SPEED]
            update_payload["onSelfSpead"] = speed
            update_payload["speak"] = speed  # Current active speed
            # If in Schedule mode (7), temporarily switch to On mode (2) for manual control
            if update_payload.get("atType") == 7:
                _LOGGER.info("Device in Schedule mode, temporarily switching to On mode")
                update_payload["atType"] = 2  # On mode
                was_in_schedule_mode = True
        
        # Set mode and setting ID string based on at_type
        at_type = update_payload.get("atType", AtType.ON)
        mode_setting_id = self._get_mode_setting_id(at_type)
        update_payload["modeAndSettingIdStr"] = mode_setting_id
        
        url = f"{API_URL_MODE_AND_SETTINGS}?{urlencode(update_payload)}"
        _LOGGER.info(f"Sending AI device update: {update_payload}")
        await self._put(url, headers)
        _LOGGER.info(f"AI device update successful")
        
        # If we temporarily switched from Schedule mode, switch back
        if was_in_schedule_mode:
            _LOGGER.info("Restoring Schedule mode after speed change")
            # Build restore payload - use the new speed values but restore Schedule mode
            restore_payload = update_payload.copy()
            restore_payload["atType"] = AtType.SCHEDULE  # 7
            restore_payload["modeAndSettingIdStr"] = self._get_mode_setting_id(AtType.SCHEDULE)
            
            restore_url = f"{API_URL_MODE_AND_SETTINGS}?{urlencode(restore_payload)}"
            await self._put(restore_url, headers)
            _LOGGER.info("Schedule mode restored successfully")

    def _get_mode_setting_id(self, at_type: int) -> str:
        """Get the mode and setting ID string for a given mode type."""
        mode_ids = {
            AtType.OFF: "[16,17]",
            AtType.ON: "[16,18]",
            AtType.AUTO: "[112,16,19,32,98,99]",
            AtType.TIMER_TO_ON: "[16,20,21]",
            AtType.TIMER_TO_OFF: "[16,20,21]",
            AtType.CYCLE: "[16,22,23,40]",
            AtType.SCHEDULE: "[16,22,23,40]",
            AtType.VPD: "[16,81,32,98,99]",
        }
        return mode_ids.get(at_type, "[16,17]")

    @staticmethod
    def _transfer_values(new_values: dict, existing_values: dict) -> dict:
        """Merge new values with existing values."""
        updated = existing_values.copy()
        for key, value in new_values.items():
            if value is None:
                updated[key] = 0
            elif isinstance(value, (dict, list)):
                updated[key] = json.dumps(value)
            elif isinstance(value, bool):
                updated[key] = str(value).lower()
            else:
                updated[key] = value
        return updated

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(raise_for_status=False)
        return self._session

    async def _post(self, path: str, post_data: Optional[dict], headers: dict) -> dict:
        """Make a POST request to the API."""
        session = await self._get_session()
        try:
            async with async_timeout.timeout(15):
                async with session.post(
                    f"{self._host}{path}",
                    data=post_data,
                    headers=headers
                ) as response:
                    if response.status != 200:
                        raise ACInfinityConnectionError(f"HTTP {response.status}")
                    
                    body = await response.json()
                    if body["code"] != 200:
                        if path == API_URL_LOGIN:
                            raise ACInfinityAuthError("Invalid credentials")
                        raise ACInfinityClientError(f"API error: {body}")
                    
                    return body
        except aiohttp.ClientError as e:
            raise ACInfinityConnectionError(f"Connection error: {e}")

    async def _put(self, path: str, headers: dict) -> dict:
        """Make a PUT request to the API."""
        session = await self._get_session()
        try:
            async with async_timeout.timeout(15):
                async with session.put(f"{self._host}{path}", headers=headers) as response:
                    if response.status != 200:
                        raise ACInfinityConnectionError(f"HTTP {response.status}")
                    
                    body = await response.json()
                    if body["code"] != 200:
                        raise ACInfinityClientError(f"API error: {body}")
                    
                    return body
        except aiohttp.ClientError as e:
            raise ACInfinityConnectionError(f"Connection error: {e}")

    def _create_headers(self, use_auth_token: bool, use_min_version: bool = False) -> dict:
        """Create headers for API requests."""
        headers = {
            "User-Agent": "okhttp/4.12.0",
        }
        
        if use_auth_token and self._user_id:
            headers["token"] = self._user_id
        
        if use_min_version:
            headers["minversion"] = "3.5"
        
        return headers

