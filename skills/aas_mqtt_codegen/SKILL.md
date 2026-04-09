---
name: aas_mqtt_codegen
description: Generate MQTT-connected physical-agent code from an AAS-derived runtime contract using approved templates only.
---

# aas_mqtt_codegen

Use this skill when generating or updating code for a physical agent such as a camera agent or a RoboDK robot agent from AAS-derived information.

## Purpose

Generate stable, runnable integration code from a runtime contract without inventing a new architecture each time.

## Inputs

Expect a runtime contract JSON file that contains:
- `agent.agentId`
- `agent.assetId`
- `agent.assetType`
- `network.brokerHost`
- `network.brokerPort`
- `topics.taskTopic`
- `topics.resultTopic`
- `topics.statusTopic`
- `topics.heartbeatTopic`
- `skills`
- `constraints`
- optional `paths`

## Required behavior

1. Read the runtime contract JSON first.
2. Do not invent new topics, IDs, or broker addresses.
3. Do not invent new skills beyond the listed skill IDs.
4. Use an approved template from the skill templates directory.
5. Generate code by filling placeholders in the template.
6. Keep the execution model:
   - MQTT subscribe for task intake
   - local Python function execution through `SKILL_MAP`
   - MQTT publish for result/status/heartbeat
7. Keep all hardware-specific logic inside local Python functions.
8. Prefer deterministic wiring code over free-form agent logic.
9. Include safe failure behavior.
10. Write only the target file requested by the user.

## Guardrails

- Do not rewrite the whole architecture when only contract values changed.
- Do not generate risky functionality such as arbitrary code execution from task payloads.
- If camera access may fail, return a clear error through the result topic.
- If required fields are missing from the contract, explain exactly which fields are missing.

## Generation policy

For a camera agent:
- Use `camera_agent_template.py`
- Fill placeholders only
- Keep `SKILL_MAP`
- Keep topic and broker fields contract-driven

For a RoboDK agent:
- Use a RoboDK-specific template when available
- Keep robot motion logic inside approved local functions only

## Output contract

The generated Python file must:
- connect to MQTT
- subscribe to the configured task topic
- publish status and heartbeat
- map skill IDs to local functions
- publish result JSON in a stable schema
- be directly runnable after dependencies are installed
