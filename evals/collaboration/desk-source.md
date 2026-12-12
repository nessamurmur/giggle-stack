```mermaid
flowchart LR
    A[Order state + event] --> B[Pure domain decision]
    B --> C[New order state]
    B --> D[Requested effect]
    D --> E[External pager]
```
