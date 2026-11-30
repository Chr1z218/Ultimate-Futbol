FOOTBALL 27 — Gameplay & Career Overhaul (phase 1)
Based on Career Challenge Update. Existing data formats, profiles, rosters and server retained.

New: 7 tactical difficulty levels without speed/OVR boosts, score-sensitive team positioning, attribute/pressure/fatigue-based shot/pass errors, 19 adjustable sliders per team, Authentic/Competitive/Custom presets, 4 separate career realism settings, season growth profiles and aging, more demanding transfers and manager confidence, corrected wage/sponsor coverage, form/fatigue-aware simulation, weighted pack/draft draws and first-card odds, progressive draft difficulty, Ultra Low and High rendering options.

Career realism controls are below the career navigation. Gameplay sliders: Match experience. They apply in offline full-pitch matches, not multiplayer, drills or special small-sided modes. First-card pack probability is not whole-pack probability; later cards are drawn without replacement. Ultra Low keeps previous low-memory features and limits canvas DPR to 0.52 / 260k pixels.

Tests: 38 JS blocks syntax checked; headless Chromium isolated desktop and mobile-viewport tests: career creation, separate Hardcore/Professional selections, 3 training drills, Ultra Low match start, separate slider input, preset, sample pack pulls, Manager Career fixture simulation and wage ledger, 11 unique draft cards and round 3 World Class match initialization. Remote portrait requests blocked during tests. No full-season, whole-game, physical 2 GB, real multiplayer or old-save migration verification. Prior online server and manual cloud saves unchanged; persistent backend disk needed for dependable cloud saves.

Not complete: full requested all-mode rewrite, interactive simulation expansion, Clubs overhaul, new international career systems, advanced negotiations/world-market overhaul, new graphics/animations, permanent cloud infrastructure, all-mode automated testing.

Deploy: replace FIFA_27.html in existing repository, commit and redeploy. If not already running Gameplay 2 server, use included room_server.py as well. Keep existing URL for browser saves. Export your saves before updating.
