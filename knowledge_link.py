# -*- coding: utf-8 -*-
"""Generated AKC HTTP compatibility entrypoint.

This module deliberately has no filesystem dependency on the Terminal plugin.
Install the shared amo-data-client SDK in the AstrBot runtime and configure
AMO_DATA_API_URL / AMO_DATA_API_TOKEN / AMO_DATA_OWNER_ENTITY_ID.
"""
from __future__ import annotations

import logging as _logging

_LOG = _logging.getLogger(__name__)

try:
    from amo_data_client.compat import (
        SHIM_VERSION,
        KnowledgeLink,
        available,
        counters,
        get_link,
        remember,
        search,
        stats,
    )
    SHIM_SOURCE = "akc_http"
except Exception as _error:
    SHIM_VERSION = 2
    SHIM_SOURCE = "fallback"
    _WHY = "amo_data_client SDK unavailable: %s: %s" % (
        type(_error).__name__, _error
    )
    _LOG.warning("[%s] AKC bridge disabled: %s", __name__, _WHY)

    class KnowledgeLink:
        def __init__(self, plugin=None, module="terminal", logger=None):
            self.plugin = plugin
            self.module = str(module or "terminal")
            self.logger = logger or _LOG

        def enabled(self):
            return False

        def available(self):
            return False

        def remember(self, text, **kwargs):
            return {"ok": False, "status": "fallback", "reason": _WHY}

        def search(self, query, **kwargs):
            return {"ok": False, "items": [], "text": "", "reason": _WHY}

        def stats(self):
            return {"ok": False, "reason": _WHY}

    def get_link(plugin=None, module="terminal", logger=None):
        return KnowledgeLink(plugin, module, logger)

    def remember(text, **kwargs):
        return {"ok": False, "status": "fallback", "reason": _WHY}

    def search(query, **kwargs):
        return {"ok": False, "items": [], "text": "", "reason": _WHY}

    def available(plugin=None, module="terminal"):
        return False

    def stats(plugin=None, module="terminal"):
        return {"ok": False, "reason": _WHY}

    def counters():
        return {}

__all__ = [
    "SHIM_VERSION", "SHIM_SOURCE", "KnowledgeLink", "available",
    "counters", "get_link", "remember", "search", "stats",
]
