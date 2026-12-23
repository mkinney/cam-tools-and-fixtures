# Fixtures

CamCraft keeps workholding (vises, blocks, plates, chuck jaws) in a fixture library. The file format is `camcraft-fixtures/1`: each entry is a named mesh plus the datum it is placed by. You can import any STEP as a fixture and save it there.

- **`vendor-fetch/`** downloads vendors' free CAD models straight from the vendor's own site, using the URLs listed in `<vendor>/SOURCES.md`. Those files are the vendors' work, so they are **not** stored here. Run `python3 -I vendor-fetch/fetch.py fireball`, then import the STEP files.
  - Checked with CamCraft: all 25 [Fireball Tool](https://www.fireballtool.com/) models (tower, extension, pin and tooth blocks, and tables) import as fixtures at their stated sizes. They import centred on their own origin, not sitting at z=0.
- **[Saunders Machine Works](https://saundersmachineworks.com/):** `python3 -I vendor-fetch/fetch.py saunders` downloads all 122 STEP models listed on their product pages, about 330 MB. That covers fixture plates for many machines, the Gen3 modular vises and jaws, PuckChucks, pallets and pins.
- **Our own models** are in `models/`: parametric soft jaws for a 4 in vise (a step pair that seats the part 1/4 in below the jaw top, a V jaw with a plain jaw, and metal jaws with thin plastic faces for finishing), built in [SolidCraft](https://solidcraft.io/) from published dimensions, as `.sc` plus STEP. They are drawn but not yet machined; see `models/README.md`. Simplified vises, blocks and plates, and a `camcraft-fixtures/1` library, are planned.
