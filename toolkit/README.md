# Agent-Ready Android Toolkit

The runtime toolkit has three entry points.

- scripts/run_toolkit_check.py captures one observation and emits JSON.
- scripts/run_toolkit_report.py emits JSON and Markdown reports.
- scripts/run_toolkit_suite.py exercises stable IDs, text labels, inputs, scroll containers and state changes on the fixture.

The check contract is observation-based, so an app build report and a runtime trace use the same resource ID and state-change vocabulary.
