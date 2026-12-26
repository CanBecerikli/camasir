# Dormitory Laundry Booking

A small web app that ends the queue for the washing machines in my dormitory. Residents open it on their phone, pick a free slot and book it. The interface is in Turkish.

![Booking screen showing four machines with free and taken slots](docs/screenshot.png)

## Features

- Shows which of the 4 machines are free or taken, for the next 7 days
- Books a slot with just a name and a PIN, no account needed
- Cancels a booking only with the PIN chosen when it was made
- Works on any phone or computer on the same Wi-Fi network

## How it works

Flask serves the page and SQLite stores the bookings. Two people cannot take the same slot, even if they tap at the same moment, because the database enforces a `UNIQUE (machine, day, slot)` rule. PINs are stored as hashes, and every query is parameterised.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then open the address printed in the terminal.

| Environment variable | Default | Purpose |
|---|---|---|
| `PORT` | `5000` | Port to listen on |
| `DB_PATH` | `camasirhane.db` | Database file |
| `SECRET_KEY` | random at each start | Signs the session cookie |

If you have a database from the first version, delete `camasirhane.db` before starting, because the table has changed.

## Known limits

Names and optional phone numbers are visible to everyone on the network. The app is meant for a trusted local network, not the open internet.
