from server_health import health
assert health(1, 4) == {'status': 'ok', 'uptime_seconds': 3}
assert health(5, 4)['uptime_seconds'] == 0
print('Health tests passed')
