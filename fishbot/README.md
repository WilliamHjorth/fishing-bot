# StreamElements Fish Bot

A persistent fishing game for StreamElements custom commands.

## Features

- 100 fish species
- 7 rarity tiers
- Species-specific min/max weights
- Weight-based gold rewards
- 5 junk catches
- Persistent per-user gold and catch history
- `!fish`, `!inventory`, and optional `!collection`
- Per-user fishing cooldown
- SQLite database

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload
```

Open:

- `http://127.0.0.1:8000/fish?user=testviewer`
- `http://127.0.0.1:8000/inventory?user=testviewer`

## StreamElements commands

After deploying, replace `YOUR-DOMAIN` with your public HTTPS domain.

```text
!command add !fish $(customapi https://YOUR-DOMAIN/fish?user=$(queryescape $(sender)))
```

```text
!command add !inventory $(customapi https://YOUR-DOMAIN/inventory?user=$(queryescape $(sender)))
```

Optional collection command:

```text
!command add !collection $(customapi https://YOUR-DOMAIN/collection?user=$(queryescape $(sender)))
```

## Configuration

Environment variables:

- `FISHBOT_COOLDOWN` — seconds between casts, default `15`
- `FISHBOT_DB` — optional custom path to the SQLite database

## Deployment note

For permanent persistence, host the SQLite database on persistent disk/storage. If your host has an ephemeral filesystem, the database can be reset on redeploy/restart. For a production community, switching the database layer to Postgres is recommended.
