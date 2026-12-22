# US trip list
`list.json` is the only file to edit. `index.html` and an iPhone widget both read it from https://limassol-us-trip.netlify.app/list.json.
- Keep the structure valid JSON: `areas[]` with `id`, `name`, `tab`, optional `near` and `zones[]` (`id`, `name`, optional `near`), and `items[]`.
- An item has a unique `id` (never change or reuse one, ticks depend on it), `name`, and optional `short` (shown on the widget, 25 characters at most), `note`, `zone` (a zone id of its area) and `done`.
- Keep at most 7 areas, 7 zones in an area and 40 items in an area. A zone name has 15 characters at most.
- The site is public: no dates, hotels, bookings or other private details.
- Commit to `main`. Netlify deploys the site from there, and the widget reads the new list within about an hour.
