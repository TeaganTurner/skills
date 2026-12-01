# Resources and scaling

## Resources (per worker)

```yaml
resources:
  cpu: "2"              # cores: "2", "0.5", "500m"; default "1"
  memory: "8Gi"         # Ki/Mi/Gi/Ti; default "4Gi"
  gpu: "1"              # integer count
  disk: "100Gi"         # default "20Gi"
  shared_memory: "2Gi"  # /dev/shm: vLLM, PyTorch DataLoader workers, Ray
```

- **Units are binary and case-sensitive:** `Mi`, `Gi`. `8G`, `8GB`, `8gi` and `512M` are
  rejected.
- **A bare number means MiB:** `disk: 100` is 100 MiB, and `memory: 16` is 16 MiB. Always
  write the unit.
- `ephemeralStorage` (seen in older examples) is **not a key** and is ignored. Use `disk`.
- Size memory for the model plus the server. vLLM also needs `shared_memory` and enough
  `disk` for downloaded weights.

## GPUs and compute pools

```yaml
resources:
  gpu: "1"
compute_pools:
  - gpu-pool
```

- The pool must allow deployments: in the UI, Compute Pools > (pool) > Advanced Routing >
  check "Inference deployments". Otherwise workers never get scheduled.
- List several pools to allow any of them. On the CLI, repeat the flag:
  `--compute-pools pool-a --compute-pools pool-b`. `--compute-pools pool-a,pool-b` is one
  pool named `pool-a,pool-b`.
- CLI pools are **added** to the config file's pools, not substituted for them.
- Pools also isolate cost and workloads. Ask the user for the real pool name.

## Replicas

| Goal | Config |
| --- | --- |
| Exactly N workers, always on | `replicas: {fixed: N}` |
| Autoscale between bounds | `replicas: {min: 1, max: 5, scaling_policy: {rpm: 100}}` |
| Scale to zero when idle | `replicas: {min: 0, max: 3}` |
| Nothing set | 1 fixed worker |

```yaml
replicas:
  min: 1
  max: 10
  scaling_policy:
    rpm: 100   # target requests/minute per worker; default 60
```

At 500 requests per minute, this runs about 5 workers.

**Rules:**
- Use `fixed` or `min`/`max`, never both ("Fixed replicas cannot be set when min or max
  replicas are set").
- `max` needs `min`.
- `min` alone gives a **fixed** count of `min` (`max` defaults to `min`). For "at least 2,
  burst to 6", write `min: 2, max: 6`.
- `min: 0` saves cost, but the first request after idling waits for a cold start (image
  pull plus model load). Avoid it for latency-sensitive endpoints. With `min: 0`, `deploy`
  doesn't wait for traffic readiness.
- Long-lived connections (WebSockets, streaming sessions) don't show up as request rate,
  so use `fixed`.
- Fixed workers that fail are replaced automatically.

CLI equivalents: `--fixed-replicas`, `--min-replicas`, `--max-replicas`, `--scaling-rpm`.
To stop paying without deleting, use `outerbounds app suspend --name …` and later
`resume`.
