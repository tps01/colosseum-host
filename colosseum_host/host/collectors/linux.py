"""Linux host collectors (/proc, /sys, pyserial)."""

from __future__ import annotations

import platform
import time
from pathlib import Path
from typing import TYPE_CHECKING, cast

from colosseum_host.host.network import list_adapters
from colosseum_host.host.network.linux import iface_ipv4_endpoints, iface_ipv6, iface_names
from serial.tools import list_ports

from .types import (
    CpuTimes,
    CpuUtilization,
    DiskRates,
    LoadAverage,
    MemInfo,
    NetRates,
    NetworkInterface,
    ProcessInfo,
    VmStat,
)

if TYPE_CHECKING:
    from collections.abc import Callable


def _read_sys_int(path: Path) -> int | None:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _read_sys_str(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def memory_available_mb() -> float:
    return meminfo().available_mb


def meminfo() -> MemInfo:
    text = Path("/proc/meminfo").read_text(encoding="utf-8")
    fields: dict[str, float] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        key = parts[0].rstrip(":")
        try:
            fields[key] = int(parts[1]) / 1024.0
        except (ValueError, OverflowError):
            continue
    if "MemTotal" not in fields or "MemAvailable" not in fields:
        raise OSError("MemTotal/MemAvailable not found in /proc/meminfo")
    return MemInfo(
        total_mb=fields["MemTotal"],
        available_mb=fields["MemAvailable"],
        swap_total_mb=fields.get("SwapTotal", 0.0),
        swap_free_mb=fields.get("SwapFree", 0.0),
    )


def uptime_s() -> float:
    uptime = Path("/proc/uptime").read_text(encoding="utf-8").split()
    return float(uptime[0])


def serial_ports_csv() -> str:
    names = sorted(port.device for port in list_ports.comports() if "/dev/tty" in port.device)
    return ",".join(names)


def uname_release() -> str:
    return platform.uname().release


def uname_string() -> str:
    u = platform.uname()
    return f"{u.system} {u.release} {u.version} {u.machine}"


def loadavg() -> LoadAverage:
    text = Path("/proc/loadavg").read_text(encoding="utf-8").split()
    return LoadAverage(load1=float(text[0]), load5=float(text[1]), load15=float(text[2]))


def thermal_temp_c(zone: int = 0) -> float:
    path = Path(f"/sys/class/thermal/thermal_zone{zone}/temp")
    raw = _read_sys_int(path)
    if raw is None:
        raise OSError(f"thermal zone {zone} unavailable")
    # thermal_zone temp is millidegrees Celsius.
    return raw / 1000.0


def _read_iface_stat(iface: str, name: str) -> int | None:
    return _read_sys_int(Path(f"/sys/class/net/{iface}/statistics/{name}"))


def network_interface(iface: str, *, include_counters: bool = True) -> NetworkInterface:
    base = Path(f"/sys/class/net/{iface}")
    if not base.is_dir():
        raise OSError(f"network interface not found: {iface}")
    mac = _read_sys_str(base / "address")
    operstate = _read_sys_str(base / "operstate")
    mtu = _read_sys_int(base / "mtu")
    counters: dict[str, int | None] = {}
    if include_counters:
        for key in (
            "rx_bytes",
            "tx_bytes",
            "rx_packets",
            "tx_packets",
            "rx_errors",
            "tx_errors",
            "rx_dropped",
            "tx_dropped",
        ):
            counters[key] = _read_iface_stat(iface, key)
    return NetworkInterface(
        name=iface,
        mac=mac,
        ipv4=[ep.address for ep in iface_ipv4_endpoints(iface)],
        ipv6=list(iface_ipv6(iface)),
        operstate=operstate,
        mtu=mtu,
        rx_bytes=counters.get("rx_bytes"),
        tx_bytes=counters.get("tx_bytes"),
        rx_packets=counters.get("rx_packets"),
        tx_packets=counters.get("tx_packets"),
        rx_errors=counters.get("rx_errors"),
        tx_errors=counters.get("tx_errors"),
        rx_dropped=counters.get("rx_dropped"),
        tx_dropped=counters.get("tx_dropped"),
    )


def list_network_interfaces(*, include_loopback: bool = False) -> list[NetworkInterface]:
    ifaces: list[NetworkInterface] = []
    names = [adapter.name for adapter in list_adapters(include_loopback=include_loopback)]
    if not names:
        names = [name for name in iface_names() if include_loopback or name != "lo"]
    for name in names:
        try:
            ifaces.append(network_interface(name))
        except OSError:
            continue
    return ifaces


def _status_vmrss_kb(rest: str) -> float:
    return float(rest.split()[0])


def _status_threads(rest: str) -> int:
    return int(rest.split()[0])


_STATUS_EXTRACTORS: dict[str, tuple[str, Callable[[str], object]]] = {
    "Name": ("name", str.strip),
    "VmRSS": ("rss_kb", _status_vmrss_kb),
    "Threads": ("threads", _status_threads),
}


def _parse_status_fields(text: str) -> dict[str, str | int | float]:
    fields: dict[str, str | int | float] = {"name": "", "threads": 0}
    for line in text.splitlines():
        key, sep, rest = line.partition(":")
        if not sep:
            continue
        entry = _STATUS_EXTRACTORS.get(key)
        if entry is None:
            continue
        field_name, extractor = entry
        fields[field_name] = cast("str | int | float", extractor(rest))
    return fields


def _fd_count(pid: int) -> int | None:
    try:
        return sum(1 for _ in Path(f"/proc/{pid}/fd").iterdir())
    except OSError:
        return None


def _pss_mb(pid: int) -> float | None:
    smaps = Path(f"/proc/{pid}/smaps_rollup")
    if not smaps.is_file():
        return None
    try:
        for line in smaps.read_text(encoding="utf-8").splitlines():
            if line.startswith("Pss:"):
                return float(line.split()[1]) / 1024.0
    except OSError:
        return None
    return None


def process_info(pid: int) -> ProcessInfo:
    fields = _parse_status_fields(Path(f"/proc/{pid}/status").read_text(encoding="utf-8"))
    rss_kb = fields.get("rss_kb")
    if rss_kb is None:
        raise OSError(f"VmRSS not found for pid {pid}")
    return ProcessInfo(
        pid=pid,
        name=str(fields["name"]),
        rss_mb=float(rss_kb) / 1024.0,
        threads=int(fields["threads"]),
        fd_count=_fd_count(pid),
        pss_mb=_pss_mb(pid),
    )


def find_pids_by_comm(comm: str) -> list[int]:
    matches: list[int] = []
    proc = Path("/proc")
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            name = (entry / "comm").read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if name == comm:
            matches.append(int(entry.name))
    return sorted(matches)


def cpu_times() -> CpuTimes:
    text = Path("/proc/stat").read_text(encoding="utf-8")
    for line in text.splitlines():
        if not line.startswith("cpu "):
            continue
        parts = line.split()
        values = [float(p) for p in parts[1:9]]
        while len(values) < 8:
            values.append(0.0)
        return CpuTimes(
            user=values[0],
            nice=values[1],
            system=values[2],
            idle=values[3],
            iowait=values[4],
            irq=values[5],
            softirq=values[6],
            steal=values[7],
        )
    raise OSError("cpu line not found in /proc/stat")


def cpu_utilization(*, interval_s: float = 0.2) -> CpuUtilization:
    first = cpu_times()
    time.sleep(max(0.01, interval_s))
    second = cpu_times()
    return cpu_utilization_from_samples(first, second)


def cpu_utilization_from_samples(first: CpuTimes, second: CpuTimes) -> CpuUtilization:
    delta_total = second.total - first.total
    if delta_total <= 0:
        return CpuUtilization(
            percent=0.0,
            user_percent=0.0,
            system_percent=0.0,
            idle_percent=0.0,
            iowait_percent=0.0,
            irq_percent=0.0,
            steal_percent=0.0,
        )

    def pct(a: float, b: float) -> float:
        return 100.0 * (b - a) / delta_total

    return CpuUtilization(
        percent=100.0 * (second.busy - first.busy) / delta_total,
        user_percent=pct(first.user + first.nice, second.user + second.nice),
        system_percent=pct(first.system, second.system),
        idle_percent=pct(first.idle, second.idle),
        iowait_percent=pct(first.iowait, second.iowait),
        irq_percent=pct(first.irq + first.softirq, second.irq + second.softirq),
        steal_percent=pct(first.steal, second.steal),
    )


def vmstat() -> VmStat:
    text = Path("/proc/vmstat").read_text(encoding="utf-8")
    fields: dict[str, int] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        try:
            fields[parts[0]] = int(parts[1])
        except ValueError:
            continue
    oom = fields.get("oom_kill")
    return VmStat(
        pgfault=fields.get("pgfault", 0),
        pgpgin=fields.get("pgpgin", 0),
        pgpgout=fields.get("pgpgout", 0),
        oom_kill=oom if oom is not None else None,
    )


def _diskstats_row(device: str) -> tuple[int, int, int, int]:
    """Return (reads, read_sectors, writes, write_sectors) for ``device``."""
    text = Path("/proc/diskstats").read_text(encoding="utf-8")
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 14:
            continue
        if parts[2] != device:
            continue
        return int(parts[3]), int(parts[5]), int(parts[7]), int(parts[9])
    raise OSError(f"diskstats entry not found for {device}")


def disk_rates_from_samples(
    first: tuple[int, int, int, int],
    second: tuple[int, int, int, int],
    *,
    device: str,
    interval_s: float,
) -> DiskRates:
    r1, rs1, w1, ws1 = first
    r2, rs2, w2, ws2 = second
    dt = max(0.01, interval_s)
    # Linux sectors are typically 512 bytes.
    sector = 512.0
    return DiskRates(
        device=device,
        read_bps=(rs2 - rs1) * sector / dt,
        write_bps=(ws2 - ws1) * sector / dt,
        read_iops=(r2 - r1) / dt,
        write_iops=(w2 - w1) / dt,
    )


def disk_rates(*, device: str, interval_s: float = 0.2) -> DiskRates:
    first = _diskstats_row(device)
    started = time.monotonic()
    time.sleep(max(0.01, interval_s))
    second = _diskstats_row(device)
    elapsed = time.monotonic() - started
    return disk_rates_from_samples(first, second, device=device, interval_s=elapsed)


def net_rates(*, iface: str, interval_s: float = 0.2) -> NetRates:
    first = network_interface(iface, include_counters=True)
    started = time.monotonic()
    time.sleep(max(0.01, interval_s))
    second = network_interface(iface, include_counters=True)
    elapsed = time.monotonic() - started
    return net_rates_from_samples(first, second, interval_s=elapsed)


def net_rates_from_samples(
    first: NetworkInterface,
    second: NetworkInterface,
    *,
    interval_s: float,
) -> NetRates:
    dt = max(0.01, interval_s)

    def delta(a: int | None, b: int | None) -> float:
        if a is None or b is None:
            raise ValueError("network counters unavailable for rate calculation")
        if b < a:
            raise ValueError("network counter decreased; sampling window is invalid")
        return float(b - a)

    return NetRates(
        iface=second.name,
        rx_bps=delta(first.rx_bytes, second.rx_bytes) / dt,
        tx_bps=delta(first.tx_bytes, second.tx_bytes) / dt,
        rx_pps=delta(first.rx_packets, second.rx_packets) / dt,
        tx_pps=delta(first.tx_packets, second.tx_packets) / dt,
        rx_errors=None if second.rx_errors is None else int(second.rx_errors),
        tx_errors=None if second.tx_errors is None else int(second.tx_errors),
        rx_dropped=None if second.rx_dropped is None else int(second.rx_dropped),
        tx_dropped=None if second.tx_dropped is None else int(second.tx_dropped),
    )
