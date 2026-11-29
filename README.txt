FIFA 27 — MAJOR EXPANSION
========================
Unofficial offline football game with optional private multiplayer.

PLAY OFFLINE
Extract the ZIP. Open FIFA_27.html in Chrome. Keep your previous game and export a backup of your club before replacing it. The file name remains unchanged. Existing browser saves are retained when the browser makes them available at the same storage origin/path.

PLAY WITH A FRIEND
Python 3 is required only for online play. Open Start_Online_Mac.command or Start_Online_Windows.bat, or run python3 room_server.py from the extracted folder. Keep the server running. Host opens http://localhost:8765; friend opens the reachable LAN address printed by the server. Both must use the same server. Choose Online Friendlies, create a room, share the code, ready up, and start. For Ultimate squads, create/import each player's club on the server's URL and choose Ultimate friendlies. The game uses each player's starting XI. The host runs the simulation. After the result return to the room to play again.

This distribution is ready for public web-service deployment (see DEPLOY_FIRST.txt), but is not already hosted. Both players must use the same deployed HTTPS URL. Do not expose the local development server directly to the internet. This is a trusted-friends implementation, not a secure competitive matchmaking service. Chrome separates file and HTTP storage; export/import your club to move it between them.

CONTROLS
Existing keyboard/mouse controls retained. Z shields/jockeys; C performs an eligible skill move. The new Match Experience settings select skill preference, stadium, weather, adaptive difficulty and controller options. Standard-mapped controllers: left stick or D-pad move; A/Cross pass or tackle; B/Circle shoot; X/Square lob; Y/Triangle skill; LB/L1 switch; RB/R1 finesse; RT/R2 sprint; LT/L2 shield/jockey; Start/Options pause. Connect controller and press a button in Chrome. Hardware mapping can vary. Local co-op has a second player input mapping described in the game.

FEATURE GUIDE
Gameplay: improved keeper prediction, dives, physical collisions, shielding, movement-sensitive shot error, star-limited skills, adaptive AI pressure, running variation, rare injuries and medical substitutions, wet/snow physics, adjusted offside, optional handball and advantage rules. New presentation: entrance/lineup overlay, halftime stats and advice, restart camera shots, existing celebrations and trophy graphic. Stadium selection has four presets plus name and accent customization. Procedural models/animations are not original EA assets.
Ultimate: eight custom Icons/Heroes, simulated TOTW items, rarity artwork, pack reveal, hourly market price variation, comparison screen, three-slot formation SBC, weekly challenge, additional evolution paths. Existing season rewards, login rewards, collection, kits and transfers retained. Special-item ratings are estimates; legend portraits are not supplied.
Career: contracts, wages, renewals, transfer bids, wage negotiations, youth and morale retained, club season award, board confidence and transfer-calendar indicators, custom career cups, simplified Liga MX two split tables and top-eight single-leg playoffs. Release clauses are displayed but not a complete clause-trigger system. No authentic full transfer deadline day, worldwide Ballon d'Or, manager firing or job offers added.
Competitions: offline Champions/Europa/domestic cup variants, 32-country knockout World Cup, customizable 4/8/16-team cups with knockout or groups followed by knockout. Formats are simplified rather than exact official competitions.
Kick Off: penalties, 5-a-side on the normal pitch, Be a Pro and local co-op. Existing practice modes retained. No authentic street VOLTA environment or historical club teams. Online: private Ultimate vs Ultimate, rematch, ping display and W/D/L record. Public hosting, full reconnect, spectator mode and online tournaments are not included.

TESTING
Chromium tests with simulated browser storage and blocked external image downloads: 90 formation layouts across three widths, 120-second clock thresholds, selector navigation, skills, match simulation, settings, special purchases, pricing, comparisons, SBC setup, cup brackets, career simulation, Liga MX split, simulated gamepad input and mode initialization. Separate two-client tests connected through a local HTTP test bridge verified distinct Ultimate squads, match initialization, opposing results and rematch. No JavaScript page errors reported in those tests. These are targeted checks, not exhaustive full matches, real controllers, live internet play, or testing your existing save files. Missing/low-resolution player portraits remain. Keep backups.
