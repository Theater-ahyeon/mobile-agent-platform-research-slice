# Observation and action protocol

AgentRuntime.observe() creates a new observation before an agent action is accepted. The observation contains the current package and activity, a screenshot, the accessibility XML, parsed nodes, a per-frame observation_id, and a separate content_hash.

observation_id is unique within a run even when two frames contain identical pixels and XML. content_hash answers whether the captured content changed. Every action stores the observation version it was planned against. The runtime rejects an action whose observation_id differs from the current frame with execution_result: stale_observation.

An action contains these fields.

    {
      "action_id": "tap-3",
      "observation_id": "frame-version",
      "type": "tap",
      "target": {"resource_id": "com.example.app:id/save"},
      "precondition": {"type": "resource_id_present", "resource_id": "com.example.app:id/save"},
      "postcondition": {"type": "text_contains", "text": "Saved"},
      "risk_level": "low",
      "timeout": 30
    }

Execution and verification are separate facts. A successful ADB or Accessibility call does not make a postcondition pass. An unsupported or unavailable condition produces unknown, pauses the local runtime for user input, and is recorded in the trace.

The current implementation supports text, resource ID, content description, class name and node ID targeting. It binds coordinate taps to the center of the node found in the current observation. It does not accept an unbound coordinate action in the vertical slice.
