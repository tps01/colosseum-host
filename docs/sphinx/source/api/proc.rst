Monitor an existing process (Linux)
-----------------------------------

Choose a live PID on the machine running Colosseum and substitute it below.
Place these calls inside a CLI-managed ``main()`` with the profile above::

   col.host.proc.measure_info(key="existing", pid=1234)
   col.host.sample.capture(key="existing_sample", metrics=("proc.rss_mb", "proc.threads"), pid=1234, interval_s=0.2, duration_s=1.0)
   col.host.sample.verify_rss_delta_mb(key="existing_sample", maximum=8.0)

The workload must remain alive throughout capture. This procedure does not
start or stop it. The capture CSV and summary measurements are evidence of
this local process. See :doc:`/api/sample` for capture and summary verifiers.
