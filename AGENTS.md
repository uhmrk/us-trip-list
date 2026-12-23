# US trip list
`list.json` is the only file to edit. `index.html` and an iPhone widget both read it.
- Keep the structure valid JSON: `areas[]` with `id`, `name`, `tab`, optional `near` and `zones[]` (`id`, `name`, optional `near`), and `items[]`.
- An item has a unique `id` (never change or reuse one, ticks depend on it), `name`, and optional `short` (shown on the widget, 25 characters at most), `note`, `zone` (a zone id of its area), `photo` (the exact name of a file on Wikimedia Commons) or `wiki` (the exact title of its English Wikipedia article), for the picture, and `done`.
- PICTURES MUST SHOW THE THING ITSELF. Look at every picture before you use it: right object, right color, no map, no collage, no person for a piece of clothing. `wiki` is only for real places, never for things to buy (the "T-shirt" article shows a red one on a woman). No picture is better than a wrong one.
- To find a picture, give the item `look`, what it must show in plain words ("snow tubing hill"), and push. The Action puts 12 numbered choices in `pics/choose/<item id>.jpg` and their names in `pics/choose/<item id>.json`. Look at them, write the best name into `photo`, and remove `look`. Nothing fits: use other words, or draw a simple one, 216x216, as `pics/own-<name>.jpg` with `"photo": "own-<name>.jpg"`. Reuse the drawn ones that fit.
- Keep at most 7 areas, 7 zones in an area and 40 items in an area. A zone name has 15 characters at most.
- The site is public: no dates, hotels, bookings or other private details.
- Commit to `main`. The site and the widget read the new list from there, the widget within about an hour.
- Ticks are not in this repository. The site and the widget share them at `https://limassol-us-trip.netlify.app/api/ticks` (GET all; POST `{"<item id>": [1 or 0, time in ms]}`). The latest one wins, and it overrides `done` in `list.json`. To tick or untick an item, POST it there or tap it on the site.
- `pics/` and `w/` are made by a GitHub Action from `photo` and `wiki`, for the widget. Do not edit it.
- A chain store goes under `nearby` (Chains), not under a city, unless that branch itself is special, such as the first Apple Store at Tysons or LEGO on Fifth Avenue.
- `at` of an area is its center as `[latitude, longitude]`. The widget compares it with the GPS of the phone to know the current area. Give each new area one. Never use dates for this.
- `cover` of an area is the Wikimedia Commons file that `covers/<area id>.jpg` was cropped from (1026x450, the subject in the upper half, because the lower half fades out). The widget and the site show that file at the top. For a new area add only the name: the Action makes the file. To change a picture, change the name and delete the old file.
