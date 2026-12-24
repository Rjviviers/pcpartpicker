# PC builder

Shows second-hand PC parts from carbonite.co.za and helps you pick a build, for personal use.

1. Unzip the folder anywhere on your computer.
2. Double-click `Start PC parts list.bat`. It needs Python 3 and nothing else.
3. The page opens in your browser. Close the black window to stop the app.

Pick a part type and press Refresh to update only that type, or refresh all parts.
Pages load at least 2 seconds apart, and only when you press Refresh.

- Each section shows its 30 most recently active posts. Wanted, closed and "feeler" posts are left out.
- "Check" means the seller mentioned several amounts. "See post" means no price could be read.
- The list is saved in `data.json`. So is your build. Delete that file to start over.
- To run the tests: `python tests/test_reader.py` and `python tests/test_specs.py`

## My build

- Press Add next to a part. Adding a second CPU, graphics card, motherboard, power supply or case replaces the first.
- Change a part's price if you agree a different one with the seller.
- The fit checks read the seller's words, so confirm sockets and sizes with the seller before paying.
- The power supply figure is a rough estimate with 30% headroom.
- The app does not check cooler height, graphics card length or which drive slots a motherboard has.
