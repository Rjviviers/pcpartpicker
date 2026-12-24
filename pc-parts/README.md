# PC builder

Shows second-hand PC parts from carbonite.co.za and helps you pick a build, for personal use.

1. Unzip the folder anywhere on your computer.
2. Double-click `Start PC parts list.bat`. It needs Python 3 and nothing else.
3. The page opens in your browser. Close the black window to stop the app.

Pick a part type and press Refresh to update only that type, or refresh all parts.
Pages load at least 2 seconds apart, and only when you press Refresh.

- Each section shows its 30 most recently active posts, if they were first posted less than 5 months ago. Wanted, closed and "feeler" posts are left out.
- "Check" means the seller mentioned several amounts. "See post" means no price could be read.
- The list is saved in `data.json`. So is your build. Delete that file to start over.
- To run the tests: `python tests/test_reader.py`, `python tests/test_specs.py` and `python tests/test_share.py`

## Dashboard and filters

- On the dashboard, set your budget, socket, graphics card, memory, drive and a maximum price per part. They are saved.
- The dashboard suggests a cheap part of each type that matches and doesn't clash with the others.
- "To check" means the post leaves out something you asked for, so open it before you decide.
- In Browse parts, each part type has its own filters, such as socket for CPUs, and type and speed for memory.

## Changing the app

`Start with live reload.bat` opens the app at http://localhost:5173 and updates it as files are saved. It needs Node.js 22 or newer
as well as Python.

The page's source is in `ui`. After changing it, run `npm run build` there to update `index.html`, which the normal app uses.

## My build

- Press Add next to a part. Adding a second CPU, graphics card, motherboard, power supply or case replaces the first.
- Change a part's price if you agree a different one with the seller.
- To share the build, save the share page and send the file, or copy the list as text. Both link to each advert and leave out your budget.
- The fit checks read the seller's words, so confirm sockets and sizes with the seller before paying.
- The power supply figure is a rough estimate with 30% headroom.
- The app does not check cooler height, graphics card length or which drive slots a motherboard has.
