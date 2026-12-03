# Colosseum Host

[![CI](https://github.com/tps01/colosseum-host/actions/workflows/ci.yml/badge.svg?branch=develop&event=pull_request)](https://github.com/tps01/colosseum-host/actions/workflows/ci.yml?query=branch%3Adevelop)

## Documentation

API reference (GitHub Pages): <https://tps01.github.io/colosseum-host/>

[Getting started](https://tps01.github.io/colosseum-host/guides/getting_started.html) ·
[Config reference](https://tps01.github.io/colosseum-host/config_reference.html) ·
[Telemetry workflows](https://tps01.github.io/colosseum-host/guides/telemetry_workflows.html) ·
[Framework hub](https://tps01.github.io/colosseum-core/)

The Host plugin provides local system information and telemetry on supported
platforms through `col.host.*`. Host APIs inspect the machine running the
Colosseum process. To inspect another machine, run the test there or use a
remote execution mechanism such as Messaging SSH.

## Install

Download the wheel from [GitHub Releases](https://github.com/tps01/colosseum-host/releases)
and install it in the same environment as core. Replace `<version>` with
the downloaded filename. For development, use
`python -m pip install -r requirements.txt`.

```bash
python -m pip install "./colosseum_host-<version>-py3-none-any.whl"
```

This requires `colosseum-core` `>=0.18,<0.19` and registers the `host` namespace
through the `colosseum.plugins` entry point.

The default install always includes `pyserial` and `pyvisa` (packaging policy).
A system VISA implementation (such as NI-VISA or Keysight IO Libraries) is what
is optional: without a vendor VISA library you can still use
`col.host.system`, `col.host.net`, `col.host.proc`, and `col.host.sample`.
`col.host.bench.measure_visa_backend` needs the vendor stack to inspect that
backend.

## Platform capability

| Area | Windows | Linux |
| --- | --- | --- |
| Identity (python/platform/hostname/cpu count) | yes | yes |
| Disk free / memory gauges | yes | yes |
| Serial port list / IPv4 bindings / iface identity | yes | yes |
| VISA backend probe | yes (vendor VISA optional) | yes (vendor VISA optional) |
| Interface counters (`measure_counters`) | `HostCapabilityError` | yes |
| Load average, thermal, process/CPU/vmstat rates | `HostCapabilityError` | yes |
| Sample rate metrics (`cpu_percent`, `net.*`, `disk.*`) | `HostCapabilityError` | yes |

Linux-only APIs stay on the public surface; on Windows they raise
`colosseum_host.exceptions.HostCapabilityError` with a clear message.

## Results

The plugin uses Colosseum's standard run artifacts. See the
[core output guide](https://tps01.github.io/colosseum-core/guides/output_artifacts.html)
for summaries, evidence queries, and opt-in reports.

## Develop

```bash
pip install -e ../colosseum-core
pip install -r requirements.txt
python -m pytest
ruff check colosseum_host tests examples
mypy
```

See [telemetry workflows](https://tps01.github.io/colosseum-host/guides/telemetry_workflows.html)
for a complete subprocess/PID recipe, interface discovery, rate windows and
summary-key conventions.

See [starter fuzz testing](https://github.com/tps01/colosseum-host/blob/main/tests/fuzz/README.md)
for seed replay, optional Atheris runs, and manual coverage reports.
