"""
ECHO Enhanced Smart Semantic Memory System (Self-Learning SQL Engine)

This file serves as a transparent alias to smart_memory.py for backward compatibility.
"""

from Engine.memory.smart_memory import (
    EnhancedSmartMemory,
    SmartMemoryConfig,
    memory,
    save_fix,
    search_fix,
    record_success,
    get_stats,
    export_for_analysis,
    show_dashboard,
    HAS_TRANSFORMERS,
    HAS_CHROMADB,
    HAS_PYQT
)

__all__ = [
    'EnhancedSmartMemory',
    'SmartMemoryConfig',
    'memory',
    'save_fix',
    'search_fix',
    'record_success',
    'get_stats',
    'export_for_analysis',
    'show_dashboard',
    'HAS_TRANSFORMERS',
    'HAS_CHROMADB',
    'HAS_PYQT'
]
