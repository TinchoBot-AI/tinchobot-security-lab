# TinchoBot Security Lab

A local, scoped, read-only web/API verification kit. No AI account required. Docker on Linux, macOS or Windows; native Python 3.11+; Kubernetes manifests included.

```sh
git clone https://github.com/TinchoBot-AI/tinchobot-security-lab.git
cd tinchobot-security-lab
docker compose --profile demo up -d --build
```

Open http://127.0.0.1:8787 and select the fictitious demo. To use your own authorized target, retrieve the local access key with `docker compose exec verifier python -m securitylab token`, then enter its URL and safe read paths in the panel. Keep that key private.

Checks include defensive headers, password form markup and explicit GET-only API authorization/masking contracts. Reports: HTML, JSON and SARIF. No form submissions, exploitation, automatic remediation, TLS bypass, redirects, raw response body storage or automatic retries. Private targets require an exact-host opt-in; metadata endpoints stay blocked.

Completed means the configured route finished, not that the whole application is secure. Partial means coverage is missing. This is not a full penetration test or security certification. Only include endpoints known to be safe to read.

[Spanish documentation](README.md) · [Native installation](docs/NATIVE.md) · [Kubernetes](docs/KUBERNETES.md) · [Optional isolated ARTEX](docs/ARTEX.md) · [Video](https://github.com/TinchoBot-AI/tinchobot-security-lab/releases/download/v0.1.0/tinchobot-security-lab-tutorial.mp4)

AGPL-3.0-only. ARTEX is an independent AGPL project, compiled from a pinned public revision. No customer data or credentials are bundled.
