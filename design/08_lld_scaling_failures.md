# LLD — Scaling & Failure Handling

## Replicas + load balancer
```
[Streamlit] -> [Nginx/Traefik LB] -> [backend-1 / backend-2 / backend-3]
                                            |
                                shared: [Postgres] [Redis] [Ollama]
```
Compose doesn't round-robin across replicas by itself — needs an LB in front. Shared Redis/Postgres state (not in-memory) is what makes any replica able to serve any request — no sticky sessions needed.

## Failure modes
| Component down | Effect | Handling |
|---|---|---|
| Redis | Can't lock/check state | Fail closed — 503 rather than allowing concurrent streams |
| Postgres | Can't read/write history | 503; startup health-check confirms DB reachable before accepting traffic |
| Ollama | Can't generate | Caught `ConnectionError` -> SSE `event: error` -> frontend shows retry message |
| Backend replica crashes mid-stream | Lock never released by that instance | Redis lock TTL (5 min) self-expires it |

## Known bottlenecks (named, not solved — future work)
- **Ollama is single-instance** — replicated backends still queue on one Ollama process. Real fix: pool of Ollama instances, or switch to hosted API (this is the concrete payoff of the provider abstraction in 04).
- **Postgres** — next bottleneck at scale; connection pooling (PgBouncer) / read replicas as the next step.
