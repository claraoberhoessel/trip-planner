# Data Model

There is no database. All destination data is stored in `data/destinations.json` as a JSON array of objects.

## Destination Object Schema

```json
{
  "id":               "lisbon",          // string, URL-safe slug, primary key
  "name":             "Lisbon",          // string, display name
  "country":          "Portugal",        // string
  "airport_code":     "LIS",             // IATA code (3 chars)
  "lat":              38.7169,           // float, latitude
  "lng":              -9.1395,           // float, longitude
  "daily_cost":       80,                // int, euros/person/day (food + activities proxy)
  "hotel_cost":       90,                // int, euros/person/night
  "travel_styles":    ["city","culture","beach"],  // list of style tags
  "interests":        ["museums","food tours"],    // list of interest tags
  "food_tags":        ["seafood","street food"],   // list of food tags (space-separated, not hyphenated)
  "min_nights":       3,                 // int, minimum meaningful stay
  "logical_next":     ["porto","madrid"], // list of dest IDs for multi-city routing
  "main_attractions": ["Belém Tower"],   // list of strings for itinerary generation
  "best_months":      [4,5,6,9,10],     // list of ints (1=Jan, 12=Dec)
  "popularity_score": 88,               // int 0–100
  "description":      "Hilly coastal..." // string, one-line description
}
```

## Known Data Issue: food_tags vs Quiz Values

Quiz step 7 submits food values as hyphenated slugs (e.g. `"street-food"`, `"fine-dining"`) via `tag.lower().replace(' ','-')`. However `food_tags` in destinations.json uses space-separated strings (e.g. `"street food"`, `"fine dining"`). The scoring function in `utils/scoring.py` does a set intersection that will **never match** on multi-word tags because of this format mismatch. This is tracked in `state/tech-debt.md`.

## Travel Style Tags (used in destinations + quiz)
`beach`, `city`, `nature`, `culture`, `adventure`

## Interest Tags (used in destinations + quiz)
`museums`, `nightlife`, `food tours`, `local markets`, `shopping`, `beaches`, `temples`, `wine tasting`, `hiking`, `sunsets`, `photography`, `boat tours`

## Food Tags
Destinations use: `seafood`, `street food`, `local cuisine`, `fine dining`, `vegetarian`
Quiz submits: `seafood`, `street-food`, `local-cuisine`, `fine-dining`, `vegetarian`

## SQLite Models (added Initiative 2)

### User (`app/models/user.py`)
```
id            Integer PK autoincrement
email         String(256) unique not null  — stored lowercase
password_hash String(256) not null         — werkzeug pbkdf2 hash
created_at    DateTime default utcnow
```

### SavedTrip (`app/models/saved_trip.py`)
```
id               Integer PK autoincrement
user_id          Integer FK user.id not null
destination_id   String(64) not null        — e.g. "lisbon"
destination_name String(256) not null       — e.g. "Lisbon, Portugal"
answers_json     Text not null              — JSON snapshot of session["answers"]
saved_at         DateTime default utcnow
```

DB file: `instance/wanderly.db` (auto-created on first run via `db.create_all()`).

## Dataset Size
30 destinations as of 2026-05-12. Full list:
`lisbon, porto, madrid, barcelona, malaga, seville, valencia, paris, amsterdam, brussels, berlin, munich, vienna, prague, budapest, rome, milan, florence, naples, athens, santorini, dubrovnik, split, tallinn, edinburgh, reykjavik, marrakech, istanbul, copenhagen, zurich`
