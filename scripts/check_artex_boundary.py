"""Run INSIDE the optional ARTEX container. No model or target calls.

docker compose -f compose.artex.yaml --env-file .artex.env exec -T artex \
  python - < scripts/check_artex_boundary.py
"""
import json
import os
import socket
import urllib.request
os.setgroups([]);os.setgid(10001);os.setuid(10001)
def connects(host,port):
 try:
  with socket.create_connection((host,port),timeout=1):return True
 except OSError:return False
result={
 'executor_uid':os.getuid(),
 'database_blocked':not connects('198.19.243.3',5432),
 'public_egress_blocked':not connects('1.1.1.1',443),
 'host_gateway_blocked':not connects('198.19.243.1',8787),
 'model_gateway_reachable':connects('198.19.243.5',8891),
 'cache_reachable':connects('198.19.243.4',8890),
 'local_backend_blocked':not connects('127.0.0.1',8787),
 'root_key_directory_blocked':not os.access('/app/keys',os.R_OK),
}
with urllib.request.urlopen('http://198.19.243.4:8890/reports',timeout=3)as response:
 assert isinstance(json.load(response)['reports'],list)
print(json.dumps(result))
assert result['executor_uid']==10001 and all(v for k,v in result.items()if k!='executor_uid'),result
