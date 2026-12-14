"""Thông tin cơ bản về điện thoại đang kết nối."""
from __future__ import annotations


def device_info(adb) -> dict[str, str]:
    def prop(name: str) -> str:
        return adb.shell(f"getprop {name}").strip()
    return {"brand": prop("ro.product.manufacturer").capitalize(),
            "model": prop("ro.product.model"), "android": prop("ro.build.version.release"),
            "safe_mode": "1" if prop("ro.sys.safemode") in ("1", "true") else "0"}
