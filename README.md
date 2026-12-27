\# Twiggy Genie



Order food through any MCP client, or through Twiggy's own chat agent.



\- Live: https://twiggy-genie-1i7m.onrender.com

\- MCP endpoint: https://twiggy-genie-1i7m.onrender.com/mcp



\## Setup

```

python -m venv venv

venv\\Scripts\\activate

pip install -r requirements.txt

copy .env.example .env    (then add your GROQ\_API\_KEY)

uvicorn main:app --reload

```



\## Test login

Open the live link and sign up with any email and a password of 8+ characters.

The free host resets users and orders when it restarts.



\## Test token for MCP

```

POST /api/eval/token

{"diet": "veg", "allergens": \["peanut"], "city": "Bengaluru", "budget": 500}

```

Use the token as `Authorization: Bearer <token>` on `/mcp`. You can get one from `/docs`.



\## Feature status

| Item | Status |

|---|---|

| M1 Auth and profile | Done |

| M2 Commerce API and order simulator | Done |

| M3 MCP server, 8 tools | Done, tested with the MCP Python client; MCP Inspector connects to the live link and lists all 8 |

| M4 Genie agent | Done |

| M5 Guardrails in code | Done |

| M6 Evals | Script done, first run limited by rate limits |

| G1 Streaming | Partial: tool trace streams, reply text does not |

| G2 Preference memory, G3 Live tracking | Not done |

| Automated unit tests | Not done |



\## Evals

Run `python evals.py` (model: openai/gpt-oss-120b on Groq).



| Metric (first run, 25 intents) | Value |

|---|---|

| Task success | 10/25 |

| Cases stopped by LLM errors (12 rate limit, 1 bad request) | 13 |

| Success among cases that completed | 10/12 |

| Constraint violations | 0 |

| Average tool calls | 1.7 |

| Average latency per turn (includes rate limit waits) | 23.1s |

| Tokens in / out | 45263 / 7334 |

| Estimated cost (assumed list price) | $0.011 |



After this run I added a retry that waits as long as the API asks, and retries bad requests.



\## AI usage log

Claude was used to plan the project, write most of the code and debug errors.

I set up the environment, ran and tested it, reported bugs and deployed it.

