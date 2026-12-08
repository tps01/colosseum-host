.. _host-interface-discovery:

Discover interfaces before selecting one
----------------------------------------

Inside a configured procedure (Windows or Linux)::

   col.host.net.measure_interfaces(key="interfaces")
   col.host.net.measure_bindings(key="bindings")
   col.host.config.capture_host_profile(path="host/profile.json")

Inspect the returned interface rows or SQLite before choosing ``iface``. Linux
``eth0`` is only an example; Windows adapter names differ. Profile capture saves
JSON and returns its active-run path in the command result. It does not create
a measurement artifact-index row. File captures require artifacts enabled;
ordinary system measurements can run with ``--no-artifacts``.

Counters and rates
------------------

Use an actual interface discovered on the host. Counter and rate support is
platform dependent. On Linux, ``measure_counters`` reads totals accumulated
by the interface. Pair it with a recorded baseline if the test needs a
window delta. ``measure_rates(..., interval_s=...)`` uses snapshots across
the interval. ``rx_bps`` and ``tx_bps`` are bytes per second. Multiply by
eight to compare with bits per second. See :doc:`/guides/telemetry_workflows`
for an interface and disk sampling example.
