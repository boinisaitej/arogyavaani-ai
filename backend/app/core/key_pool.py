"""
ArogyaVaani AI - API Key Pool & Automated Failover Manager
Manages multiple API keys for Google Gemini and Sarvam AI.
When any key encounters HTTP 429 / RESOURCE_EXHAUSTED / QuotaExceeded / RateLimit:
1. Automatically marks the key as exhausted.
2. Rotates to the next available key in the pool without dropping the request.
3. If all keys for a provider are exhausted, triggers cross-provider failover:
   - Gemini -> Sarvam AI Chat (sarvam-105b-conversations)
   - Sarvam -> Google Gemini ADK / Gemini 2.5 Flash
   - Both exhausted -> Deterministic Clinical Safety Engine + Browser Speech Synthesis
"""
import os
import time
import logging
from typing import List, Dict, Optional, Any

logger = logging.getLogger("arogyavaani.key_pool")

EXHAUSTION_COOLDOWN_SECONDS = 600.0  # 10 minutes before retrying an exhausted key


def _mask_key(key: str) -> str:
    """Mask key for safe logging (e.g., sk_um...cnB)."""
    if not key or len(key) < 8:
        return "[MASKED]"
    return f"{key[:6]}...{key[-4:]}"


def _parse_keys_from_env(primary_name: str, fallback_names: List[str]) -> List[str]:
    """Parse unique, valid keys from primary and fallback environment variable names."""
    raw_keys: List[str] = []
    
    # 1. Primary variable (supports comma, semicolon, newline, or whitespace separation)
    val = os.getenv(primary_name, "").strip()
    if val:
        for item in val.replace(";", ",").replace("\n", ",").split(","):
            cleaned = item.strip()
            if cleaned and len(cleaned) > 10 and not cleaned.lower().startswith("your_"):
                raw_keys.append(cleaned)

    # 2. Additional fallback variable names
    for name in fallback_names:
        fallback_val = os.getenv(name, "").strip()
        if fallback_val:
            for item in fallback_val.replace(";", ",").replace("\n", ",").split(","):
                cleaned = item.strip()
                if cleaned and len(cleaned) > 10 and not cleaned.lower().startswith("your_"):
                    raw_keys.append(cleaned)

    # Deduplicate while preserving order
    seen = set()
    unique_keys = []
    for k in raw_keys:
        if k not in seen:
            seen.add(k)
            unique_keys.append(k)
    return unique_keys


class ServiceKeyPool:
    """Manages an ordered pool of API keys with automated rotation on quota exhaustion."""

    def __init__(self, service_name: str, primary_env: str, fallback_envs: List[str]):
        self.service_name = service_name
        self.primary_env = primary_env
        self.fallback_envs = fallback_envs
        self.keys: List[str] = []
        self._current_index: int = 0
        self._exhausted_until: Dict[str, float] = {}  # key -> cooldown end timestamp
        self.reload_keys()

    def reload_keys(self):
        """Reload keys from environment variables."""
        self.keys = _parse_keys_from_env(self.primary_env, self.fallback_envs)
        self._current_index = 0
        logger.info(
            f"KeyPool for {self.service_name} loaded {len(self.keys)} key(s): "
            f"{[_mask_key(k) for k in self.keys]}"
        )

    def add_key(self, key: str):
        """Dynamically register a key at runtime."""
        cleaned = key.strip()
        if cleaned and cleaned not in self.keys:
            self.keys.append(cleaned)
            logger.info(f"Added new key to {self.service_name} pool: {_mask_key(cleaned)}")

    @property
    def has_keys(self) -> bool:
        return len(self.keys) > 0

    def get_active_key(self) -> Optional[str]:
        """Return the current active key that is not in exhaustion cooldown."""
        now = time.time()
        if not self.keys:
            return None

        # Check current key first
        for i in range(len(self.keys)):
            idx = (self._current_index + i) % len(self.keys)
            key = self.keys[idx]
            cooldown_end = self._exhausted_until.get(key, 0.0)
            if now >= cooldown_end:
                if self._current_index != idx:
                    self._current_index = idx
                    logger.info(
                        f"Switched {self.service_name} active key to slot {idx+1}/{len(self.keys)}: {_mask_key(key)}"
                    )
                return key

        # If all keys are currently in cooldown, return the one whose cooldown expires soonest
        soonest_key = min(self.keys, key=lambda k: self._exhausted_until.get(k, 0.0))
        logger.warning(
            f"All {self.service_name} keys are in cooldown; attempting soonest key {_mask_key(soonest_key)}"
        )
        return soonest_key

    def report_exhausted(self, key: str, error_detail: str = "") -> Optional[str]:
        """
        Mark a key as exhausted (due to 429, RESOURCE_EXHAUSTED, quota error)
        and immediately rotate to the next available key.
        Returns the new active key or None if no keys remain unexhausted.
        """
        now = time.time()
        self._exhausted_until[key] = now + EXHAUSTION_COOLDOWN_SECONDS
        logger.warning(
            f"API key for {self.service_name} ({_mask_key(key)}) EXHAUSTED ({error_detail}). "
            f"Placed on {int(EXHAUSTION_COOLDOWN_SECONDS)}s cooldown."
        )

        # Find next healthy key
        for i in range(1, len(self.keys) + 1):
            next_idx = (self._current_index + i) % len(self.keys)
            candidate = self.keys[next_idx]
            if now >= self._exhausted_until.get(candidate, 0.0):
                self._current_index = next_idx
                logger.info(
                    f"Rotated {self.service_name} to backup key slot {next_idx+1}/{len(self.keys)}: {_mask_key(candidate)}"
                )
                return candidate

        logger.error(
            f"ALL {len(self.keys)} API key(s) for {self.service_name} are currently EXHAUSTED! "
            f"Triggering cross-provider failover."
        )
        return None

    def report_success(self, key: str):
        """Clear exhaustion timestamp on successful response."""
        if key in self._exhausted_until:
            del self._exhausted_until[key]

    def is_exhaustion_error(self, exc: Exception) -> bool:
        """Detect whether an exception is a quota exhaustion / 429 error."""
        exc_str = str(exc).lower()
        exc_type = type(exc).__name__.lower()
        indicators = [
            "429",
            "resource_exhausted",
            "resource has been exhausted",
            "quota",
            "rate_limit",
            "ratelimit",
            "too many requests",
            "insufficient_quota",
            "exhausted",
            "credit",
        ]
        return any(ind in exc_str or ind in exc_type for ind in indicators)

    def get_status(self) -> Dict[str, Any]:
        """Telemetry status for observability."""
        now = time.time()
        active = self.get_active_key()
        exhausted_count = sum(1 for k in self.keys if now < self._exhausted_until.get(k, 0.0))
        return {
            "total_keys": len(self.keys),
            "exhausted_keys": exhausted_count,
            "active_key_masked": _mask_key(active) if active else "none",
            "has_available": (len(self.keys) - exhausted_count) > 0,
        }


# Global key pools
gemini_key_pool = ServiceKeyPool(
    service_name="Gemini/Google ADK",
    primary_env="GOOGLE_API_KEY",
    fallback_envs=[
        "GOOGLE_API_KEY_FALLBACK",
        "GEMINI_API_KEY",
        "GEMINI_API_KEY_FALLBACK",
        "GOOGLE_API_KEYS",
        "GEMINI_API_KEYS",
    ],
)

sarvam_key_pool = ServiceKeyPool(
    service_name="Sarvam AI",
    primary_env="SARVAM_API_KEY",
    fallback_envs=[
        "SARVAM_API_KEY_FALLBACK",
        "SARVAM_API_KEYS",
        "SARVAM_BACKUP_KEY",
    ],
)
