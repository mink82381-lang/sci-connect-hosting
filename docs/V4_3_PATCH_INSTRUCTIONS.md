# SCI Connect V4.3 Motion Patch — Safe Update from V4.2

**Designed for users who already have SCI Connect V4.2 on Windows with saved records.**

1. Stop the existing SCI Connect server (`Ctrl+C` in its terminal window).
2. Make a backup copy of your current extracted `SCI_Connect_V4_2` directory, including `data/` and `uploads/`.
3. Open the current SCI Connect V4.2 project folder (the folder with `START_SCI_CONNECT.bat` and `static/`).
4. Extract the **contents** of `SCI_Connect_V4_3_Motion_Patch.zip` directly into that folder, allowing Windows to replace existing static files and merge the new `static/assets/motion` directory. Do not extract an extra nested project folder.
5. Start using the same `START_SCI_CONNECT.bat` and open `http://127.0.0.1:8000`.
6. For updated offline assets, refresh in Chrome/Edge (`Ctrl+Shift+R`) and, if necessary, reload a second time after the service worker activates.
7. Open homepage or Sign In. You should see the animated original data-signal video behind the SCI 3D logo on a normal desktop, a **Pause background** control, and the new SCI type ribbon on the homepage. On mobile or reduced motion, expect a poster image.

**The patch contains only frontend/asset files, generator, version and documentation.** It does NOT contain or replace `data/*.sqlite3`, `uploads/`, password hashes or institutional records. No database migration or new Python dependencies are required.

If a future V4.2 release has independently edited `static/app.js`, review and merge changes rather than blindly overwriting them. This patch targets the V4.2 ZIP supplied in this conversation.
