"""Main application window for AC Infinity Controller GUI."""

import asyncio
import logging
import math
import threading
from datetime import datetime
from typing import Optional, Any

import customtkinter as ctk

from .theme import COLORS, FONTS, configure_theme, create_styled_button, create_card_frame
from .components import (
    DeviceCard,
    SensorDisplay,
    SpeedControl,
    ModeSelector,
    StatusBar,
    LoginDialog,
)
from ..api.wifi_client import ACInfinityWiFiClient, ACInfinityClientError, ACInfinityAuthError
from ..api.bluetooth_client import ACInfinityBluetoothClient
from ..api.constants import (
    ControllerPropertyKey,
    DevicePropertyKey,
    DeviceControlKey,
    SensorPropertyKey,
    SensorType,
    LoadType,
    AI_CONTROLLER_TYPES,
    get_controller_model_name,
    get_mode_name,
    get_load_type_info,
)
from ..utils.credentials import CredentialManager

_LOGGER = logging.getLogger(__name__)


class ACInfinityApp(ctk.CTk):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        configure_theme()
        
        self.title("AC Infinity Controller")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        self.configure(fg_color=COLORS["bg_dark"])
        
        # State
        self._wifi_client: Optional[ACInfinityWiFiClient] = None
        self._bluetooth_client: Optional[ACInfinityBluetoothClient] = None
        self._controllers: list[dict] = []
        self._selected_controller: Optional[dict] = None
        self._selected_device_port: int = 1
        self._device_settings: dict = {}
        self._is_refreshing = False
        self._async_loop: Optional[asyncio.AbstractEventLoop] = None
        
        # Start async event loop in background thread
        self._start_async_loop()
        
        # Build UI
        self._build_ui()
        
        # Set up periodic refresh
        self._schedule_refresh()
        
        # Auto-login if saved credentials exist
        self._try_auto_login()
    
    def _start_async_loop(self):
        """Start asyncio event loop in background thread."""
        def run_loop():
            self._async_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._async_loop)
            self._async_loop.run_forever()
        
        thread = threading.Thread(target=run_loop, daemon=True)
        thread.start()
        
        # Wait for loop to start
        while self._async_loop is None:
            pass
    
    def _run_async(self, coro):
        """Run an async coroutine from the main thread."""
        if self._async_loop:
            future = asyncio.run_coroutine_threadsafe(coro, self._async_loop)
            return future
        return None
    
    def _build_ui(self):
        """Build the main UI layout."""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header
        self._build_header()
        
        # Sidebar
        self._build_sidebar()
        
        # Main content
        self._build_main_content()
        
        # Status bar
        self._build_status_bar()
    
    def _build_header(self):
        """Build the header section."""
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_medium"], height=70)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(1, weight=1)
        header.grid_propagate(False)
        
        # Logo/Title
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=24, pady=16)
        
        logo = ctk.CTkLabel(
            title_frame,
            text="◈",
            font=("Segoe UI", 28),
            text_color=COLORS["primary"]
        )
        logo.pack(side="left", padx=(0, 12))
        
        title = ctk.CTkLabel(
            title_frame,
            text="AC INFINITY",
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"]
        )
        title.pack(side="left")
        
        subtitle = ctk.CTkLabel(
            title_frame,
            text="CONTROLLER",
            font=FONTS["heading_sm"],
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(side="left", padx=(8, 0), pady=(4, 0))
        
        # Connection buttons
        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.grid(row=0, column=1, sticky="e", padx=24, pady=16)
        
        self.wifi_btn = create_styled_button(
            btn_frame,
            text="📶 Wi-Fi Login",
            command=self._show_login_dialog,
            style="secondary",
            width=130
        )
        self.wifi_btn.pack(side="left", padx=(0, 8))
        
        self.bluetooth_btn = create_styled_button(
            btn_frame,
            text="🔵 Bluetooth",
            command=self._scan_bluetooth,
            style="secondary",
            width=130
        )
        self.bluetooth_btn.pack(side="left", padx=(0, 8))
        
        self.refresh_btn = create_styled_button(
            btn_frame,
            text="↻ Refresh",
            command=self._refresh_data,
            style="primary",
            width=100
        )
        self.refresh_btn.pack(side="left")
    
    def _build_sidebar(self):
        """Build the sidebar with device list."""
        sidebar = ctk.CTkFrame(self, fg_color=COLORS["bg_medium"], width=320)
        sidebar.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=16)
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(1, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)
        
        # Sidebar header
        header = ctk.CTkFrame(sidebar, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        
        ctk.CTkLabel(
            header,
            text="CONTROLLERS",
            font=FONTS["heading_sm"],
            text_color=COLORS["text_secondary"]
        ).pack(side="left")
        
        self.device_count_label = ctk.CTkLabel(
            header,
            text="0 devices",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        )
        self.device_count_label.pack(side="right")
        
        # Scrollable device list
        self.device_list = ctk.CTkScrollableFrame(
            sidebar,
            fg_color="transparent",
            scrollbar_button_color=COLORS["bg_light"],
            scrollbar_button_hover_color=COLORS["bg_hover"]
        )
        self.device_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 16))
        self.device_list.grid_columnconfigure(0, weight=1)
        
        # Empty state
        self.empty_state = ctk.CTkLabel(
            self.device_list,
            text="No controllers found\n\nConnect via Wi-Fi or Bluetooth\nto discover your devices",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            justify="center"
        )
        self.empty_state.grid(row=0, column=0, pady=40)
    
    def _build_main_content(self):
        """Build the main content area."""
        self.main_content = ctk.CTkFrame(self, fg_color="transparent")
        self.main_content.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=16)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(1, weight=1)
        
        # Welcome/empty state
        self.welcome_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.welcome_frame.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.welcome_frame.grid_columnconfigure(0, weight=1)
        self.welcome_frame.grid_rowconfigure(0, weight=1)
        
        welcome_card = create_card_frame(self.welcome_frame)
        welcome_card.grid(row=0, column=0, padx=100, pady=100)
        
        ctk.CTkLabel(
            welcome_card,
            text="🌱",
            font=("Segoe UI Emoji", 48)
        ).pack(pady=(40, 16))
        
        ctk.CTkLabel(
            welcome_card,
            text="Welcome to AC Infinity Controller",
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"]
        ).pack(pady=(0, 8))
        
        ctk.CTkLabel(
            welcome_card,
            text="Connect to your AC Infinity account or scan for\nBluetooth devices to get started.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            justify="center"
        ).pack(pady=(0, 32))
        
        btn_frame = ctk.CTkFrame(welcome_card, fg_color="transparent")
        btn_frame.pack(pady=(0, 40))
        
        create_styled_button(
            btn_frame,
            text="📶 Connect Wi-Fi",
            command=self._show_login_dialog,
            style="primary",
            width=160,
            height=44
        ).pack(side="left", padx=(0, 12))
        
        create_styled_button(
            btn_frame,
            text="🔵 Scan Bluetooth",
            command=self._scan_bluetooth,
            style="secondary",
            width=160,
            height=44
        ).pack(side="left")
        
        # Device detail view (hidden initially)
        self.detail_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        
        # Build detail view components
        self._build_detail_view()
    
    def _build_detail_view(self):
        """Build the device detail view."""
        self.detail_frame.grid_columnconfigure((0, 1), weight=1)
        self.detail_frame.grid_rowconfigure(2, weight=1)
        
        # Device header
        header = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        
        self.device_name_label = ctk.CTkLabel(
            header,
            text="Controller Name",
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"]
        )
        self.device_name_label.pack(side="left")
        
        self.device_status_label = ctk.CTkLabel(
            header,
            text="● Online",
            font=FONTS["body"],
            text_color=COLORS["success"]
        )
        self.device_status_label.pack(side="left", padx=(16, 0))
        
        self.device_model_label = ctk.CTkLabel(
            header,
            text="Model",
            font=FONTS["body"],
            text_color=COLORS["text_muted"]
        )
        self.device_model_label.pack(side="right")
        
        # Sensor displays
        sensors_frame = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        sensors_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        sensors_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        self.temp_display = SensorDisplay(
            sensors_frame,
            title="Temperature",
            icon="🌡️",
            color=COLORS["temperature"]
        )
        self.temp_display.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        
        self.humidity_display = SensorDisplay(
            sensors_frame,
            title="Humidity",
            icon="💧",
            color=COLORS["humidity"]
        )
        self.humidity_display.grid(row=0, column=1, sticky="ew", padx=8)
        
        self.vpd_display = SensorDisplay(
            sensors_frame,
            title="VPD",
            icon="🌿",
            color=COLORS["vpd"]
        )
        self.vpd_display.grid(row=0, column=2, sticky="ew", padx=8)
        
        self.fan_display = SensorDisplay(
            sensors_frame,
            title="Fan Speed",
            icon="🌀",
            color=COLORS["fan"]
        )
        self.fan_display.grid(row=0, column=3, sticky="ew", padx=(8, 0))
        
        # Controls section
        controls_frame = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        controls_frame.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
        controls_frame.grid_columnconfigure(0, weight=1)
        
        # Port selector
        port_frame = create_card_frame(controls_frame)
        port_frame.pack(fill="x", pady=(0, 16))
        
        ctk.CTkLabel(
            port_frame,
            text="DEVICE PORT",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", padx=20, pady=(16, 8))
        
        self.port_selector = ctk.CTkSegmentedButton(
            port_frame,
            values=["Port 1", "Port 2", "Port 3", "Port 4"],
            command=self._on_port_change,
            font=FONTS["body"],
            fg_color=COLORS["bg_light"],
            selected_color=COLORS["primary"],
            selected_hover_color=COLORS["primary_hover"],
            unselected_color=COLORS["bg_light"],
            unselected_hover_color=COLORS["bg_hover"],
            text_color=COLORS["text_primary"],
            text_color_disabled=COLORS["text_muted"]
        )
        self.port_selector.pack(fill="x", padx=20, pady=(0, 8))
        self.port_selector.set("Port 1")
        
        # Port status indicator
        self.port_status_frame = ctk.CTkFrame(port_frame, fg_color="transparent")
        self.port_status_frame.pack(fill="x", padx=20, pady=(0, 16))
        
        self.port_status_dot = ctk.CTkLabel(
            self.port_status_frame,
            text="●",
            font=("Segoe UI", 14),
            text_color=COLORS["text_muted"]
        )
        self.port_status_dot.pack(side="left")
        
        self.port_status_label = ctk.CTkLabel(
            self.port_status_frame,
            text="Off",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"]
        )
        self.port_status_label.pack(side="left", padx=(8, 0))
        
        self.port_mode_label = ctk.CTkLabel(
            self.port_status_frame,
            text="",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        )
        self.port_mode_label.pack(side="right")
        
        # Speed control
        self.speed_control = SpeedControl(
            controls_frame,
            title="Fan Speed",
            on_change=self._on_speed_change
        )
        self.speed_control.pack(fill="x", pady=(0, 16))
        
        # Mode selector
        self.mode_selector = ModeSelector(
            controls_frame,
            on_mode_change=self._on_mode_change
        )
        self.mode_selector.pack(fill="x")
        
        # Info/settings section
        info_frame = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        info_frame.grid(row=2, column=1, sticky="nsew", padx=(8, 0))
        info_frame.grid_columnconfigure(0, weight=1)
        
        # Device info card
        info_card = create_card_frame(info_frame)
        info_card.pack(fill="x", pady=(0, 16))
        
        ctk.CTkLabel(
            info_card,
            text="DEVICE INFORMATION",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", padx=20, pady=(16, 12))
        
        self.info_content = ctk.CTkFrame(info_card, fg_color="transparent")
        self.info_content.pack(fill="x", padx=20, pady=(0, 16))
        
        # Auto settings card
        auto_card = create_card_frame(info_frame)
        auto_card.pack(fill="x")
        
        ctk.CTkLabel(
            auto_card,
            text="AUTO MODE SETTINGS",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", padx=20, pady=(16, 12))
        
        self.auto_content = ctk.CTkFrame(auto_card, fg_color="transparent")
        self.auto_content.pack(fill="x", padx=20, pady=(0, 16))
        
        # Temperature triggers
        self._create_info_row(self.auto_content, "High Temp Trigger", "--°F", "temp_high")
        self._create_info_row(self.auto_content, "Low Temp Trigger", "--°F", "temp_low")
        self._create_info_row(self.auto_content, "High Humidity Trigger", "--%", "hum_high")
        self._create_info_row(self.auto_content, "Low Humidity Trigger", "--%", "hum_low")
    
    def _create_info_row(self, parent, label: str, value: str, key: str):
        """Create an info row with label and value."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)
        
        ctk.CTkLabel(
            row,
            text=label,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"]
        ).pack(side="left")
        
        value_label = ctk.CTkLabel(
            row,
            text=value,
            font=FONTS["mono"],
            text_color=COLORS["text_primary"]
        )
        value_label.pack(side="right")
        
        # Store reference
        setattr(self, f"info_{key}", value_label)
    
    def _build_status_bar(self):
        """Build the status bar."""
        self.status_bar = StatusBar(self)
        self.status_bar.grid(row=2, column=0, columnspan=2, sticky="ew")
    
    def _try_auto_login(self):
        """Attempt to auto-login using saved credentials."""
        saved_creds = CredentialManager.load_credentials()
        if saved_creds:
            email, password = saved_creds
            self.status_bar.set_status(f"Auto-connecting as {email}...", "info")
            # Delay slightly to ensure UI is fully loaded
            self.after(500, lambda: self._do_wifi_login(email, password, remember=True))
    
    def _show_login_dialog(self):
        """Show the Wi-Fi login dialog."""
        # Load saved credentials if available
        saved_email = None
        saved_password = None
        saved_creds = CredentialManager.load_credentials()
        if saved_creds:
            saved_email, saved_password = saved_creds
        
        LoginDialog(
            self, 
            self._do_wifi_login,
            saved_email=saved_email,
            saved_password=saved_password
        )
    
    def _do_wifi_login(self, email: str, password: str, remember: bool = False):
        """Perform Wi-Fi login."""
        self.status_bar.set_status("Connecting to AC Infinity...", "info")
        
        # Save or clear credentials based on remember checkbox
        if remember:
            if CredentialManager.save_credentials(email, password):
                _LOGGER.info("Credentials saved to Windows Credential Manager")
        else:
            CredentialManager.delete_credentials()
        
        async def login():
            try:
                self._wifi_client = ACInfinityWiFiClient(email, password)
                await self._wifi_client.login()
                controllers = await self._wifi_client.get_controllers()
                return controllers
            except ACInfinityAuthError:
                return "auth_error"
            except ACInfinityClientError as e:
                return f"error:{e}"
        
        def on_complete(future):
            try:
                result = future.result()
                if result == "auth_error":
                    # Clear saved credentials on auth failure
                    CredentialManager.delete_credentials()
                    self.after(0, lambda: self.status_bar.set_status(
                        "Authentication failed - check credentials", "error"
                    ))
                elif isinstance(result, str) and result.startswith("error:"):
                    self.after(0, lambda: self.status_bar.set_status(
                        f"Connection failed: {result[6:]}", "error"
                    ))
                else:
                    self._controllers = result
                    self.after(0, self._update_device_list)
                    self.after(0, lambda: self.status_bar.set_status(
                        f"Connected - {len(result)} controller(s) found", "success"
                    ))
            except Exception as e:
                error_msg = str(e)
                self.after(0, lambda msg=error_msg: self.status_bar.set_status(
                    f"Error: {msg}", "error"
                ))
        
        future = self._run_async(login())
        if future:
            future.add_done_callback(on_complete)
    
    def _scan_bluetooth(self):
        """Scan for Bluetooth devices."""
        self.status_bar.set_status("Scanning for Bluetooth devices...", "info")
        
        async def scan():
            devices = await ACInfinityBluetoothClient.discover_devices(timeout=10.0)
            return devices
        
        def on_complete(future):
            try:
                devices = future.result()
                if devices:
                    # Add Bluetooth devices as controllers
                    for device in devices:
                        bt_controller = {
                            ControllerPropertyKey.DEVICE_ID: device["address"],
                            ControllerPropertyKey.DEVICE_NAME: device["name"],
                            ControllerPropertyKey.MAC_ADDR: device["address"],
                            ControllerPropertyKey.DEVICE_TYPE: 11,  # Controller 69 Pro
                            ControllerPropertyKey.ONLINE: 1,
                            "_bluetooth": True,
                            ControllerPropertyKey.DEVICE_INFO: {
                                ControllerPropertyKey.PORTS: [
                                    {DevicePropertyKey.PORT: 1, DevicePropertyKey.NAME: "Port 1"}
                                ]
                            }
                        }
                        # Check if already exists
                        exists = any(
                            c.get(ControllerPropertyKey.MAC_ADDR) == device["address"]
                            for c in self._controllers
                        )
                        if not exists:
                            self._controllers.append(bt_controller)
                    
                    self.after(0, self._update_device_list)
                    self.after(0, lambda: self.status_bar.set_status(
                        f"Found {len(devices)} Bluetooth device(s)", "success"
                    ))
                else:
                    self.after(0, lambda: self.status_bar.set_status(
                        "No Bluetooth devices found", "warning"
                    ))
            except Exception as e:
                error_msg = str(e)
                self.after(0, lambda msg=error_msg: self.status_bar.set_status(
                    f"Bluetooth scan failed: {msg}", "error"
                ))
        
        future = self._run_async(scan())
        if future:
            future.add_done_callback(on_complete)
    
    def _update_device_list(self):
        """Update the device list in the sidebar."""
        # Clear existing widgets
        for widget in self.device_list.winfo_children():
            widget.destroy()
        
        if not self._controllers:
            self.empty_state = ctk.CTkLabel(
                self.device_list,
                text="No controllers found\n\nConnect via Wi-Fi or Bluetooth\nto discover your devices",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
                justify="center"
            )
            self.empty_state.grid(row=0, column=0, pady=40)
            self.device_count_label.configure(text="0 devices")
            return
        
        self.device_count_label.configure(text=f"{len(self._controllers)} device(s)")
        
        for i, controller in enumerate(self._controllers):
            name = controller.get(ControllerPropertyKey.DEVICE_NAME, "Unknown")
            device_type = controller.get(ControllerPropertyKey.DEVICE_TYPE, 0)
            model = get_controller_model_name(device_type)
            is_online = controller.get(ControllerPropertyKey.ONLINE, 0) == 1
            
            # Add connection type indicator
            if controller.get("_bluetooth"):
                model = f"🔵 {model}"
            else:
                model = f"📶 {model}"
            
            card = DeviceCard(
                self.device_list,
                device_name=name,
                device_type=model,
                is_online=is_online,
                on_select=lambda c=controller: self._select_controller(c)
            )
            card.grid(row=i, column=0, sticky="ew", pady=(0, 8))
        
        # Select first controller if none selected
        if self._controllers and not self._selected_controller:
            self._select_controller(self._controllers[0])
    
    def _select_controller(self, controller: dict):
        """Select a controller to view details."""
        self._selected_controller = controller
        
        # Hide welcome, show detail
        self.welcome_frame.grid_remove()
        self.detail_frame.grid(row=0, column=0, rowspan=2, sticky="nsew")
        
        # Update header
        name = controller.get(ControllerPropertyKey.DEVICE_NAME, "Unknown")
        device_type = controller.get(ControllerPropertyKey.DEVICE_TYPE, 0)
        model = get_controller_model_name(device_type)
        is_online = controller.get(ControllerPropertyKey.ONLINE, 0) == 1
        
        self.device_name_label.configure(text=name)
        self.device_model_label.configure(text=model)
        
        if is_online:
            self.device_status_label.configure(text="● Online", text_color=COLORS["success"])
        else:
            self.device_status_label.configure(text="● Offline", text_color=COLORS["error"])
        
        # Update port selector based on available ports
        device_info = controller.get(ControllerPropertyKey.DEVICE_INFO, {})
        ports = device_info.get(ControllerPropertyKey.PORTS, [])
        port_count = len(ports) if ports else 4
        
        port_values = [f"Port {i+1}" for i in range(port_count)]
        self.port_selector.configure(values=port_values)
        self.port_selector.set("Port 1")
        self._selected_device_port = 1
        
        # Load device settings
        self._load_device_settings()
    
    def _load_device_settings(self):
        """Load settings for the selected device."""
        if not self._selected_controller:
            return
        
        controller_id = self._selected_controller.get(ControllerPropertyKey.DEVICE_ID)
        is_bluetooth = self._selected_controller.get("_bluetooth", False)
        
        if is_bluetooth:
            self._load_bluetooth_data()
        else:
            self._load_wifi_data(controller_id)
    
    def _load_wifi_data(self, controller_id):
        """Load data for Wi-Fi connected controller."""
        if not self._wifi_client or not self._wifi_client.is_logged_in():
            return
        
        async def load():
            settings = await self._wifi_client.get_device_settings(
                controller_id, self._selected_device_port
            )
            return settings
        
        def on_complete(future):
            try:
                settings = future.result()
                self._device_settings = settings
                # Debug: log relevant values including mode info
                load_type = settings.get('loadType', 0)
                at_type = settings.get('atType', 0)
                device_name, _, _ = get_load_type_info(load_type)
                mode_name = get_mode_name(at_type)
                _LOGGER.info(f"Port {self._selected_device_port} - mode: {mode_name} (atType={at_type}), "
                           f"onSpead: {settings.get('onSpead', 0)}, "
                           f"offSpead: {settings.get('offSpead', 0)}, "
                           f"loadState: {settings.get('loadState', 0)}")
                self.after(0, self._update_display)
            except Exception as e:
                _LOGGER.error(f"Failed to load settings: {e}")
        
        future = self._run_async(load())
        if future:
            future.add_done_callback(on_complete)
    
    def _load_bluetooth_data(self):
        """Load data for Bluetooth connected controller."""
        mac = self._selected_controller.get(ControllerPropertyKey.MAC_ADDR)
        
        async def load():
            client = ACInfinityBluetoothClient(mac)
            data = await client.get_sensor_data()
            return data
        
        def on_complete(future):
            try:
                data = future.result()
                self._device_settings = {
                    DeviceControlKey.TEMPERATURE: data.get("temperature_f", 0) * 100,
                    DeviceControlKey.HUMIDITY: data.get("humidity", 0) * 100,
                    DeviceControlKey.VPD_NUMS: data.get("vpd_kpa", 0) * 100,
                }
                self.after(0, self._update_display)
            except Exception as e:
                error_msg = str(e)
                _LOGGER.error(f"Failed to load Bluetooth data: {error_msg}")
                self.after(0, lambda msg=error_msg: self.status_bar.set_status(
                    f"Bluetooth read failed: {msg}", "error"
                ))
        
        future = self._run_async(load())
        if future:
            future.add_done_callback(on_complete)
    
    def _update_display(self):
        """Update the display with current settings."""
        if not self._device_settings:
            return
        
        # Get sensor values from controller or settings
        controller = self._selected_controller
        device_info = controller.get(ControllerPropertyKey.DEVICE_INFO, {})
        
        # Temperature - check for Fahrenheit first, then convert from Celsius if needed
        temp_f_raw = self._device_settings.get(DeviceControlKey.TEMPERATURE_F, 0)
        temp_c_raw = self._device_settings.get(DeviceControlKey.TEMPERATURE, 0)
        
        if temp_f_raw:
            # Fahrenheit value available (divided by 100)
            temp_f = temp_f_raw / 100.0
            self.temp_display.update_value(f"{temp_f:.1f}", "°F")
        elif temp_c_raw:
            # Convert Celsius to Fahrenheit
            temp_c = temp_c_raw / 100.0
            temp_f = (temp_c * 9.0 / 5.0) + 32.0
            self.temp_display.update_value(f"{temp_f:.1f}", "°F")
        else:
            self.temp_display.update_value("--", "°F")
        
        # Humidity
        humidity = self._device_settings.get(DeviceControlKey.HUMIDITY, 0)
        if humidity:
            hum = humidity / 100.0
            self.humidity_display.update_value(f"{hum:.1f}", "%")
        else:
            self.humidity_display.update_value("--", "%")
        
        # VPD - check multiple possible locations
        vpd = self._device_settings.get(DeviceControlKey.VPD_NUMS, 0)
        if not vpd:
            vpd = self._device_settings.get('vpd', 0)
        if not vpd:
            # Also check controller-level VPD
            vpd = controller.get(ControllerPropertyKey.VPD, 0)
        if not vpd:
            # Check in device info
            vpd = device_info.get(ControllerPropertyKey.VPD, 0)
        
        if vpd:
            vpd_val = vpd / 100.0
            self.vpd_display.update_value(f"{vpd_val:.2f}", "kPa")
        else:
            # Calculate VPD from temperature and humidity if available
            if temp_c_raw and humidity:
                temp_c = temp_c_raw / 100.0
                hum = humidity / 100.0
                # VPD calculation: SVP * (1 - RH/100)
                # SVP (Saturation Vapor Pressure) = 0.6108 * exp(17.27 * T / (T + 237.3))
                svp = 0.6108 * math.exp(17.27 * temp_c / (temp_c + 237.3))
                vpd_calc = svp * (1 - hum / 100.0)
                self.vpd_display.update_value(f"{vpd_calc:.2f}", "kPa")
            else:
                self.vpd_display.update_value("--", "kPa")
        
        # Device speed/power - check load type for correct labeling
        load_type = self._device_settings.get(DeviceControlKey.LOAD_TYPE, LoadType.FAN)
        device_name, device_icon, device_unit = get_load_type_info(load_type)
        speed = self._device_settings.get(DeviceControlKey.ON_SPEED, 0)
        
        # Update the device display with correct type info
        self.fan_display.update_value(str(speed), device_unit)
        self.fan_display.title_label.configure(text=device_name.upper())
        self.fan_display.icon_label.configure(text=device_icon)
        
        # Also update the speed control title
        self.speed_control.update_title(device_name, device_icon)
        self.speed_control.set_speed(speed)
        
        # Mode
        mode = self._device_settings.get(DeviceControlKey.AT_TYPE, 1)
        self.mode_selector.set_mode(mode)
        
        # Update port status indicator
        load_state = self._device_settings.get('loadState', 0)
        mode_name = get_mode_name(mode)
        
        if mode == 1:  # Off mode
            self.port_status_dot.configure(text_color=COLORS["text_muted"])
            self.port_status_label.configure(text="Off", text_color=COLORS["text_muted"])
        elif load_state == 1:  # Running/Active
            self.port_status_dot.configure(text_color=COLORS["success"])
            self.port_status_label.configure(text="Running", text_color=COLORS["success"])
        else:  # Mode is On/Auto/etc but not actively running
            self.port_status_dot.configure(text_color=COLORS["warning"])
            self.port_status_label.configure(text="Standby", text_color=COLORS["warning"])
        
        self.port_mode_label.configure(text=f"Mode: {mode_name}")
        
        # Auto settings
        temp_high = self._device_settings.get(DeviceControlKey.AUTO_TEMP_HIGH_TRIGGER, 0)
        temp_low = self._device_settings.get(DeviceControlKey.AUTO_TEMP_LOW_TRIGGER, 0)
        hum_high = self._device_settings.get(DeviceControlKey.AUTO_HUMIDITY_HIGH_TRIGGER, 0)
        hum_low = self._device_settings.get(DeviceControlKey.AUTO_HUMIDITY_LOW_TRIGGER, 0)
        
        if hasattr(self, 'info_temp_high'):
            self.info_temp_high.configure(text=f"{temp_high}°F" if temp_high else "--°F")
        if hasattr(self, 'info_temp_low'):
            self.info_temp_low.configure(text=f"{temp_low}°F" if temp_low else "--°F")
        if hasattr(self, 'info_hum_high'):
            self.info_hum_high.configure(text=f"{hum_high}%" if hum_high else "--%")
        if hasattr(self, 'info_hum_low'):
            self.info_hum_low.configure(text=f"{hum_low}%" if hum_low else "--%")
        
        # Update timestamp
        self.status_bar.set_timestamp(datetime.now().strftime("%H:%M:%S"))
    
    def _on_port_change(self, value: str):
        """Handle port selection change."""
        port_num = int(value.split()[-1])
        self._selected_device_port = port_num
        self._load_device_settings()
    
    def _on_speed_change(self, speed: int):
        """Handle fan speed change."""
        if not self._selected_controller:
            return
        
        controller_id = self._selected_controller.get(ControllerPropertyKey.DEVICE_ID)
        is_bluetooth = self._selected_controller.get("_bluetooth", False)
        device_type = self._selected_controller.get(ControllerPropertyKey.DEVICE_TYPE, 0)
        is_ai = device_type in AI_CONTROLLER_TYPES
        
        _LOGGER.info(f"Speed change requested: port={self._selected_device_port}, speed={speed}, is_ai={is_ai}")
        self.status_bar.set_status(f"Setting speed to {speed}...", "info")
        
        async def set_speed():
            if is_bluetooth:
                mac = self._selected_controller.get(ControllerPropertyKey.MAC_ADDR)
                client = ACInfinityBluetoothClient(mac)
                await client.set_fan_speed(speed)
            else:
                await self._wifi_client.set_device_speed(
                    controller_id, self._selected_device_port, speed, is_ai
                )
        
        def on_complete(future):
            try:
                future.result()
                _LOGGER.info(f"Speed change successful: port={self._selected_device_port}, speed={speed}")
                self.after(0, lambda s=speed: self.status_bar.set_status(
                    f"Speed set to {s}", "success"
                ))
            except Exception as e:
                error_msg = str(e)
                _LOGGER.error(f"Speed change failed: {error_msg}")
                self.after(0, lambda msg=error_msg: self.status_bar.set_status(
                    f"Failed to set speed: {msg}", "error"
                ))
        
        future = self._run_async(set_speed())
        if future:
            future.add_done_callback(on_complete)
    
    def _on_mode_change(self, mode: int):
        """Handle mode change."""
        if not self._selected_controller:
            return
        
        is_bluetooth = self._selected_controller.get("_bluetooth", False)
        if is_bluetooth:
            self.status_bar.set_status("Mode change not supported via Bluetooth", "warning")
            return
        
        controller_id = self._selected_controller.get(ControllerPropertyKey.DEVICE_ID)
        device_type = self._selected_controller.get(ControllerPropertyKey.DEVICE_TYPE, 0)
        is_ai = device_type in AI_CONTROLLER_TYPES
        
        async def set_mode():
            await self._wifi_client.set_device_mode(
                controller_id, self._selected_device_port, mode, is_ai
            )
        
        def on_complete(future):
            try:
                future.result()
                mode_name = get_mode_name(mode)
                self.after(0, lambda mn=mode_name: self.status_bar.set_status(
                    f"Mode set to {mn}", "success"
                ))
            except Exception as e:
                error_msg = str(e)
                self.after(0, lambda msg=error_msg: self.status_bar.set_status(
                    f"Failed to set mode: {msg}", "error"
                ))
        
        future = self._run_async(set_mode())
        if future:
            future.add_done_callback(on_complete)
    
    def _refresh_data(self):
        """Refresh all data."""
        if self._is_refreshing:
            return
        
        self._is_refreshing = True
        self.status_bar.set_status("Refreshing...", "info")
        
        async def refresh():
            if self._wifi_client and self._wifi_client.is_logged_in():
                controllers = await self._wifi_client.get_controllers()
                return controllers
            return None
        
        def on_complete(future):
            self._is_refreshing = False
            try:
                result = future.result()
                if result:
                    # Update controllers while preserving Bluetooth ones
                    bt_controllers = [c for c in self._controllers if c.get("_bluetooth")]
                    self._controllers = result + bt_controllers
                    self.after(0, self._update_device_list)
                    
                    # Reload selected controller if still exists
                    if self._selected_controller:
                        self.after(0, self._load_device_settings)
                
                self.after(0, lambda: self.status_bar.set_status(
                    "Data refreshed", "success"
                ))
            except Exception as e:
                error_msg = str(e)
                self.after(0, lambda msg=error_msg: self.status_bar.set_status(
                    f"Refresh failed: {msg}", "error"
                ))
        
        future = self._run_async(refresh())
        if future:
            future.add_done_callback(on_complete)
    
    def _schedule_refresh(self):
        """Schedule periodic data refresh."""
        if self._selected_controller and not self._is_refreshing:
            self._load_device_settings()
        
        # Refresh every 30 seconds
        self.after(30000, self._schedule_refresh)
    
    def destroy(self):
        """Clean up resources on close."""
        if self._async_loop:
            self._async_loop.call_soon_threadsafe(self._async_loop.stop)
        
        if self._wifi_client:
            # Schedule cleanup
            async def cleanup():
                await self._wifi_client.close()
            
            if self._async_loop and self._async_loop.is_running():
                asyncio.run_coroutine_threadsafe(cleanup(), self._async_loop)
        
        super().destroy()


def main():
    """Main entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    app = ACInfinityApp()
    app.mainloop()


if __name__ == "__main__":
    main()

