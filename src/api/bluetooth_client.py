"""Bluetooth client for AC Infinity Controller 69 Pro."""

import asyncio
import logging
import struct
from collections import namedtuple
from typing import Optional

import crccheck.crc
from bleak import BleakClient, BleakScanner
from tenacity import retry, stop_after_delay, wait_exponential, before_sleep_log

from .constants import BLE_UUID_READ, BLE_UUID_WRITE

_LOGGER = logging.getLogger(__name__)

# Binary data definitions for parsing sensor data
BinDef = namedtuple('BinDef', ('fmt', 'byte_range', 'transform'))

BINARY_DEFINITIONS = {
    'temperature_c': BinDef(
        fmt='>H',
        byte_range=slice(8, 10),
        transform=lambda val: float(val) / 100.0
    ),
    'temperature_f': BinDef(
        fmt='>H',
        byte_range=slice(8, 10),
        transform=lambda val: (((float(val) / 100.0) * 9.0) / 5.0) + 32.0
    ),
    'humidity': BinDef(
        fmt='>H',
        byte_range=slice(10, 12),
        transform=lambda val: float(val) / 100.0
    ),
    'vpd_kpa': BinDef(
        fmt='>H',
        byte_range=slice(12, 14),
        transform=lambda val: float(val) / 100.0
    ),
}


class ACInfinityBluetoothError(Exception):
    """Base exception for Bluetooth client errors."""
    pass


class ACInfinityBluetoothClient:
    """Bluetooth client for AC Infinity Controller 69 Pro."""

    def __init__(self, mac_address: str) -> None:
        """
        Initialize the Bluetooth client.
        
        Args:
            mac_address: MAC address of the controller (e.g., "DE:AD:BE:EF:CA:FE")
        """
        self._mac_address = mac_address.upper()
        self._client: Optional[BleakClient] = None

    @staticmethod
    async def discover_devices(timeout: float = 10.0) -> list[dict]:
        """
        Discover AC Infinity Bluetooth devices.
        
        Args:
            timeout: Discovery timeout in seconds
            
        Returns:
            List of discovered devices with name and address
        """
        _LOGGER.info(f"Scanning for Bluetooth devices for {timeout} seconds...")
        devices = await BleakScanner.discover(timeout=timeout)
        
        ac_infinity_devices = []
        for device in devices:
            # AC Infinity controllers are marked with "ACI-" prefix
            if device.name and device.name.startswith("ACI-"):
                ac_infinity_devices.append({
                    "name": device.name,
                    "address": device.address,
                    "rssi": getattr(device, "rssi", None),
                })
                _LOGGER.info(f"Found AC Infinity device: {device.name} ({device.address})")
        
        return ac_infinity_devices

    @retry(
        wait=wait_exponential(multiplier=1, min=1, max=10),
        stop=stop_after_delay(60),
        before_sleep=before_sleep_log(_LOGGER, logging.WARNING)
    )
    async def get_sensor_data(self) -> dict[str, float]:
        """
        Get sensor data from the controller.
        
        Returns:
            Dictionary with temperature_c, temperature_f, humidity, vpd_kpa
        """
        # First discover devices to ensure Bluetooth is ready
        await BleakScanner.discover(timeout=5.0)
        
        async with BleakClient(self._mac_address) as client:
            queue = asyncio.Queue()
            
            async def callback_handler(sender, data):
                _LOGGER.debug(f"Received data: {data.hex()}")
                if len(data) == 34:
                    await queue.put(data)
                    await client.stop_notify(BLE_UUID_READ)
                else:
                    _LOGGER.debug(f"Ignored data of length {len(data)}")
            
            await client.start_notify(BLE_UUID_READ, callback_handler)
            
            try:
                data = await asyncio.wait_for(queue.get(), timeout=30.0)
            except asyncio.TimeoutError:
                raise ACInfinityBluetoothError("Timeout waiting for sensor data")
            
            return {
                name: bindef.transform(struct.unpack(bindef.fmt, data[bindef.byte_range])[0])
                for name, bindef in BINARY_DEFINITIONS.items()
            }

    @retry(
        wait=wait_exponential(multiplier=1, min=1, max=10),
        stop=stop_after_delay(60),
        before_sleep=before_sleep_log(_LOGGER, logging.WARNING)
    )
    async def set_fan_speed(self, speed: int) -> None:
        """
        Set the fan speed.
        
        Args:
            speed: Speed level (0-10)
        """
        if speed < 0 or speed > 10:
            raise ValueError("Speed must be between 0 and 10")
        
        # First discover devices
        await BleakScanner.discover(timeout=5.0)
        
        client = BleakClient(self._mac_address)
        await client.connect()
        
        try:
            # Build the command packet
            # Magic values from reverse engineering
            # https://community.home-assistant.io/t/ac-infinity-bluetooth-69-pro-controllers-successful/514068/8
            aciuni = bytes.fromhex("a5000008013bb191")
            header = bytes.fromhex("00031001")
            power = bytes.fromhex("0212")
            direction = bytes.fromhex("01")
            params = bytes.fromhex("ff01")
            
            # Calculate CRC
            crc = crccheck.crc.Crc16CcittFalse()
            crc.process(header)
            crc.process(power)
            crc.process(direction)
            crc.process(bytes([speed]))
            crc.process(params)
            
            # Build final command
            data = aciuni + header + power + direction + bytes([speed]) + params + crc.finalbytes()
            
            _LOGGER.debug(f"Sending command: {data.hex()}")
            await client.write_gatt_char(BLE_UUID_WRITE, data)
            _LOGGER.info(f"Set fan speed to {speed}")
            
        finally:
            await client.disconnect()

    async def connect(self) -> bool:
        """
        Test connection to the device.
        
        Returns:
            True if connection successful
        """
        try:
            await BleakScanner.discover(timeout=5.0)
            async with BleakClient(self._mac_address) as client:
                return client.is_connected
        except Exception as e:
            _LOGGER.error(f"Connection failed: {e}")
            return False

    @property
    def mac_address(self) -> str:
        """Get the MAC address."""
        return self._mac_address

