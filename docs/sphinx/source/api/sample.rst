.. _host-sampling-windows:

Rate windows and summary keys
-----------------------------

Rate metrics share one wait per tick and use monotonic elapsed time between
snapshots. Network and disk rate values are bytes per second. Each
``{capture_key}.{metric}`` row contains ``min``, ``max``, ``mean``, ``last``,
and ``delta``. Use the full key for ``verify_max`` and ``verify_delta_max``.
Convenience CPU, RSS and temperature checks take the capture key and append
their metric. Choose an available metric and a live PID, interface, block
device, or thermal zone as needed. Linux-first operations can raise
``HostCapabilityError`` on Windows. See the :doc:`/guides/telemetry_workflows`
for complete process and traffic captures.

Capture output and timing
-------------------------

Each sampler tick waits about ``interval_s`` once. Rate metrics that
need an interval (``cpu_percent``, ``net.*``, ``disk.*``) share that
single sleep per tick instead of nesting one sleep per metric. Byte and
I/O rates divide by the monotonic time between snapshots, so a slow read
is not reported as extra throughput. CPU percent still comes from
counter deltas.

Omitting ``path`` writes ``host_sample_<key>.csv``, so captures with
different evidence keys keep separate series. Pass ``path`` to choose a
file; that path is overwritten when reused.
