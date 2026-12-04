"""Registry of pages: (key, nav icon, class)."""
from .desktop_settings import DesktopSettingsPage
from .designer import DesignerPage
from .device_settings import DeviceSettingsPage
from .diagnostics import DiagnosticsPage
from .home import HomePage
from .player import PlayerPage
from .rgb import RgbPage
from .widgets_studio import WidgetStudioPage

PAGE_SPECS = [
    ("home", "home", HomePage),
    ("player", "note", PlayerPage),
    ("rgb", "spark", RgbPage),
    ("designer", "screen", DesignerPage),
    ("widgets", "widgets", WidgetStudioPage),
    ("desktop", "desktop", DesktopSettingsPage),
    ("device", "chip", DeviceSettingsPage),
    ("diagnostics", "pulse", DiagnosticsPage),
]
