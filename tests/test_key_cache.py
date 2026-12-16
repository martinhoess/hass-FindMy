"""Self-check for the key cache (PR #69): same keys as before, cheap repeated refreshes.

Loads key_cache.py and local_bluetooth.py directly, so no Home Assistant install is needed.
"""

import importlib.util
import os
import sys
import time
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

from findmy import FindMyAccessory

CC = Path(__file__).resolve().parents[1] / "custom_components" / "findmy"
_pkg = types.ModuleType("findmy_cc")
_pkg.__path__ = [str(CC)]
sys.modules["findmy_cc"] = _pkg


def _load(name: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(f"findmy_cc.{name}", CC / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


key_cache = _load("key_cache")
local_bluetooth = _load("local_bluetooth")


def _accessory_json(paired_at: datetime) -> dict:
    acc = FindMyAccessory(
        master_key=os.urandom(28), skn=os.urandom(32), sks=os.urandom(32), paired_at=paired_at, name="t"
    )
    return acc.to_json()


def _adv_keys(candidates: dict) -> set[bytes]:
    return {key.adv_key for keys in candidates.values() for key in keys}


def test_cached_candidates_match_uncached() -> None:
    now = datetime.now(tz=UTC)
    data = _accessory_json(now - timedelta(days=30))

    old = local_bluetooth.build_candidate_key_lookup_from_json(data, now)
    cached = key_cache.CachedFindMyAccessory.from_json(data)
    assert isinstance(cached, key_cache.CachedFindMyAccessory)
    new = local_bluetooth.build_candidate_key_lookup(cached, now)

    assert _adv_keys(new) == _adv_keys(old)


def test_old_pairing_is_capped_and_refresh_is_cheap() -> None:
    now = datetime.now(tz=UTC)
    cached = key_cache.CachedFindMyAccessory.from_json(_accessory_json(datetime(2021, 5, 1, tzinfo=UTC)))

    start = time.perf_counter()
    first = local_bluetooth.build_candidate_key_lookup(cached, now)
    first_s = time.perf_counter() - start

    newest = cached.get_max_index(now)
    indices = {key.index for keys in first.values() for key in keys}
    assert min(indices) >= newest - key_cache.MAX_SEARCH_INDICES

    start = time.perf_counter()
    local_bluetooth.build_candidate_key_lookup(cached, now + timedelta(minutes=15))
    # Only the indices that are new since the first refresh are derived.
    assert time.perf_counter() - start < first_s / 10


def _scanner_device(source: str, heard: float | None, rssi: int) -> types.SimpleNamespace:
    timestamps = {} if heard is None else {"AA:BB": heard}
    return types.SimpleNamespace(
        scanner=types.SimpleNamespace(source=source, discovered_device_timestamps=timestamps),
        ble_device=types.SimpleNamespace(address="AA:BB"),
        advertisement=types.SimpleNamespace(rssi=rssi),
    )


def test_newest_from_sources_ignores_other_proxies() -> None:
    devices = [
        _scanner_device("hut", 100.0, -65),
        _scanner_device("office", 200.0, -80),  # newer, but does not count
        _scanner_device("hut2", None, -50),  # never heard it
    ]
    assert local_bluetooth.newest_from_sources(devices, {"hut", "hut2"}) == (100.0, -65, "hut")
    assert local_bluetooth.newest_from_sources(devices, {"garage"}) is None
