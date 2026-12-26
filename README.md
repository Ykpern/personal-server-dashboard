# Personal Server Dashboard

The dashboard uses a local service-health model to show how health observations can be turned into availability intervals. The difference between observed status and measured uptime is made explicit.

[![Tests](https://github.com/Ykpern/personal-server-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/personal-server-dashboard/actions/workflows/tests.yml)

## Sparse availability observations

The fixture samples an available state at time two, unavailable at five and available again at ten. The interval model counts three available seconds and a five-second recovery interval; the largest observed gap is five.

| Measurement | Result | Report field |
| --- | --- | --- |
| Largest gap in the observation sequence | `5` | `max_sample_gap` |
| Observed available interval seconds | `3` | `engineering_analysis.available_seconds` |
| Completed outage durations | `[5]` | `engineering_analysis.recovery_seconds` |

`start` is a reference timestamp; `samples` carries numeric time and boolean availability.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `start`: integer; `samples`: array (3 items; object).

## Attribute only observed intervals

The core samples timestamps and availability into a report. The independent uptime timeline sorts samples, attributes each between-sample interval to the preceding state and records closed recovery durations and any open outage.

The timeline holds the prior sample's state until the next observation. It cannot establish the exact failure time between samples or extrapolate beyond the last observation.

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

## Interpretation limits

The model assumes each state persists until the next measurement; it does not establish exact transition times or monitor a live host fleet.

## Repeat the experiment

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/personal-server-dashboard.git
cd personal-server-dashboard
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Implementation entry points

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`server_health.py`](server_health.py) | Build health observations | `health`, `serve` |
| [`health_report.py`](health_report.py) | Availability timeline (scenario orchestration) | `base_run`, `run` |
| [`uptime_timeline.py`](uptime_timeline.py) | Integrate uptime intervals | `analyze` |

## Follow-up experiment

Change a sample's time while retaining its state and compare weighted availability.

<details>
<summary>Run multiple inputs — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>

## Reproduce the checks

[`test_uptime_timeline.py`](test_uptime_timeline.py) checks the sample invariants, including:

```python
self.assertEqual(report['recovery_seconds'], [5])
self.assertEqual(report['available_seconds'], 3)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_server_health.py
python test_health_report.py
python test_server.py
python test_uptime_timeline.py
python test_client.py
python test_batch_runner.py
```
