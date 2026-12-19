# Mobile Agent Workbench

Generate a self-contained trace viewer with:

    python scripts/replay_trace.py logs/<run-id>/trace.json --html reports/workbench.html

The generated viewer shows run metadata, observations, action results, verification state, user-required events and raw trace JSON. It is static so it can be attached to CI artifacts or opened without a service.
