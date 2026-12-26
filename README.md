# Pocket Analytics — Android rebuild

A Kivy Android project based on the supplied Pocket Analytics Python source, restyled around the attached black/gold dashboard with emerald and purple summary cards.

## What is included

- USD display throughout the app.
- Live expense entries, item/category/date/quantity/location/notes.
- Biggest purchase, spending total and recent-entry list on the home screen.
- Monthly budget, mean/day, safe/day and balance-left analytics.
- Quick Notes and Refund / Settlement Check.
- CSV import/export through Android's system document picker (no broad storage permission).
- SQLite database stored in Android's private app directory, with migration support for older database schemas.
- Portrait layout and bottom navigation styled to match the supplied reference.

## Build an APK (Linux or WSL2)

Buildozer needs the Android SDK/NDK and a Linux build environment. It is not installed in this ChatGPT build environment, so this source bundle is prepared for building but an APK has not been compiled or device-tested here.

1. Install Python 3.10/3.11, Java 17, Git, and Buildozer in Ubuntu/WSL2.
2. In this folder run:

   ```bash
   python -m pip install --upgrade pip setuptools wheel
   python -m pip install buildozer cython==0.29.36
   buildozer android debug
   ```

3. The debug APK will be created under `bin/`.
4. Install it on the Samsung phone with:

   ```bash
   buildozer android deploy run
   ```

Or copy the APK from `bin/` to the phone and install it. Allow installation from that source when Android prompts.

## Important notes

- The app uses local-only storage; no account or network connection is required.
- Existing app data from an older install is not automatically accessible to a newly signed APK if Android treats it as a different package/signature. Export a CSV from the old app first if possible, then import it into this rebuild.
- This project is source-ready, not a claim of a verified APK. The final install should be smoke-tested on the exact Samsung model and Android version.
