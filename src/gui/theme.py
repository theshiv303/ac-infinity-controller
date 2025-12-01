"""Theme configuration for AC Infinity Controller GUI."""

import customtkinter as ctk

# Color palette - Industrial/Tech aesthetic inspired by AC Infinity branding
COLORS = {
    # Primary colors
    "primary": "#00D4AA",           # Teal/Cyan accent (AC Infinity brand color)
    "primary_hover": "#00B894",     # Darker teal for hover
    "primary_dark": "#009B77",      # Even darker for pressed state
    
    # Background colors
    "bg_dark": "#0D1117",           # Deep dark background
    "bg_medium": "#161B22",         # Card/panel background
    "bg_light": "#21262D",          # Elevated elements
    "bg_hover": "#30363D",          # Hover state for cards
    
    # Text colors
    "text_primary": "#F0F6FC",      # Primary text
    "text_secondary": "#8B949E",    # Secondary/muted text
    "text_muted": "#484F58",        # Very muted text
    
    # Status colors
    "success": "#3FB950",           # Green for online/success
    "warning": "#D29922",           # Amber for warnings
    "error": "#F85149",             # Red for errors/offline
    "info": "#58A6FF",              # Blue for info
    
    # Sensor colors
    "temperature": "#FF6B6B",       # Warm red for temperature
    "humidity": "#4ECDC4",          # Cool cyan for humidity
    "vpd": "#A78BFA",               # Purple for VPD
    "fan": "#00D4AA",               # Teal for fan speed
    
    # Border colors
    "border": "#30363D",
    "border_light": "#484F58",
}

# Font configurations
# Using Consolas as fallback since JetBrains Mono may not be installed
# Consolas is included with Windows by default
MONO_FONT = "Consolas"  # Fallback: "JetBrains Mono" if installed

FONTS = {
    "heading_xl": (MONO_FONT, 28, "bold"),
    "heading_lg": (MONO_FONT, 22, "bold"),
    "heading_md": (MONO_FONT, 18, "bold"),
    "heading_sm": (MONO_FONT, 14, "bold"),
    "body": ("Segoe UI", 13, "normal"),
    "body_bold": ("Segoe UI", 13, "bold"),
    "small": ("Segoe UI", 11, "normal"),
    "mono": (MONO_FONT, 12, "normal"),
    "mono_lg": (MONO_FONT, 24, "bold"),
    "value_display": (MONO_FONT, 32, "bold"),
}


def configure_theme():
    """Configure the CustomTkinter theme."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")


def create_styled_button(
    parent,
    text: str,
    command=None,
    style: str = "primary",
    width: int = 140,
    height: int = 36,
    **kwargs
) -> ctk.CTkButton:
    """Create a styled button."""
    styles = {
        "primary": {
            "fg_color": COLORS["primary"],
            "hover_color": COLORS["primary_hover"],
            "text_color": COLORS["bg_dark"],
        },
        "secondary": {
            "fg_color": COLORS["bg_light"],
            "hover_color": COLORS["bg_hover"],
            "text_color": COLORS["text_primary"],
        },
        "danger": {
            "fg_color": COLORS["error"],
            "hover_color": "#D73A49",
            "text_color": COLORS["text_primary"],
        },
        "ghost": {
            "fg_color": "transparent",
            "hover_color": COLORS["bg_light"],
            "text_color": COLORS["text_secondary"],
        },
    }
    
    style_config = styles.get(style, styles["primary"])
    
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=8,
        font=FONTS["body_bold"],
        **style_config,
        **kwargs
    )


def create_card_frame(parent, **kwargs) -> ctk.CTkFrame:
    """Create a styled card frame."""
    return ctk.CTkFrame(
        parent,
        fg_color=COLORS["bg_medium"],
        corner_radius=12,
        border_width=1,
        border_color=COLORS["border"],
        **kwargs
    )


def create_sensor_card(
    parent,
    title: str,
    value: str,
    unit: str,
    color: str,
    icon: str = "",
    **kwargs
) -> ctk.CTkFrame:
    """Create a sensor display card."""
    card = create_card_frame(parent, **kwargs)
    card.grid_columnconfigure(0, weight=1)
    
    # Header with icon and title
    header = ctk.CTkFrame(card, fg_color="transparent")
    header.grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
    
    if icon:
        icon_label = ctk.CTkLabel(
            header,
            text=icon,
            font=("Segoe UI Emoji", 16),
            text_color=color
        )
        icon_label.pack(side="left", padx=(0, 6))
    
    title_label = ctk.CTkLabel(
        header,
        text=title.upper(),
        font=FONTS["small"],
        text_color=COLORS["text_secondary"]
    )
    title_label.pack(side="left")
    
    # Value display
    value_frame = ctk.CTkFrame(card, fg_color="transparent")
    value_frame.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))
    
    value_label = ctk.CTkLabel(
        value_frame,
        text=value,
        font=FONTS["value_display"],
        text_color=color
    )
    value_label.pack(side="left")
    
    unit_label = ctk.CTkLabel(
        value_frame,
        text=unit,
        font=FONTS["heading_sm"],
        text_color=COLORS["text_secondary"]
    )
    unit_label.pack(side="left", padx=(4, 0), pady=(8, 0))
    
    return card, value_label, unit_label


def create_slider_control(
    parent,
    label: str,
    from_: int = 0,
    to: int = 10,
    command=None,
    **kwargs
) -> tuple:
    """Create a styled slider control with label and value display."""
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    
    # Label row
    label_frame = ctk.CTkFrame(frame, fg_color="transparent")
    label_frame.pack(fill="x", pady=(0, 8))
    
    title_label = ctk.CTkLabel(
        label_frame,
        text=label,
        font=FONTS["body_bold"],
        text_color=COLORS["text_primary"]
    )
    title_label.pack(side="left")
    
    value_label = ctk.CTkLabel(
        label_frame,
        text="0",
        font=FONTS["mono_lg"],
        text_color=COLORS["primary"]
    )
    value_label.pack(side="right")
    
    # Slider
    slider = ctk.CTkSlider(
        frame,
        from_=from_,
        to=to,
        number_of_steps=to - from_,
        progress_color=COLORS["primary"],
        button_color=COLORS["primary"],
        button_hover_color=COLORS["primary_hover"],
        fg_color=COLORS["bg_light"],
        height=20,
        command=command,
        **kwargs
    )
    slider.pack(fill="x")
    
    return frame, slider, value_label

