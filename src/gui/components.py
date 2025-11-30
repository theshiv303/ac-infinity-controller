"""Reusable GUI components for AC Infinity Controller."""

import customtkinter as ctk
from typing import Callable, Optional

from .theme import COLORS, FONTS, create_card_frame, create_styled_button


class DeviceCard(ctk.CTkFrame):
    """Card component for displaying a device/controller."""
    
    def __init__(
        self,
        parent,
        device_name: str,
        device_type: str,
        is_online: bool = True,
        on_select: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_medium"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs
        )
        
        self._on_select = on_select
        self._selected = False
        
        # Make clickable
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        
        self.grid_columnconfigure(1, weight=1)
        
        # Status indicator
        status_color = COLORS["success"] if is_online else COLORS["error"]
        self.status_dot = ctk.CTkLabel(
            self,
            text="●",
            font=("Segoe UI", 12),
            text_color=status_color
        )
        self.status_dot.grid(row=0, column=0, rowspan=2, padx=(16, 8), pady=16)
        self.status_dot.bind("<Button-1>", self._on_click)
        
        # Device name
        self.name_label = ctk.CTkLabel(
            self,
            text=device_name,
            font=FONTS["heading_sm"],
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        self.name_label.grid(row=0, column=1, sticky="w", pady=(16, 0))
        self.name_label.bind("<Button-1>", self._on_click)
        
        # Device type
        self.type_label = ctk.CTkLabel(
            self,
            text=device_type,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w"
        )
        self.type_label.grid(row=1, column=1, sticky="w", pady=(0, 16))
        self.type_label.bind("<Button-1>", self._on_click)
        
        # Chevron
        self.chevron = ctk.CTkLabel(
            self,
            text="›",
            font=("Segoe UI", 20),
            text_color=COLORS["text_muted"]
        )
        self.chevron.grid(row=0, column=2, rowspan=2, padx=16, pady=16)
        self.chevron.bind("<Button-1>", self._on_click)
    
    def _on_click(self, event=None):
        if self._on_select:
            self._on_select()
    
    def _on_enter(self, event=None):
        self.configure(fg_color=COLORS["bg_hover"])
    
    def _on_leave(self, event=None):
        if not self._selected:
            self.configure(fg_color=COLORS["bg_medium"])
    
    def set_selected(self, selected: bool):
        self._selected = selected
        if selected:
            self.configure(
                fg_color=COLORS["bg_light"],
                border_color=COLORS["primary"]
            )
        else:
            self.configure(
                fg_color=COLORS["bg_medium"],
                border_color=COLORS["border"]
            )
    
    def update_status(self, is_online: bool):
        status_color = COLORS["success"] if is_online else COLORS["error"]
        self.status_dot.configure(text_color=status_color)
    
    def update_power_state(self, load_state: int, at_type: int):
        """Update the status dot based on power/load state.
        
        Args:
            load_state: 0 = off/idle, 1 = active/running
            at_type: 1 = Off mode, 2+ = other modes
        """
        if at_type == 1:  # Off mode
            self.status_dot.configure(text_color=COLORS["text_muted"])  # Gray
        elif load_state == 1:  # Running
            self.status_dot.configure(text_color=COLORS["success"])  # Green
        else:  # On but not running
            self.status_dot.configure(text_color=COLORS["warning"])  # Yellow/Orange
    
    def update_info(self, device_name: str, device_type: str):
        """Update the device name and type labels."""
        self.name_label.configure(text=device_name)
        self.type_label.configure(text=device_type)


class SensorDisplay(ctk.CTkFrame):
    """Large sensor value display component."""
    
    def __init__(
        self,
        parent,
        title: str,
        value: str = "--",
        unit: str = "",
        color: str = COLORS["primary"],
        icon: str = "",
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_medium"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs
        )
        
        self._color = color
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="w", padx=20, pady=(16, 4))
        
        if icon:
            self.icon_label = ctk.CTkLabel(
                header,
                text=icon,
                font=("Segoe UI Emoji", 18),
                text_color=color
            )
            self.icon_label.pack(side="left", padx=(0, 8))
        
        self.title_label = ctk.CTkLabel(
            header,
            text=title.upper(),
            font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        )
        self.title_label.pack(side="left")
        
        # Value display
        value_frame = ctk.CTkFrame(self, fg_color="transparent")
        value_frame.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 16))
        
        self.value_label = ctk.CTkLabel(
            value_frame,
            text=value,
            font=FONTS["value_display"],
            text_color=color
        )
        self.value_label.pack(side="left")
        
        self.unit_label = ctk.CTkLabel(
            value_frame,
            text=unit,
            font=FONTS["heading_sm"],
            text_color=COLORS["text_secondary"]
        )
        self.unit_label.pack(side="left", padx=(6, 0), pady=(10, 0))
    
    def update_value(self, value: str, unit: str = None):
        self.value_label.configure(text=value)
        if unit is not None:
            self.unit_label.configure(text=unit)
    
    def set_color(self, color: str):
        self._color = color
        self.value_label.configure(text_color=color)
        if hasattr(self, 'icon_label'):
            self.icon_label.configure(text_color=color)


class SpeedControl(ctk.CTkFrame):
    """Fan speed control component with slider and value display."""
    
    def __init__(
        self,
        parent,
        title: str = "Fan Speed",
        min_speed: int = 0,
        max_speed: int = 10,
        on_change: Optional[Callable[[int], None]] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_medium"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs
        )
        
        self._on_change = on_change
        self._current_speed = 0
        self._trigger_callback = True  # Controls whether speed changes trigger the callback
        
        self.grid_columnconfigure(0, weight=1)
        
        # Header row
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 0))
        header.grid_columnconfigure(1, weight=1)
        
        # Icon and title
        self.icon_label = ctk.CTkLabel(
            header,
            text="🌀",
            font=("Segoe UI Emoji", 18),
            text_color=COLORS["fan"]
        )
        self.icon_label.grid(row=0, column=0, padx=(0, 8))
        
        self.title_label = ctk.CTkLabel(
            header,
            text=title.upper(),
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w"
        )
        self.title_label.grid(row=0, column=1, sticky="w")
        
        # Speed value display
        self.speed_label = ctk.CTkLabel(
            header,
            text="0",
            font=FONTS["mono_lg"],
            text_color=COLORS["primary"]
        )
        self.speed_label.grid(row=0, column=2)
        
        # Slider
        self.slider = ctk.CTkSlider(
            self,
            from_=min_speed,
            to=max_speed,
            number_of_steps=max_speed - min_speed,
            progress_color=COLORS["primary"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            fg_color=COLORS["bg_light"],
            height=24,
            command=self._on_slider_change
        )
        self.slider.grid(row=1, column=0, sticky="ew", padx=20, pady=(12, 8))
        self.slider.set(0)
        
        # Speed labels
        labels_frame = ctk.CTkFrame(self, fg_color="transparent")
        labels_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 16))
        labels_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        ctk.CTkLabel(
            labels_frame,
            text="OFF",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).grid(row=0, column=0, sticky="w")
        
        ctk.CTkLabel(
            labels_frame,
            text="5",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).grid(row=0, column=1)
        
        ctk.CTkLabel(
            labels_frame,
            text="MAX",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).grid(row=0, column=2, sticky="e")
    
    def _on_slider_change(self, value):
        speed = int(value)
        self._current_speed = speed
        self.speed_label.configure(text=str(speed))
        
        # Update color based on speed
        if speed == 0:
            color = COLORS["text_muted"]
        elif speed <= 3:
            color = COLORS["success"]
        elif speed <= 7:
            color = COLORS["primary"]
        else:
            color = COLORS["warning"]
        
        self.speed_label.configure(text_color=color)
        self.slider.configure(progress_color=color, button_color=color)
        
        # Only trigger callback if flag is set (user interaction, not programmatic)
        if self._on_change and self._trigger_callback:
            self._on_change(speed)
    
    def set_speed(self, speed: int, trigger_callback: bool = False):
        """Set the speed. Set trigger_callback=True only for user interactions."""
        self._trigger_callback = trigger_callback
        self.slider.set(speed)
        self._on_slider_change(speed)
        self._trigger_callback = True  # Reset for future user interactions
    
    def get_speed(self) -> int:
        return self._current_speed
    
    def update_title(self, title: str, icon: str):
        """Update the control title and icon based on device type."""
        self.title_label.configure(text=title.upper())
        self.icon_label.configure(text=icon)


class ModeSelector(ctk.CTkFrame):
    """Device mode selector component."""
    
    MODES = [
        ("Off", 1, "⏻"),
        ("On", 2, "▶"),
        ("Auto", 3, "🔄"),
        ("Timer", 4, "⏱"),
        ("Cycle", 6, "🔁"),
        ("Schedule", 7, "📅"),
        ("VPD", 8, "💧"),
    ]
    
    def __init__(
        self,
        parent,
        on_mode_change: Optional[Callable[[int], None]] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_medium"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs
        )
        
        self._on_mode_change = on_mode_change
        self._current_mode = 1
        self._buttons = {}
        self._trigger_callback = True  # Controls whether mode changes trigger the callback
        
        # Title
        title = ctk.CTkLabel(
            self,
            text="OPERATING MODE",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        )
        title.pack(anchor="w", padx=20, pady=(16, 12))
        
        # Mode buttons grid
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.pack(fill="x", padx=20, pady=(0, 16))
        
        for i, (name, mode_id, icon) in enumerate(self.MODES):
            btn = ctk.CTkButton(
                buttons_frame,
                text=f"{icon} {name}",
                font=FONTS["small"],
                fg_color=COLORS["bg_light"],
                hover_color=COLORS["bg_hover"],
                text_color=COLORS["text_secondary"],
                corner_radius=8,
                height=36,
                command=lambda m=mode_id: self.set_mode(m, trigger_callback=True)
            )
            btn.pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 4, 0))
            self._buttons[mode_id] = btn
    
    def _select_mode(self, mode_id: int):
        self._current_mode = mode_id
        
        # Update button styles
        for mid, btn in self._buttons.items():
            if mid == mode_id:
                btn.configure(
                    fg_color=COLORS["primary"],
                    text_color=COLORS["bg_dark"]
                )
            else:
                btn.configure(
                    fg_color=COLORS["bg_light"],
                    text_color=COLORS["text_secondary"]
                )
        
        if self._on_mode_change and self._trigger_callback:
            self._on_mode_change(mode_id)
    
    def set_mode(self, mode_id: int, trigger_callback: bool = False):
        """Set the mode. Set trigger_callback=True only for user interactions."""
        self._trigger_callback = trigger_callback
        self._select_mode(mode_id)
        self._trigger_callback = True  # Reset for future user interactions
    
    def get_mode(self) -> int:
        return self._current_mode


class StatusBar(ctk.CTkFrame):
    """Status bar component for showing connection status and messages."""
    
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color=COLORS["bg_medium"],
            height=32,
            **kwargs
        )
        
        self.grid_columnconfigure(1, weight=1)
        
        # Status indicator
        self.status_dot = ctk.CTkLabel(
            self,
            text="●",
            font=("Segoe UI", 10),
            text_color=COLORS["text_muted"]
        )
        self.status_dot.grid(row=0, column=0, padx=(12, 6), pady=6)
        
        # Status message
        self.status_label = ctk.CTkLabel(
            self,
            text="Not connected",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w"
        )
        self.status_label.grid(row=0, column=1, sticky="w", pady=6)
        
        # Timestamp
        self.time_label = ctk.CTkLabel(
            self,
            text="",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        )
        self.time_label.grid(row=0, column=2, padx=12, pady=6)
    
    def set_status(self, message: str, status: str = "info"):
        """Set status message and indicator color."""
        colors = {
            "success": COLORS["success"],
            "warning": COLORS["warning"],
            "error": COLORS["error"],
            "info": COLORS["info"],
        }
        color = colors.get(status, COLORS["text_muted"])
        
        self.status_dot.configure(text_color=color)
        self.status_label.configure(text=message)
    
    def set_timestamp(self, timestamp: str):
        self.time_label.configure(text=timestamp)


class LoginDialog(ctk.CTkToplevel):
    """Login dialog for Wi-Fi authentication."""
    
    def __init__(
        self, 
        parent, 
        on_login: Callable[[str, str, bool], None],
        saved_email: Optional[str] = None,
        saved_password: Optional[str] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)
        
        self._on_login = on_login
        
        self.title("AC Infinity Login")
        self.geometry("400x380")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_dark"])
        
        # Center on parent
        self.transient(parent)
        self.grab_set()
        
        # Content
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=32, pady=32)
        
        # Title
        title = ctk.CTkLabel(
            content,
            text="Sign In",
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"]
        )
        title.pack(pady=(0, 8))
        
        subtitle = ctk.CTkLabel(
            content,
            text="Enter your AC Infinity account credentials",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(pady=(0, 24))
        
        # Email field
        email_label = ctk.CTkLabel(
            content,
            text="Email",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        email_label.pack(fill="x", pady=(0, 4))
        
        self.email_entry = ctk.CTkEntry(
            content,
            placeholder_text="email@example.com",
            font=FONTS["body"],
            height=40,
            fg_color=COLORS["bg_medium"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"]
        )
        self.email_entry.pack(fill="x", pady=(0, 16))
        
        # Pre-fill email if provided
        if saved_email:
            self.email_entry.insert(0, saved_email)
        
        # Password field
        password_label = ctk.CTkLabel(
            content,
            text="Password",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        password_label.pack(fill="x", pady=(0, 4))
        
        self.password_entry = ctk.CTkEntry(
            content,
            placeholder_text="••••••••",
            font=FONTS["body"],
            height=40,
            show="•",
            fg_color=COLORS["bg_medium"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"]
        )
        self.password_entry.pack(fill="x", pady=(0, 12))
        
        # Pre-fill password if provided
        if saved_password:
            self.password_entry.insert(0, saved_password)
        
        # Remember me checkbox
        self.remember_var = ctk.BooleanVar(value=bool(saved_email))
        self.remember_checkbox = ctk.CTkCheckBox(
            content,
            text="Remember me (saves credentials securely)",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            border_color=COLORS["border"],
            checkmark_color=COLORS["bg_dark"],
            variable=self.remember_var
        )
        self.remember_checkbox.pack(anchor="w", pady=(0, 20))
        
        # Login button
        login_btn = create_styled_button(
            content,
            text="Sign In",
            command=self._do_login,
            style="primary",
            width=200,
            height=44
        )
        login_btn.pack()
        
        # Bind Enter key
        self.password_entry.bind("<Return>", lambda e: self._do_login())
        self.email_entry.bind("<Return>", lambda e: self.password_entry.focus())
        
        # Focus appropriate field
        if saved_email and saved_password:
            login_btn.focus()
        elif saved_email:
            self.password_entry.focus()
        else:
            self.email_entry.focus()
    
    def _do_login(self):
        email = self.email_entry.get()
        password = self.password_entry.get()
        remember = self.remember_var.get()
        
        if email and password:
            self._on_login(email, password, remember)
            self.destroy()

