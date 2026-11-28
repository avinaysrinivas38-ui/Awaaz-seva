# Architecture

```mermaid
flowchart LR
  A[Citizen speaks<br/>Telugu / Hindi / English] --> B[Browser speech-to-text]
  B --> C[POST /api/extract]
  C --> D{LLM available?}
  D -- yes --> E[LLM returns JSON:<br/>category, place, duration, urgency]
  D -- no --> F[Keyword fallback]
  E --> G[Read-back by voice<br/>"Shall I file this?"]
  F --> G
  G -- yes --> H[POST /api/complaints<br/>+ GPS]
  H --> I[(SQLite)]
  H --> J[Tracking ID + WhatsApp share link]
  I --> K[Admin control room<br/>filter, update status]
  I --> L[Duplicate check<br/>same category within 300 m]
```

## Dependencies and fallbacks
| Dependency | Used for | If it fails |
|---|---|---|
| Browser SpeechRecognition (Chrome/Android) | Speech to text | Text box on the page |
| Browser speechSynthesis | Voice read-back | Text confirmation on screen |
| LLM API (Anthropic) | Understanding the sentence | Built-in keyword rules |
| Geolocation | Exact location | Place name as spoken |
