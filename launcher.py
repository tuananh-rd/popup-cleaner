"""Điểm vào dùng cho đóng gói (.exe). Nằm ngoài package để các import tương đối của `app` hoạt động."""
from app.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
