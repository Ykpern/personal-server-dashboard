# Personal Server Dashboard

[![Tests](https://github.com/Ykpern/personal-server-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/personal-server-dashboard/actions/workflows/tests.yml)

The dashboard uses a local service-health model to show how health observations can be turned into availability intervals. The difference between observed status and measured uptime is made explicit.

## How it works

The core samples timestamps and availability into a report. The independent uptime timeline sorts samples, attributes each between-sample interval to the preceding state and records closed recovery durations and any open outage.

### Observed availability intervals

The timeline assigns each interval to the previous sample's state and tracks down-to-up transitions separately from the weighted duration.

```mermaid
flowchart TD
    A["Time-stamped availability observations"] --> B["Sort by time"]
    B --> C{"Current observation down?"}
    C -->|Yes| D{"No outage already open?"}
    D -->|Yes| E["Record outage start"]
    D -->|No| F["Keep outage start"]
    C -->|No| G{"A previous outage open?"}
    G -->|Yes| H["Append recovery duration and close"]
    G -->|No| I["Keep available state"]
    E --> J{"Next sample exists?"}
    F --> J
    H --> J
    I --> J
    J -->|Yes| K["Add between-sample duration to observed total"]
    K --> L["Add duration to uptime if current state is available"]
    L --> C
    J -->|No| M["Calculate weighted availability and open outage"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/personal-server-dashboard.git
cd personal-server-dashboard
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`start` is a reference timestamp; `samples` carries numeric time and boolean availability.

| Field | Shape in the fixture |
| --- | --- |
| `start` | integer |
| `samples` | array (3 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "start": 0,
  "samples": [
    {
      "time": 2,
      "available": true
    },
    {
      "time": 5,
      "available": false
    },
    {
      "time": 10,
      "available": true
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `max_sample_gap` | Largest gap in the observation sequence | `5` |
| `engineering_analysis.available_seconds` | Observed available interval seconds | `3` |
| `engineering_analysis.recovery_seconds` | Completed outage durations | `[5]` |

The `engineering_analysis` section comes from `uptime_timeline.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Change a sample's time while retaining its state and compare weighted availability.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`server_health.py`](server_health.py) | Build health observations. |
| [`health_report.py`](health_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`uptime_timeline.py`](uptime_timeline.py) | Integrate uptime intervals. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `uptime_timeline.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_uptime_timeline.py`](test_uptime_timeline.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['recovery_seconds'], [5])
self.assertEqual(report['available_seconds'], 3)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_server_health.py
python test_health_report.py
python test_server.py
python test_uptime_timeline.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The model assumes each state persists until the next measurement; it does not establish exact transition times or monitor a live host fleet.
