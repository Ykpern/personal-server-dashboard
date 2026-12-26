"""Analyze a simulated server health timeline, derive uptime observations and identify monitoring gaps and service availability changes."""
from server_health import health

def base_run(data):
    start = data['start']
    rows = []
    previous = start
    max_gap = 0
    outages = 0
    for sample in sorted(data['samples'], key=lambda x: x['time']):
        gap = sample['time'] - previous
        max_gap = max(max_gap, gap)
        previous = sample['time']
        status = health(start, sample['time'])
        status['available'] = sample['available']
        if rows and rows[-1]['available'] and (not status['available']):
            outages += 1
        rows.append(status)
    return {'observations': rows, 'availability': sum((r['available'] for r in rows)) / max(1, len(rows)), 'outages': outages, 'max_sample_gap': max_gap}


from uptime_timeline import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
