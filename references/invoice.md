# Invoice JSON

```json
{
  "accent": "#1f3a5f",
  "from": {"name": "Example Co", "address": "City, Country\nhello@example.com"},
  "to":   {"name": "Client Name", "address": "Address line\nCity"},
  "number": "INV-2026-014",
  "date": "15 December 2026",
  "due": "29 December 2026",
  "currency": "LKR",
  "items": [
    {"desc": "Website design", "qty": 1, "price": 150000},
    {"desc": "Hosting (12 months)", "qty": 12, "price": 2500}
  ],
  "discount": 0,
  "tax_percent": 0,
  "notes": "Thank you for your business.",
  "payment": "Bank: ...\nAccount name: ...\nAccount no: ..."
}
```

Only `from`, `to`, `number`, `items` are required. `discount` is an amount, not a percent.
