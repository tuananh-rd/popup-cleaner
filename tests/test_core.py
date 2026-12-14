import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["POPUP_CLEANER_HOME"] = tempfile.mkdtemp()

from app import parsers as P
from app.mock import MockAdb, ADWARE
from app.scanner import scan, pretty_name
from app.actions import Actions
from app.hunter import Hunter
from app.store import ActionLog


def test_parse_package_list_formats():
    t = ("package:/data/app/~~a==/com.x-1==/base.apk=com.x  installer=com.android.vending\n"
         "package:/data/app/b/base.apk=com.y  installer=null\npackage:com.z\n")
    r = P.parse_package_list(t)
    assert r["com.x"]["installer"] == "com.android.vending" and r["com.x"]["apk"].endswith("base.apk")
    assert r["com.y"]["installer"] == "" and "com.z" in r


def test_components_and_admins():
    assert P.parse_component_list("a.b/a.b.S:c.d/c.d.T") == {"a.b", "c.d"}
    assert P.parse_component_list("null\n") == set()
    dump = ("  Enabled Device Admins (User 0):\n    admin=ComponentInfo{p.q/p.q.R}:\n      uid=1\n"
            "  Other:\n    x=ComponentInfo{no.pe/no.pe.X}\n")
    assert P.parse_device_admins(dump) == {"p.q": "p.q/p.q.R"}


def test_focus_and_overlay():
    assert P.parse_focus("  mCurrentFocus=Window{a1 u0 com.a/com.a.Main}") == "com.a"
    assert P.parse_focus("mCurrentFocus=null") is None
    assert P.parse_focus("mResumedActivity: ActivityRecord{1 u0 com.b/.Act t5}") == "com.b"
    w = ("  Window #1 Window{1 u0 com.a/.M}:\n    package=com.a\n    mAttrs={ ty=BASE_APPLICATION }\n    mViewVisibility=0x0\n"
         "  Window #2 Window{2 u0 com.ad/.A}:\n    package=com.ad\n    mAttrs={ ty=2038 }\n    isVisible=true\n"
         "  Window #3 Window{3 u0 com.hid/.A}:\n    package=com.hid\n    mAttrs={ ty=2038 }\n    isVisible=false\n")
    assert P.parse_overlay_windows(w) == {"com.ad"}


def test_appop():
    assert P.parse_appop_overlay("SYSTEM_ALERT_WINDOW: allow") is True
    assert P.parse_appop_overlay("SYSTEM_ALERT_WINDOW: default; rejectTime=+1d") is False
    assert P.parse_appop_overlay("No operations.") is None


def test_pretty_name():
    assert pretty_name("com.fast.battery_saver") == "Fast Battery Saver"


def test_scan_ranks_adware_first_and_trusts_popular():
    res = scan(MockAdb())
    by = {a.package: a for a in res}
    assert res[0].package == ADWARE and by[ADWARE].level == "high" and by[ADWARE].score >= 90
    assert by["com.zing.zalo"].level == "low"
    assert by["com.facebook.orca"].assessment.trusted and by["com.facebook.orca"].level == "low"
    assert by["org.fdroid.fdroid"].level == "low"          # sideload đơn thuần không bị đánh dấu nặng
    assert by["com.super.cleaner.boost"].level == "high"
    assert by["com.hd.wallpaper.live4k"].level == "medium"
    assert by["com.torch.led.flashlight"].level == "low"


def test_whitelist_lowers_score():
    res = {a.package: a for a in scan(MockAdb(), whitelist={"com.super.cleaner.boost"})}
    assert res["com.super.cleaner.boost"].level == "low"


def test_actions_flow_and_restore():
    adb = MockAdb(); act = Actions(adb, ActionLog())
    assert act.revoke_overlay("com.super.cleaner.boost").ok
    assert act.disable("com.hd.wallpaper.live4k").ok
    assert "com.hd.wallpaper.live4k" in {a.package for a in scan(adb) if a.disabled}
    assert act.enable("com.hd.wallpaper.live4k").ok
    r = act.uninstall(ADWARE)                       # có device admin -> tự gỡ admin rồi xoá
    assert r.ok, r.message
    assert ADWARE not in {a.package for a in scan(adb)}
    assert act.restore(ADWARE).ok
    assert ADWARE in {a.package for a in scan(adb)}


def test_protected_and_invalid_packages_refused():
    act = Actions(MockAdb(), ActionLog())
    assert not act.uninstall("com.android.systemui").ok
    assert not act.disable("com.google.android.gms").ok
    assert not act.uninstall("x; rm -rf /").ok


def test_hunter_catches_overlay_and_feeds_scoring():
    adb = MockAdb(); h = Hunter(adb)
    for _ in range(4):
        h.sample()
    rep = h.report()
    assert rep[0].package == ADWARE and rep[0].overlay >= 4
    res = {a.package: a for a in scan(adb, hunter=h.hits())}
    assert any(s.key == "hunter_overlay" for s in res[ADWARE].signals)
    Actions(adb, ActionLog()).revoke_overlay(ADWARE)
    h2 = Hunter(adb); h2.sample()
    assert all(s.package != ADWARE for s in h2.report())


def test_uninstall_blocked_by_device_admin_gives_guidance():
    adb = MockAdb(); adb.block_admin_removal = True
    r = Actions(adb, ActionLog()).uninstall(ADWARE)
    assert not r.ok and "quản trị" in r.message
    assert ADWARE in {a.package for a in scan(adb)}


def test_activity_parsers():
    n = "  NotificationRecord(0x0a1b: pkg=com.a user=UserHandle{0} id=1 tag=null)\n  NotificationRecord(0x0a1c: pkg=com.a user=UserHandle{0} id=2)\n"
    assert P.parse_notifications(n) == {"com.a": 2}
    assert P.parse_alarm_wakeups("    u0a200:com.x +2s running, 14 wakeups:\n    u0a9:com.y +1s running, 3 wakeups\n") == {"com.x": 14, "com.y": 3}
    log = ("I ActivityTaskManager: START u0 {act=MAIN flg=0x1 cmp=com.ad/.AdActivity} from uid 10200\n"
           "I ActivityTaskManager: START u0 {cmp=com.zing/.Main} with LAUNCH_SINGLE_TOP from uid 10999 pid 5\n")
    assert P.parse_activity_starts(log) == [("com.ad", 10200), ("com.zing", 10999)]
    assert P.parse_running_services("  * ServiceRecord{ab1 u0 com.x/.Svc}\n  * ServiceRecord{ab2 u0 com.x/.Svc2}") == {"com.x": 2}
    assert P.parse_dumpsys_package("    userId=10200\n    versionName=1.0").uid == 10200


def test_activity_signals_and_install_time():
    by = {a.package: a for a in scan(MockAdb())}
    ad = by[ADWARE]
    assert ad.bg_starts == 14 and ad.notif_count == 5 and ad.alarm_wakeups == 140 and ad.services == 2
    keys = {s.key for s in ad.signals}
    assert {"bg_starts", "alarms", "services", "recent"} <= keys
    assert by["com.super.cleaner.boost"].bg_starts == 4
    z = by["com.zing.zalo"]                      # nhiều thông báo nhưng chỉ do người dùng mở -> không bị coi là bật quảng cáo
    assert z.bg_starts == 0 and z.level == "low" and z.notif_count == 6
    assert "ngày trước" in ad.install_text and "/" in ad.install_text


def test_unreadable_activity_sources_are_none_not_zero():
    class Denied(MockAdb):
        def shell(self, cmd, timeout=30):
            if cmd.startswith(("logcat", "dumpsys alarm")):
                return "Permission Denial: not allowed\n"
            return super().shell(cmd, timeout)
    a = {x.package: x for x in scan(Denied())}[ADWARE]
    assert a.bg_starts is None and a.alarm_wakeups is None and a.notif_count == 5
    assert a.level == "high"                     # vẫn đủ bằng chứng khác
