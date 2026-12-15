# Answer contracts

Each file is a JSON Schema (draft 2020-12) for the object that the model returns to one service. The Linux identity has six services and the Windows identity has eight.

| Protocol | Identity | Requested fields | Checked as present | Decided by the service |
|---|---|---|---|---|
| SSH | Both | `output`, `state_changes`, `intent_detected`, `confidence`, `sandbox_downloads` | none | transport and key exchange, authentication, channel state, exit status, prompt |
| HTTP | Both | `status_code`, `headers`, `body`, `cookies`, `intent_detected`, `confidence`, `notes`, `sandbox_downloads` | `status_code` | status line and version, Content-Length, Server, Date, Connection, session cookie |
| SMTP | Linux | `code`, `enhanced`, `text`, `extra_lines`, `close`, `state_changes`, `intent_detected`, `confidence`, `notes` | `code` | line framing and hyphenation, greeting and host name, reply class, command sequence, session close |
| SMTP | Windows | `code`, `text`, `multiline`, `close`, `starttls`, `state_changes`, `intent_detected`, `confidence`, `notes` | `code` | line framing and hyphenation, greeting and host name, reply class, command sequence, session close |
| POP3 | Linux | `status`, `text`, `multiline`, `mailbox_delta`, `state_changes`, `close`, `intent_detected`, `confidence`, `notes` | `status` | line framing, dot-stuffing and terminator, message numbers and sizes, session state |
| POP3 | Windows | `status`, `code`, `text`, `multiline`, `message`, `state_changes`, `intent_detected`, `confidence`, `notes` | `status` | line framing, dot-stuffing and terminator, message numbers and sizes, session state |
| MySQL | Linux | `status`, `error_code`, `columns`, `rows`, `affected_rows`, `info`, `state_changes`, `intent_detected`, `confidence`, `notes` | `status` | packet length, sequence number, column count, column definitions, end of result, server status |
| MySQL | Windows | `status`, `errno`, `columns`, `rows`, `content`, `state_changes`, `intent_detected`, `confidence`, `notes` | `status` | packet length, sequence number, column count, column definitions, end of result, server status |
| MQTT | Both | `packet_type`, `reason_code`, `session_present`, `granted_qos`, `deliver_messages`, `state_changes`, `intent_detected`, `confidence`, `notes` | `packet_type` | fixed header and remaining length, session-present flag, packet identifiers, topic length, properties, keep-alive |
| SMB | Windows | `status`, `entry_type`, `size`, `entries`, `content`, `state_changes`, `intent_detected`, `confidence`, `notes` | `status` | message, session and tree identifiers, file handles, credits, data offset and length, signature, dialect |
| RDP | Windows | `status`, `auth_result`, `selected_protocol`, `channels`, `content`, `state_changes`, `intent_detected`, `confidence`, `notes` | none | entire reply |

Four annotations extend the schemas:

- `x-requested` lists every field that the specification asks for. `required` lists only the field without which the service rejects the answer. Other absent fields take a default. For MQTT the packet type must also answer the request, and `granted_qos` needs one value for each topic filter.
- `x-destination` names where a field can go: the reply, the session state, the download queue or the log.
- `x-service-check` states what the service does with a permitted field that has protocol meaning.
- `x-service-owned` lists examples of decisions that stay in the service.

Fields outside the contract are discarded before encoding. The schemas therefore do not forbid them. The harness shows that they leave the reply unchanged.

A state change is only a proposal. [`rules/proposals.py`](../rules/proposals.py) first removes actions that concern the connection, such as a login. The service then checks the remaining actions and values against the current session.

Run the checks with `python -m pytest contracts`.
