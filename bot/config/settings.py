"""ECHO Slack Bot Configuration - Astryx Design System Integration"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with Astryx design system integration."""

    # Slack Configuration
    SLACK_BOT_TOKEN: str = Field(..., description="Slack Bot User OAuth Token (xoxb-)")
    SLACK_SIGNING_SECRET: str = Field(..., description="Slack Signing Secret")
    SLACK_APP_TOKEN: str = Field(..., description="Slack App-Level Token (xapp-) for Socket Mode")

    # ECHO API Configuration
    ECHO_API_URL: str = Field(
        default="http://localhost:8000",
        description="ECHO API base URL"
    )
    ECHO_API_TIMEOUT: int = Field(default=30, description="API request timeout in seconds")

    # Security
    PII_SCRUBBING_ENABLED: bool = Field(default=True, description="Enable PII scrubbing middleware")
    ENCRYPTION_KEY: Optional[str] = Field(default=None, description="Encryption key for sensitive data")

    # Bot Behavior
    BOT_NAME: str = Field(default="Echo", description="Bot display name")
    BOT_EMOJI: str = Field(default="◈", description="Bot emoji identifier")
    MAX_MESSAGE_LENGTH: int = Field(default=3000, description="Max Slack message length")
    RESPONSE_TIMEOUT: int = Field(default=25, description="Response timeout before fallback")

    # GitHub/GitLab Integration
    GITHUB_TOKEN: Optional[str] = Field(default=None, description="GitHub Personal Access Token (for PR comments)")
    GITHUB_WEBHOOK_SECRET: Optional[str] = Field(default=None, description="GitHub webhook secret")
    GITLAB_WEBHOOK_SECRET: Optional[str] = Field(default=None, description="GitLab webhook secret")
    PR_ANALYSIS_ENABLED: bool = Field(default=True, description="Enable PR analysis")

    # Astryx Design System Integration
    DESIGN_SYSTEM: str = Field(default="astrox", description="Design system theme: astryx or liquid-glass")
    PRIMARY_COLOR: str = Field(default="#065F8C", description="Primary Meta blue")
    SECONDARY_COLOR: str = Field(default="#0F172A", description="Dark slate secondary")
    ACCENT_COLOR: str = Field(description="Accent color for highlights")
    SUCCESS_COLOR: str = Field(default="#10B981", description="Success color")
    ERROR_COLOR: str = Field(default="#EF4444", description="Error color")

    # Astryx-specific tokens
    BACKGROUND_COLOR: str = Field(default="#0F172A", description="Page background")
    SURFACE_COLOR: str = Field(description="Surface/ card background")
    BORDER_COLOR: str = Field(description="Border color")
    TEXT_PRIMARY: str = Field(description="Primary text color")
    TEXT_SECONDARY: str = Field(description="Secondary text color")
    MUTED_COLOR: str = Field(description="Muted/disabled text color")

    # Liquid Glass overrides (when using liquid-glass mode)
    GLASS_BLUR: int = Field(default=24, description="Glass blur amount in px")
    GLASS_OPACITY: float = Field(default=0.15, description="Base glass opacity")
    GLASS_BORDER: str = Field(default="rgba(255, 255, 255, 0.08)", description="Glass border")

    # Typography - Astryx system font
    FONT_FAMILY: str = Field(default="system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif")
    MONO_FONT_FAMILY: str = Field(display="true", default="ui-monospace, Menlo, Monaco, Cascadia Mono, 'Source Code Pro', monospace")

    # Astryx spacing scale (8px base)
    SPACING_1: str = Field(default="4px", description="4px spacing")
    SPACING_2: str = Field(default="8px", description="8px spacing")
    SPACING_3: str = Field(default="12px", description="12px spacing")
    SPACING_4: str = Field(default="16px", description="16px spacing")
    SPACING_5: str = Field(default="24px", description="24px spacing")
    SPACING_6: str = Field(default="32px", description="32px spacing")

    # Border radius
    BORDER_RADIUS_SM: str = Field(default="8px", description="Small radius")
    BORDER_RADIUS_MD: str = Field(default="12px", description="Medium radius")
    BORDER_RADIUS_LG: str = Field(default="16px", description="Large radius")

    # Astryx color palette (full)
    COLOR_PALETTE: str = Field(default="""
    {
      "slate": {
        "50": "#F8FAFC",
        "100": "#F1F5F9",
        "200": "#E2E8F0",
        "300": "#CBD5E1",
        "400": "#94A3B8",
        "500": "#64748B",
        "600": "#475569",
        "700": "#1E293B",
        "800": "#0F172A",
        "900": "#020617"
      },
      "blue": {
        "50": "#EFF6FF",
        "100": "#DBEAFE",
        "200": "#BFDBFE",
        "300": "#93C5FD",
        "400": "#60A5FA",
        "500": "#3B82F6",
        "600": "#2563EB",
        "700": "#1D4ED8",
        "800": "#1E40AF",
        "900": "#1E3A8A"
      },
      "gray": {
        "50": "#F8FAFC",
        "100": "#F1F5F9",
        "200": "#E2E8F0",
        "300": "#CBD5E1",
        "400": "#94A3B8",
        "500": "#64748B",
        "600": "#475569",
        "700": "#1E293B",
        "800": "#0F172A",
        "900": "#020617"
      }
    }""",

    # Liquid Glass overrides
    THEME: str = Field(default="astrox-liquid", description="UI theme: astryx or liquid-glass or astroxy-liquid"),
    PRIMARY_COLOR_ASTRYX: str = Field(default="#065F8C", description="Meta primary blue")
    SECONDARY_COLOR_ASTRYX: str = Field(default="#0F172A", description="Dark slate")
    ACCENT_COLOR_ASTRYX: str = Field(default="#10B981", description="Success/accent")
    ERROR_COLOR_ASTRYX: str = Field(default="#EF4444", description="Error color")

    # Background effects
    ENABLE_AURORA: bool = Field(default=True, description="Enable aurora background effect")
    ENABLE_STARS: bool = Field(default=True, description="Enable starfield background")
    STAR_COUNT: int = Field(default=80, description="Number of stars")
    METEOR_COUNT: int = Field(default=6, description="Number of meteors")

    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(default="json", description="Log format (json/text)")

    # Audit Logging
    AUDIT_LOG_DIR: str = Field(default="logs/audit", description="Audit log directory")
    AUDIT_MAX_FILE_SIZE_MB: int = Field(default=100, description="Max audit log file size in MB")
    AUDIT_MAX_FILES: int = Field(default=30, description="Max audit log files to keep")
    AUDIT_ALERT_WEBHOOK: Optional[str] = Field(default=None, description="Webhook for critical audit alerts")
    AUDIT_ENCRYPT: bool = Field(default=False, description="Encrypt audit logs")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Singleton instance
settings = Settings()

# ============================================================================
# Astryx Design System Tokens (exported for frontend)
# ============================================================================

ASTRYX_TOKENS = {
    "color": {
        "primary": "#065F8C",          # Meta core blue
        "secondary": "#0F172A",        # Dark slate
        "accent": "#10B981",           # Success/primary accent
        "error": "#EF4444",            # Error
        "warning": "#F59E0B",          # Warning
        "info": "#3B82F6",             # Info

        # Slate/gray palette (full)
        "slate": {
            "50": "#F8FAFC",
            "100": "#F1F5F9",
            "200": "#E2E8F0",
            "300": "#CBD5E1",
            "400": "#94A3B8",
            "500": "#64748B",
            "600": "#475569",
            "700": "#1E293B",
            "800": "#0F172A",
            "900": "#020617"
        },
        "blue": {
            "50": "#EFF6FF",
            "100": "#DBEAFE",
            "200": "#BFDBFE",
            "300": "#93C5FD",
            "400": "#60A5FA",
            "500": "#3B82F6",
            "600": "#2563EB",
            "700": "#1D4ED8",
            "800": "#1E40AF",
            "900": "#1E3A8A"
        },
        "gray": {
            "50": "#F8FAFC",
            "100": "#F1F5F9",
            "200": "#E2E8F0",
            "300": "#CBD5E1",
            "400": "#94A3B8",
            "500": "#64748B",
            "600": "#475569",
            "700": "#1E293B",
            "800": "#0F172A",
            "900": "#020617"
        }
    },
    "typography": {
        "fontFamily": "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif",
        "monoFontFamily": "ui-monospace, Menlo, Monaco, Cascadia Mono, 'Source Code Pro', monospace",
        "fontSize": {
            "xs": "0.75rem",
            "sm": "0.875rem",
            "base": "1rem",
            "lg": "1.125rem",
            "xl": "1.25rem",
            "2xl": "1.5rem",
            "3xl": "2rem",
            "4xl": "2.5rem"
        },
        "fontWeight": {
            "normal": "400",
            "medium": "500",
            "semibold": "600",
            "bold": "700"
        }
    },
    "spacing": {
        "1": "4px",
        "2": "8px",
        "3": "12px",
        "4": "16px",
        "5": "24px",
        "6": "32px"
    },
    "borderRadius": {
        "sm": "8px",
        "md": "12px",
        "lg": "16px",
        "xl": "24px"
    },
    "shadows": {
        "sm": "0 2px 4px rgba(0, 0, 0, 0.1)",
        "md": "0 4px 6px rgba(0, 0, 0, 0.1), 0 1px 3px rgba(0, 0, 0, 0.08)",
        "lg": "0 10px 15px rgba(0, 0, 0, 0.1), 0 4px 6px rgba(0, 0, 0, 0.05)",
        "xl": "0 20px 25px rgba(0, 0, 0, 0.15), 0 10px 10px rgba(0, 0, 0, 0.1)"
    },
    "transitions": {
        "fast": "150ms ease-out",
        "normal": "250ms ease-out",
        "slow": "300ms ease-out"
    },
    "zIndex": {
        "dropdown": 100,
        "modal": 200,
        "toast": 300,
        "tooltip": 400
    }
}

# Theme configuration export for frontend
THEME_CONFIG = {
    "name": settings.DESIGN_SYSTEM,
    "mode": settings.THEME,
    "colors": {
        "primary": settings.PRIMARY_COLOR_ASTRYX if settings.DESIGN_SYSTEM == "astrox" else settings.PRIMARY_COLOR,
        "secondary": settings.SECONDARY_COLOR_ASTRYX if settings.DESIGN_SYSTEM == "astrox" else settings.SECONDARY_COLOR,
        "accent": settings.ACCENT_COLOR_ASTRYX if settings.DESIGN_SYSTEM == "astrox" else settings.ACCENT_COLOR,
        "success": settings.SUCCESS_COLOR,
        "error": settings.ERROR_COLOR_ASTRYX if settings.DESIGN_SYSTEM == "astrox" else settings.ERROR_COLOR,

        # Backgrounds
        "background": settings.BACKGROUND_COLOR,
        "surface": settings.SURFACE_COLOR if hasattr(settings, 'SURFACE_COLOR') else "#FFFFFF",
        "border": settings.BORDER_COLOR if hasattr(settings, 'BORDER_COLOR') else "#E2E8F0",

        # Text colors
        "textPrimary": settings.TEXT_PRIMARY if hasattr(settings, 'TEXT_PRIMARY') "#1E293B",
        "textSecondary": settings.TEXT_SECONDARY if hasattr(settings, 'TEXT_SECONDARY') else "#64748B",
        "muted": settings.MUTED_COLOR if hasattr(settings, 'MUTED_COLOR') else "#94A3B8",

        # Glass (when liquid-glass mode)
        "glass": {
            "blur": f"{settings.GLASS_BLUR}px",
            "opacity": settings.GLASS_OPACITY,
            "border": settings.GLASS_BORDER,
            "shadow": f"0 8px 32px rgba(0, 0, 0, 0.3)"
        }
    },
    "typography": {
        "fontFamily": settings.FONT_FAMILY,
        "monoFontFamily": settings.MONO_FONT_FAMILY,
        "fontSize": {
            "xs": "0.75rem",
            "sm": "0.875rem",
            "base": "1rem",
            "lg": "1.125rem",
            "xl": "1.25rem",
            "2xl": "1.5rem",
            "3xl": "2rem",
            "4xl": "2.5rem"
        },
        "fontWeight": {
            "normal": "400",
            "medium": "500",
            "semibold": "600",
            "bold": "700"
        }
    },
    "spacing": {
        "1": "4px",
        "2": "8px",
        "3": "12px",
        "4": "16px",
        "5": "24px",
        "6": "32px"
    },
    "borderRadius": {
        "sm": "8px",
        "md": "12px",
        "lg": "16px",
        "xl": "24px"
    },
    "shadows": {
        "sm": "0 2px 4px rgba(0, 0, 0, 0.1)",
        "md": "0 4px 6px rgba(0, 0, 0, 0.1), 0 1px 3px rgba(0, 0, 0, 0.08)",
        "lg": "0 10px 15px rgba(0, 0, 0, 0.1), 0 4px 6px rgba(0, 0, 0, 0.05)",
        "xl": "0 20px 25px rgba(0, 0, 0, 0.15), 0 10px 10px rgba(0, 0, 0, 0.1)"
    },
    "transitions": {
        "fast": "150ms ease-out",
        "normal": "250ms ease-out",
        "slow": "300ms ease-out"
    },
    "zIndex": {
        "dropdown": 100,
        "modal": 200,
        "toast": 300,
        "tooltip": 400
    }
}


# Singleton instance
memory = None