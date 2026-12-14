# README images

The images in `docs/images/` are made with `scripts/screenshots.py` (page helpers in `scripts/screenshots_page.js`) from the description in `docs/screenshots/shots.json`. Every
image exists twice, `<name>-light.png` and `<name>-dark.png`, rendered with the default Home Assistant theme in light
and dark mode. The README shows the right one with `<picture>` and `prefers-color-scheme`.

Style, the same in all repositories of the-cyberspace:

- 1200 CSS pixels wide including a 32 px margin in the page colour, device scale factor 2 (2400 px PNG files);
- cards in a grid with a 16 px gap and equal heights per row; nothing cut off, no browser chrome, no scroll bars;
- only public demo locations or generated demo data, never personal data;
- metadata stripped and the files optimised (lossless first, a 256-colour palette only above 250 KB).

## How to make them again

1. Start a **throwaway** Home Assistant test instance (for example the `ghcr.io/home-assistant/home-assistant`
   container with an empty configuration) and finish onboarding with language English. Never use your own Home
   Assistant: the script overwrites the dashboard `readme-shots` and may post demo states.
2. Set it up as described under "Test instance" below, and create a long-lived access token (profile → Security).
3. Run, with Playwright (Chromium) and Pillow installed (imagequant and pyoxipng are optional):

   ```bash
   HA_URL=http://test-ha:8123 HA_TOKEN=<token of the test instance> python3 scripts/screenshots.py
   ```

   `--only <name>` renders one image, `--optimize` only re-optimises the PNG files.
4. Look at every image in light and dark before you commit.

## Test instance

- Copy `custom_components/huis_en_buurt` to `<config>/custom_components/`, restart, and add the integration with the
  public demo address **Markt 1, Gouda** (the town hall). The sensors are `sensor.gouda_home_*` and
  `sensor.gouda_neighbourhood_*`.
- Home Assistant needs internet access for PDOK, CBS and 3DBAG, also for the setup dialog image.
