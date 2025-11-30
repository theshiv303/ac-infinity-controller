"""Constants for AC Infinity API communication."""

# API Host
API_HOST = "http://www.acinfinityserver.com"

# API Endpoints
API_URL_LOGIN = "/api/user/appUserLogin"
API_URL_GET_DEVICE_INFO_LIST_ALL = "/api/user/devInfoListAll"
API_URL_GET_DEV_MODE_SETTING = "/api/dev/getdevModeSettingList"
API_URL_ADD_DEV_MODE = "/api/dev/addDevMode"
API_URL_MODE_AND_SETTINGS = "/api/dev/modeAndSetting"
API_URL_GET_DEV_SETTING = "/api/dev/getDevSetting"
API_URL_UPDATE_ADV_SETTING = "/api/dev/updateAdvSetting"

# Bluetooth UUIDs for Controller 69 Pro
BLE_UUID_READ = "70d51002-2c7f-4e75-ae8a-d758951ce4e0"
BLE_UUID_WRITE = "70d51001-2c7f-4e75-ae8a-d758951ce4e0"


class ControllerType:
    """Controller type identifiers."""
    UIS_69_PRO = 11
    UIS_69_PRO_PLUS = 18
    UIS_89_AI_PLUS = 20
    UIS_OUTLET_AI = 21
    UIS_OUTLET_AI_PLUS = 22


AI_CONTROLLER_TYPES = frozenset({
    ControllerType.UIS_89_AI_PLUS,
    ControllerType.UIS_OUTLET_AI,
    ControllerType.UIS_OUTLET_AI_PLUS
})


class AtType:
    """Device mode types."""
    OFF = 1
    ON = 2
    AUTO = 3
    TIMER_TO_ON = 4
    TIMER_TO_OFF = 5
    CYCLE = 6
    SCHEDULE = 7
    VPD = 8


class ControllerPropertyKey:
    """Property keys for controller data."""
    DEVICE_ID = "devId"
    DEVICE_NAME = "devName"
    DEVICE_CODE = "devCode"
    MAC_ADDR = "devMacAddr"
    DEVICE_INFO = "deviceInfo"
    PORTS = "ports"
    HW_VERSION = "hardwareVersion"
    SW_VERSION = "firmwareVersion"
    DEVICE_TYPE = "devType"
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    VPD = "vpdnums"
    ONLINE = "online"
    TIME_ZONE = "zoneId"
    SENSORS = "sensors"
    PORT_COUNT = "devPortCount"


class DevicePropertyKey:
    """Property keys for device port data."""
    PORT = "port"
    NAME = "portName"
    SPEAK = "speak"
    ONLINE = "online"
    STATE = "loadState"
    REMAINING_TIME = "remainTime"


class LoadType:
    """Device load types - what's connected to each port."""
    FAN = 1           # Inline fan, clip fan, etc.
    LIGHT = 2         # Grow light
    HUMIDIFIER = 3    # Humidifier
    DEHUMIDIFIER = 4  # Dehumidifier
    HEATER = 5        # Heater
    AC = 6            # Air conditioner
    PUMP = 7          # Water pump
    OTHER = 0         # Generic/other device


# Device type info: (name, icon, unit_label)
LOAD_TYPE_INFO = {
    LoadType.FAN: ("Fan Speed", "🌀", "/10"),
    LoadType.LIGHT: ("Light", "💡", "%"),
    LoadType.HUMIDIFIER: ("Humidifier", "💨", "/10"),
    LoadType.DEHUMIDIFIER: ("Dehumidifier", "🌬️", "/10"),
    LoadType.HEATER: ("Heater", "🔥", "/10"),
    LoadType.AC: ("AC", "❄️", "/10"),
    LoadType.PUMP: ("Pump", "💧", "/10"),
    LoadType.OTHER: ("Device", "⚡", "/10"),
}


def get_load_type_info(load_type: int) -> tuple:
    """Get device info (name, icon, unit) based on load type."""
    return LOAD_TYPE_INFO.get(load_type, LOAD_TYPE_INFO[LoadType.OTHER])


class DeviceControlKey:
    """Control keys for device settings."""
    DEV_ID = "devId"
    ON_SPEED = "onSpead"
    OFF_SPEED = "offSpead"
    AT_TYPE = "atType"
    POWER_STATE = "powerState"
    LOAD_STATE = "loadState"
    LOAD_TYPE = "loadType"
    TEMPERATURE = "temperature"          # Celsius value (multiplied by 100)
    TEMPERATURE_F = "temperatureF"        # Fahrenheit value (multiplied by 100)
    HUMIDITY = "humidity"
    VPD_NUMS = "vpdnums"
    AUTO_TEMP_HIGH_TRIGGER = "devHt"
    AUTO_TEMP_HIGH_ENABLED = "activeHt"
    AUTO_TEMP_LOW_TRIGGER = "devLt"
    AUTO_TEMP_LOW_ENABLED = "activeLt"
    AUTO_TEMP_HIGH_TRIGGER_F = "devHtf"   # Fahrenheit high trigger
    AUTO_TEMP_LOW_TRIGGER_F = "devLtf"    # Fahrenheit low trigger
    AUTO_HUMIDITY_HIGH_TRIGGER = "devHh"
    AUTO_HUMIDITY_HIGH_ENABLED = "activeHh"
    AUTO_HUMIDITY_LOW_TRIGGER = "devLh"
    AUTO_HUMIDITY_LOW_ENABLED = "activeLh"
    DEV_SETTING = "devSetting"
    TARGET_TEMP = "targetTemp"
    TARGET_TEMP_F = "targetTempF"
    TARGET_HUMI = "targetHumi"
    TARGET_VPD = "targetVpd"


class SensorPropertyKey:
    """Property keys for sensor data."""
    ACCESS_PORT = "accessPort"
    SENSOR_TYPE = "sensorType"
    SENSOR_UNIT = "sensorUnit"
    SENSOR_PRECISION = "sensorPrecision"
    SENSOR_DATA = "sensorData"


class SensorType:
    """Sensor type identifiers."""
    PROBE_TEMPERATURE_F = 0
    PROBE_TEMPERATURE_C = 1
    PROBE_HUMIDITY = 2
    PROBE_VPD = 3
    CONTROLLER_TEMPERATURE_F = 4
    CONTROLLER_TEMPERATURE_C = 5
    CONTROLLER_HUMIDITY = 6
    CONTROLLER_VPD = 7
    SOIL = 10
    CO2 = 11
    LIGHT = 12
    WATER = 20


def get_controller_model_name(device_type: int) -> str:
    """Get human-readable model name from device type."""
    models = {
        ControllerType.UIS_69_PRO: "Controller 69 Pro (CTR69P)",
        ControllerType.UIS_69_PRO_PLUS: "Controller 69 Pro+ (CTR69Q)",
        ControllerType.UIS_89_AI_PLUS: "Controller AI+ (CTR89Q)",
        ControllerType.UIS_OUTLET_AI: "Outlet Controller AI (AC-ADA4)",
        ControllerType.UIS_OUTLET_AI_PLUS: "Outlet Controller AI+ (AC-ADA8)",
    }
    return models.get(device_type, f"Unknown Controller (Type {device_type})")


def get_mode_name(at_type: int) -> str:
    """Get human-readable mode name from at_type."""
    modes = {
        AtType.OFF: "Off",
        AtType.ON: "On",
        AtType.AUTO: "Auto",
        AtType.TIMER_TO_ON: "Timer to On",
        AtType.TIMER_TO_OFF: "Timer to Off",
        AtType.CYCLE: "Cycle",
        AtType.SCHEDULE: "Schedule",
        AtType.VPD: "VPD",
    }
    return modes.get(at_type, f"Unknown Mode ({at_type})")

