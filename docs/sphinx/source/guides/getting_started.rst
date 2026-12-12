Getting started
===============

Install the ``colosseum-host`` wheel into the same virtual environment as
``colosseum-core``. This plugin checks the **bench PC** (disk, memory, Python,
platform) and samples host telemetry. It reads the real local machine; the
example config supplies thresholds, not simulated readings.

1. Config
---------

::

   [host.profile]
   profile_id = 1
   min_disk_gb = 1
   min_memory_mb = 256
   python_version_prefix = "3."

Profile keys feed the matching ``col.host.system.verify_*`` helpers. See
``examples/configs/config.host.example.toml`` in a repository checkout.
Verifiers use the first profile when limits are omitted; they do not accept
``profile_id``. Explicit limit kwargs on the call override those defaults.
This is separate from a core parameters file. See :doc:`/config_reference`.

2. Procedure + verification
---------------------------

Save **bench_check.py** beside the config::

   import colosseum as col

   def main() -> None:
       col.host.system.measure_python_version(key="py")
       col.host.system.verify_python_version(key="py")
       col.host.system.measure_disk_free_gb(key="disk")
       col.host.system.verify_disk_free_gb(key="disk")
       col.host.system.measure_memory_available_mb(key="memory")
       col.host.system.verify_memory_available_mb(key="memory")

Optional sampling while an external workload runs (Linux; ``cpu_percent`` is
not supported on Windows)::

   col.host.sample.capture(
       key="stress",
       metrics=("memory_available_mb", "cpu_percent"),
       interval_s=1.0,
       duration_s=10.0,
   )

3. Run
------

::

   colosseum run bench_check.py -g config.toml

From a repository checkout::

   colosseum run examples/bench_check.py -g examples/configs/config.host.example.toml

A short copy-out stub is ``host/bench_prerequisites/`` in
`colosseum-library <https://github.com/tps01/colosseum-library>`__.
Framework docs: `core hub <https://tps01.github.io/colosseum-core/>`__.
See :doc:`telemetry_workflows` for sampling and rate windows.
