Rotbarts Vermächtnis

Start unter Windows
1. Python 3 von python.org installieren (beim Installieren "Add python.exe to PATH" anhaken).
2. ZIP-Datei vollständig entpacken.
3. Start_Windows.bat doppelklicken. Beim ersten Mal werden Bibliotheken geladen (Internet nötig),
   danach berechnet das Spiel Texturen und Musik (ca. 20 Sekunden, nur einmal).

Start unter Mac/Linux:  pip install -r requirements.txt  und dann  python3 spiel.py

Steuerung
   WASD laufen, Shift rennen, Leertaste springen, E oder Linksklick benutzen (halten = graben)
   Tab oder B: Menü mit der Maus bedienen (Upgrades, Schaufeln, Kisten, Haustiere, Erfolge, Einstellungen)
   Esc: Menü / Einstellungen.  V: Ansicht wechseln.  F11: Vollbild.  F3: Bildrate.  F: Erfolge.
   Kaufen (Upgrades, Schaufeln, Kisten) geht am Händlerstand links. Kisten öffnen und Haustiere ausrüsten überall.

Spielidee
   30 Inseln. Graben, Beute verkaufen, Upgrades kaufen, Flaschen am Leuchtturm lesen, bis das Kartenstück auftaucht,
   Überfahrt bezahlen und weitersegeln. Tiefer gegrabene Felder bringen mehr Wert und häufiger Kisten.
   15 Schaufeln (jede viel stärker), 5 Kistenarten, 32 Haustiere mit Stufen (bis 20), 57 Erfolge.
   Ausgelegt auf rund 300 Stunden (simuliert mit balance.py, nicht von Hand durchgespielt).
   Spielstand, Einstellungen und Spotify-Daten liegen in einem festen Ordner (Windows: %APPDATA%\RotbartsVermaechtnis),
   nicht im Spielordner. Neue Version irgendwohin entpacken und starten: der Fortschritt ist sofort da.
   Ein alter Spielstand aus einem Ordner daneben wird beim ersten Start automatisch übernommen.

Updates
   Das Spiel sucht beim Start nach neuen Versionen (Online-Archiv auf GitHub). Menü, Einstellungen: "Jetzt aktualisieren", danach neu starten.
   Spielstand und Einstellungen bleiben dabei erhalten. Die alten Dateien liegen als Sicherung im Ordner _vor_update.

Musik
   Drei Rap-Instrumentals (Boom-Bap, Trap, Bounce) werden vom Programm selbst erzeugt und liegen danach im Ordner ton.
   Gesang gibt es nicht. Eigene Lieder (.mp3 .ogg .wav) in den Ordner "musik" legen, sie laufen nach den Beats.

Spotify (Menü, Reiter Musik)
   Das Spiel steuert deine Spotify-App fern (Start/Pause, Lied wechseln, Titelanzeige). Die Musik spielt in der Spotify-App.
   Nötig: Spotify Premium und die laufende Spotify-App mit gestartetem Song.
   Einmalig: auf developer.spotify.com/dashboard eine App anlegen, als Redirect-URI http://127.0.0.1:8898/callback eintragen,
   die Client-ID im Spiel einfügen, "Mit Spotify verbinden" klicken und im Browser zustimmen. Es wird kein Passwort im Spiel eingegeben.

Grafik
   Lebendige Welt: wiegende Palmen, kreisende Möwen, Strandkrabben, Atmung, Sandspritzer, Gold-Popups. Kräftigere Farben.
   Hell und sauber im Stil eines Putz-Simulators. Im Menü unter Einstellungen: Tag, Abend oder Nacht (Sternenhimmel).
   Start_Windows_vsync.bat koppelt die Bildrate an den Monitor, Start_Windows_leicht.bat schaltet Kantenglättung ab.
