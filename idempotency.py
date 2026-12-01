# -*- coding: utf-8 -*-
"""外部交易的幂等层（F005，2026-12-02）。

账本本身没有去重：同一个 `charge()` 被重放两次，就扣两次钱。
这里只做一件事——**判断这个 txn_id 是不是已经执行过**，业务逻辑一概不碰。

用法（下一步接到 charge / income / transfer_in）：

    store = idem.load_for(book_path)
    fresh, old = idem.claim(store, txn_id)
    if not fresh:
        return old                      # 重放：原样返回第一次的结果
    result = self._ledger.apply(amount, kind, reason=reason)
    if result.get("ok"):
        idem.commit(store, txn_id, result)
    else:
        idem.release(store, txn_id)        # 失败不占位，允许重试
    idem.save_for(book_path, store)

纯函数 + 一个原子写盘，宿主机可测。
"""

from __future__ import annotations

import json
import os
import time

#: 记多久（秒）
TTL_DAYS = 30
#: 最多留多少条（防止无限涨）
MAX_ITEMS = 500


def store_path(book_path: str) -> str:
    return str(book_path or "") + ".idempotency.json"


def load(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def prune(store: dict, now=None, ttl_days: int = TTL_DAYS,
          max_items: int = MAX_ITEMS) -> dict:
    """丢掉过期项，并只留最近 max_items 条。"""
    stamp = float(now if now is not None else time.time())
    cutoff = stamp - float(ttl_days) * 86400
    items = {
        str(key): value for key, value in (store or {}).items()
        if isinstance(value, dict) and float(value.get("at") or 0) >= cutoff
    }
    if len(items) > int(max_items):
        kept = sorted(items.items(), key=lambda kv: float(kv[1].get("at") or 0))[-int(max_items):]
        items = dict(kept)
    return items


def claim(store: dict, txn_id: str, now=None):
    """占位。return (是否第一次, 旧结果)。

    - 没有 txn_id：不去重，返回 (True, None)，保持调用方原来的行为；
    - 已经有这条：返回 (False, 第一次的结果)，调用方直接把旧结果当结果用。
    """
    txn = str(txn_id or "").strip()
    if not txn:
        return (True, None)
    row = (store or {}).get(txn)
    if isinstance(row, dict):
        return (False, row.get("result"))
    return (True, None)


def commit(store: dict, txn_id: str, result, now=None) -> bool:
    """执行成功：记下来，之后的重复调用直接返回这个结果。"""
    txn = str(txn_id or "").strip()
    if not txn or not isinstance(store, dict):
        return False
    store[txn] = {"at": float(now if now is not None else time.time()),
                  "result": result}
    return True


def release(store: dict, txn_id: str) -> bool:
    """失败/取消：把占位撤掉，允许同一个 id 重试。"""
    txn = str(txn_id or "").strip()
    if not txn or not isinstance(store, dict) or txn not in store:
        return False
    store.pop(txn, None)
    return True


def save(path: str, store: dict) -> bool:
    try:
        target = str(path or "")
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(store or {}, handle, ensure_ascii=False)
        os.replace(tmp, target)
        return True
    except Exception:
        return False


def load_for(book_path: str) -> dict:
    return load(store_path(book_path))


def save_for(book_path: str, store: dict) -> bool:
    return save(store_path(book_path), store)


__all__ = ["TTL_DAYS", "MAX_ITEMS", "store_path", "load", "prune", "claim",
           "commit", "release", "save", "load_for", "save_for"]
