"""Unauthenticated read-only HTTP client for public Polymarket audit endpoints."""

from __future__ import annotations

import json
import math
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from typing import Any, Dict, List, Optional, Set, Tuple

from .models import MarketFeeMetadata, OrderBookSnapshot
from .orderbook import normalize_clob_book

USER_AGENT = "polyedge-audit/0.2.0 (read-only public API client)"
VALID_TIME_PERIODS: Tuple[str, ...] = ("day", "week", "month", "all")
VALID_SORT_BY: Tuple[str, ...] = ("PNL", "VOLUME")


def normalize_time_period(time_period: str) -> str:
    norm = str(time_period).strip().lower()
    if norm not in VALID_TIME_PERIODS:
        raise ValueError(
            f"Invalid time_period {time_period!r}; expected one of {VALID_TIME_PERIODS}"
        )
    return norm


def normalize_sort_by(sort_by: str) -> str:
    norm = str(sort_by).strip().upper()
    if norm == "VOL":
        norm = "VOLUME"
    if norm not in VALID_SORT_BY:
        raise ValueError(
            f"Invalid sort_by {sort_by!r}; expected one of {VALID_SORT_BY}"
        )
    return norm


class PolymarketAuditClient:
    """Read-only client for Polymarket Data API v2, CLOB /book, and Gamma metadata."""

    def __init__(
        self,
        timeout_seconds: float = 12.0,
        meta_cache_size: int = 1024,
        max_response_bytes: int = 5 * 1024 * 1024,
    ) -> None:
        if timeout_seconds <= 0.0 or not math.isfinite(timeout_seconds):
            raise ValueError("timeout_seconds must be a positive finite number")
        self._timeout = float(timeout_seconds)
        self._meta_cache_size = max(64, int(meta_cache_size))
        self._max_response_bytes = max(65_536, int(max_response_bytes))
        self._meta_cache: OrderedDict[str, MarketFeeMetadata] = OrderedDict()
        self._cache_lock = threading.RLock()

    def _get_json(self, url: str) -> tuple[Any, float]:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https":
            raise ValueError(f"Blocked non-HTTPS URL scheme: {parsed.scheme!r}")
        req = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=self._timeout) as resp:
            latency_ms = (time.perf_counter() - t0) * 1000.0
            raw_bytes = resp.read(self._max_response_bytes + 1)
            if len(raw_bytes) > self._max_response_bytes:
                raise ValueError(
                    f"HTTP response from {url} exceeded {self._max_response_bytes} byte safety limit"
                )
            body = json.loads(raw_bytes)
            return body, round(latency_ms, 2)

    def fetch_leaderboard(
        self,
        time_period: str = "month",
        sort_by: str = "PNL",
        limit: int = 20,
        max_pages: int = 10,
    ) -> Tuple[List[Dict[str, Any]], float]:
        norm_period = normalize_time_period(time_period)
        norm_sort = normalize_sort_by(sort_by)
        if limit <= 0 or max_pages <= 0:
            return [], 0.0

        collected: List[Dict[str, Any]] = []
        total_ms = 0.0
        cursor: Optional[str] = None
        seen_cursors: Set[str] = set()
        pages = 0

        while len(collected) < limit and pages < max_pages:
            remaining = limit - len(collected)
            per_page = min(200, remaining)
            params: Dict[str, Any] = {
                "time_period": norm_period,
                "sort_by": norm_sort,
                "limit": per_page,
            }
            if cursor:
                params["cursor"] = cursor
            qs = urllib.parse.urlencode(params)
            payload, ms = self._get_json(f"https://data-api.polymarket.com/v2/leaderboard?{qs}")
            total_ms += ms
            pages += 1

            if isinstance(payload, dict):
                rows = payload.get("data", [])
                pagination = payload.get("pagination") or {}
            elif isinstance(payload, list):
                rows = payload
                pagination = {}
            else:
                rows = []
                pagination = {}

            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict):
                        collected.append(row)
                        if len(collected) >= limit:
                            break

            if len(collected) >= limit or pages >= max_pages:
                break
            if not isinstance(pagination, dict) or not pagination.get("has_more"):
                break
            next_cursor_raw = pagination.get("next_cursor")
            if not next_cursor_raw:
                break
            next_cursor = str(next_cursor_raw)
            if next_cursor in seen_cursors:
                break
            seen_cursors.add(next_cursor)
            cursor = next_cursor

        return collected[:limit], round(total_ms, 2)

    def fetch_wallet_leaderboard(
        self,
        wallet: str,
        time_period: str = "month",
    ) -> Tuple[Optional[Dict[str, Any]], float]:
        norm_period = normalize_time_period(time_period)
        qs = urllib.parse.urlencode(
            {"user": wallet.strip().lower(), "time_period": norm_period}
        )
        try:
            payload, ms = self._get_json(
                f"https://data-api.polymarket.com/v2/leaderboard?{qs}"
            )
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                exc.close()
                return None, 0.0
            raise
        norm = wallet.strip().lower()
        data = payload.get("data") if isinstance(payload, dict) else payload
        for row in ([data] if isinstance(data, dict) else (data if isinstance(data, list) else [])):
            if isinstance(row, dict) and norm and any(
                isinstance(row.get(k), str) and row[k].strip().lower() == norm
                for k in ("user_id", "proxyWallet", "proxy_wallet", "wallet", "address", "user")
            ):
                return row, ms
        return None, ms

    def fetch_wallet_activity(
        self,
        wallet: str,
        limit: int = 100,
        max_pages: int = 10,
    ) -> Tuple[Any, float]:
        if limit <= 0 or max_pages <= 0:
            return {"data": [], "pagination": {}}, 0.0

        collected: List[Any] = []
        total_ms = 0.0
        cursor: Optional[str] = None
        seen_cursors: Set[str] = set()
        pages = 0
        last_pagination: Dict[str, Any] = {}

        while len(collected) < limit and pages < max_pages:
            remaining = limit - len(collected)
            per_page = min(500, remaining)
            params: Dict[str, Any] = {"user": wallet, "limit": per_page}
            if cursor:
                params["cursor"] = cursor
            qs = urllib.parse.urlencode(params)
            payload, ms = self._get_json(f"https://data-api.polymarket.com/v2/activity?{qs}")
            total_ms += ms
            pages += 1

            if isinstance(payload, list):
                if pages == 1:
                    return payload[:limit], round(total_ms, 2)
                collected.extend(payload[: limit - len(collected)])
                break

            if not isinstance(payload, dict):
                break

            rows = payload.get("data")
            pagination = payload.get("pagination") or {}
            last_pagination = pagination if isinstance(pagination, dict) else {}

            if isinstance(rows, list):
                collected.extend(rows[: limit - len(collected)])

            if len(collected) >= limit or pages >= max_pages:
                break
            if not last_pagination.get("has_more"):
                break
            next_cursor_raw = last_pagination.get("next_cursor")
            if not next_cursor_raw:
                break
            next_cursor = str(next_cursor_raw)
            if next_cursor in seen_cursors:
                break
            seen_cursors.add(next_cursor)
            cursor = next_cursor

        return {"data": collected[:limit], "pagination": last_pagination}, round(total_ms, 2)

    def fetch_clob_book(self, token_id: str) -> tuple[OrderBookSnapshot, float]:
        qs = urllib.parse.urlencode({"token_id": token_id})
        payload, ms = self._get_json(f"https://clob.polymarket.com/book?{qs}")
        snapshot = normalize_clob_book(payload, token_id=token_id)
        return snapshot, ms

    def fetch_market_fee_metadata(self, token_id: str) -> tuple[MarketFeeMetadata, float]:
        with self._cache_lock:
            if token_id in self._meta_cache:
                self._meta_cache.move_to_end(token_id)
                return self._meta_cache[token_id], 0.0

        qs = urllib.parse.urlencode({"clob_token_ids": token_id})
        try:
            payload, ms = self._get_json(f"https://gamma-api.polymarket.com/markets?{qs}")
        except Exception:
            fallback = MarketFeeMetadata(token_id=token_id)
            return fallback, 0.0

        mkt = payload[0] if isinstance(payload, list) and payload else None
        if not isinstance(mkt, dict):
            meta = MarketFeeMetadata(token_id=token_id)
        else:
            sched = mkt.get("feeSchedule") if isinstance(mkt.get("feeSchedule"), dict) else {}
            rate_raw = sched.get("rate")
            parsed_rate: float | None = None
            if rate_raw not in (None, "") and not isinstance(rate_raw, bool):
                try:
                    cand_rate = float(rate_raw)
                    if math.isfinite(cand_rate) and 0.0 <= cand_rate <= 1.0:
                        parsed_rate = cand_rate
                except (TypeError, ValueError):
                    parsed_rate = None

            exp_raw = sched.get("exponent", 1)
            parsed_exp = 1
            if exp_raw not in (None, "") and not isinstance(exp_raw, bool):
                try:
                    parsed_exp = min(16, max(1, int(float(exp_raw))))
                except (TypeError, ValueError):
                    parsed_exp = 1

            base_fee_raw = mkt.get("takerBaseFee")
            parsed_base_fee: int | None = None
            if base_fee_raw not in (None, "") and not isinstance(base_fee_raw, bool):
                try:
                    parsed_base_fee = int(float(base_fee_raw))
                except (TypeError, ValueError):
                    parsed_base_fee = None

            meta = MarketFeeMetadata(
                token_id=token_id,
                market_slug=str(mkt.get("slug") or "unknown-market"),
                condition_id=str(mkt.get("conditionId") or ""),
                category=str(mkt.get("category") or ""),
                fees_enabled=bool(mkt.get("feesEnabled", True)),
                fee_type=str(mkt.get("feeType")) if mkt.get("feeType") else None,
                schedule_rate=parsed_rate,
                schedule_exponent=parsed_exp,
                taker_only=bool(sched.get("takerOnly", True)),
                neg_risk=bool(mkt.get("negRisk", False)),
                legacy_base_fee_flag=parsed_base_fee,
            )

        with self._cache_lock:
            self._meta_cache[token_id] = meta
            if len(self._meta_cache) > self._meta_cache_size:
                self._meta_cache.popitem(last=False)
        return meta, ms
