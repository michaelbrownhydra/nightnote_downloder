import signal

import utils.cpu_governor as g


def _gov(monkeypatch, procs, usage):
    monkeypatch.setattr(g, "_procs", lambda: procs)
    monkeypatch.setattr(g, "_cgroup_usage_s", lambda: usage["v"])
    monkeypatch.setattr(g, "_cmdline", lambda pid: "python -m yt_dlp x" if pid == 30 else "")
    sent = []
    gov = g.CpuGovernor(protect_pids=[10], heavy_root_pids=[])
    monkeypatch.setattr(gov, "_signal", lambda pids, sig: sent.append((set(pids), sig)))
    return gov, sent


def test_children_of_bot_are_paused_in_lite_mode(monkeypatch):
    procs = [(10, 1, "python", 0), (30, 10, "python3", 0), (31, 30, "ffmpeg", 0)]
    usage = {"v": 0.0}
    t = {"v": 0.0}
    monkeypatch.setattr(g.time, "monotonic", lambda: t["v"])
    gov, sent = _gov(monkeypatch, procs, usage)
    gov.tick()
    t["v"], usage["v"] = 10.0, 5.0  # 50%
    gov.tick()
    assert ({30, 31}, signal.SIGSTOP) in sent
    assert all(10 not in p for p, _ in sent)


def test_hard_pause_bot_when_nothing_else(monkeypatch):
    procs = [(10, 1, "python", 0)]
    usage = {"v": 0.0}
    t = {"v": 0.0}
    monkeypatch.setattr(g.time, "monotonic", lambda: t["v"])
    gov, sent = _gov(monkeypatch, procs, usage)
    for i in range(1, 8):
        t["v"], usage["v"] = i * 6.0, i * 3.0  # 50%
        gov.tick()
    assert ({10}, signal.SIGSTOP) in sent
    # پایین اومدن مصرف -> ادامه
    t["v"] += 200
    gov.samples.clear()
    gov.tick()
    t["v"] += 10
    gov.tick()
    assert ({10}, signal.SIGCONT) in sent
