\# Architecture



```mermaid

flowchart LR

&#x20; UI\[Genie web page] --> G\[Genie agent]

&#x20; G --> M\[MCP server /mcp]

&#x20; C\[Other MCP clients] --> M

&#x20; M --> S\[service.py: rules]

&#x20; R\[REST API] --> S

&#x20; S --> D\[(SQLite)]

&#x20; G --> L\[LLM]

```



\## Data model

restaurants, dishes, users, tokens, cart\_items, confirmations, orders



\## Safety

\- Allergen and diet checks run in service.py on add, preview and place.

\- A confirmation id belongs to one user, expires in 10 minutes, works once,

&#x20; and is rejected if the cart changed.

\- The LLM is not given place\_order. Code calls it after the user says yes.

\- Above Rs 2000 the user must say yes twice.

\- Restaurant descriptions are never sent to the LLM.

\- Passwords and tokens are stored hashed.



\## Trade-offs

\- SQLite is simple but resets on the free host.

\- Chat sessions are kept in memory.

\- Closed means is\_open = false; open\_hours is not enforced.

\- The user location is the city centre.

\- Order status is calculated from elapsed time.

