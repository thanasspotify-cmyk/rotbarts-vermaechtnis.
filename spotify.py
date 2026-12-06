"""Spotify-Anbindung (nur Standardbibliothek). Das Spiel steuert deine Spotify-App fern: Start/Pause, Lied wechseln,
Lautstärke und Anzeige des laufenden Titels. Die Musik selbst spielt in der Spotify-App, nicht im Spiel.
Nötig: eigene App auf developer.spotify.com (Client-ID), Redirect-URI http://127.0.0.1:8898/callback, Spotify Premium für die Fernsteuerung."""
import base64, hashlib, json, queue, secrets, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pfade
DATEI = pfade.datei("spotify_konfig.json")
PORT = 8898
REDIRECT = f"http://127.0.0.1:{PORT}/callback"
SCOPE = "user-read-playback-state user-modify-playback-state user-read-currently-playing"
AUTH, TOKEN, API = "https://accounts.spotify.com/authorize", "https://accounts.spotify.com/api/token", "https://api.spotify.com/v1"

class Spotify:
    def __init__(self):
        self.cfg = {}
        try: self.cfg = json.loads(DATEI.read_text(encoding="utf-8"))
        except (OSError, ValueError): pass
        self.status = "Nicht verbunden"; self.titel = ""; self.spielt = False; self.lautstaerke = None
        self.warte = False; self._befehle = queue.Queue(); self._lauf = True
        threading.Thread(target=self._schleife, daemon=True).start()

    # ---- Einstellungen
    def speichern(self):
        try: DATEI.write_text(json.dumps(self.cfg), encoding="utf-8")
        except OSError: pass
    @property
    def client_id(self): return self.cfg.get("client_id", "")
    def setze_id(self, text):
        self.cfg["client_id"] = text.strip(); self.speichern()
    @property
    def verbunden(self): return bool(self.cfg.get("refresh"))
    def trennen(self):
        for k in ("access", "refresh", "ablauf"): self.cfg.pop(k, None)
        self.speichern(); self.status = "Nicht verbunden"; self.titel = ""; self.spielt = False

    # ---- Anmeldung (PKCE, kein Geheimnis nötig)
    def verbinden(self):
        if not self.client_id: self.status = "Zuerst die Client-ID eintragen."; return
        if self.warte: return
        self.warte = True; self.status = "Browser öffnet sich. Erlaube den Zugriff ..."
        threading.Thread(target=self._anmelden, daemon=True).start()

    def _anmelden(self):
        try:
            prüf = secrets.token_urlsafe(64); zustand = secrets.token_urlsafe(12)
            chall = base64.urlsafe_b64encode(hashlib.sha256(prüf.encode()).digest()).rstrip(b"=").decode()
            ergebnis = {}
            class H(BaseHTTPRequestHandler):
                def do_GET(s):
                    q = urllib.parse.parse_qs(urllib.parse.urlparse(s.path).query)
                    if "code" in q and q.get("state", [""])[0] == zustand: ergebnis["code"] = q["code"][0]
                    elif "error" in q: ergebnis["fehler"] = q["error"][0]
                    s.send_response(200); s.send_header("Content-Type", "text/html; charset=utf-8"); s.end_headers()
                    s.wfile.write("<h2>Verbunden. Du kannst dieses Fenster schließen und zum Spiel zurückgehen.</h2>".encode() if "code" in ergebnis
                                  else "<h2>Anmeldung fehlgeschlagen.</h2>".encode())
                def log_message(s, *a): pass
            srv = HTTPServer(("127.0.0.1", PORT), H); srv.timeout = 1
            url = AUTH + "?" + urllib.parse.urlencode({"client_id": self.client_id, "response_type": "code", "redirect_uri": REDIRECT,
                  "code_challenge_method": "S256", "code_challenge": chall, "scope": SCOPE, "state": zustand})
            webbrowser.open(url)
            ende = time.time() + 180
            while time.time() < ende and not ergebnis: srv.handle_request()
            srv.server_close()
            if "code" not in ergebnis: self.status = "Anmeldung abgebrochen oder abgelaufen."; return
            self._token_holen({"grant_type": "authorization_code", "code": ergebnis["code"], "redirect_uri": REDIRECT, "code_verifier": prüf})
            self.status = "Verbunden. Starte in der Spotify-App einen Song."
        except Exception as e:
            self.status = f"Fehler bei der Anmeldung: {e}"
        finally: self.warte = False

    def _token_holen(self, daten):
        daten["client_id"] = self.client_id
        r = urllib.request.Request(TOKEN, urllib.parse.urlencode(daten).encode(), {"Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(r, timeout=15) as a: j = json.loads(a.read())
        self.cfg["access"] = j["access_token"]; self.cfg["ablauf"] = time.time() + j.get("expires_in", 3600) - 60
        if j.get("refresh_token"): self.cfg["refresh"] = j["refresh_token"]
        self.speichern()

    def _zugang(self):
        if time.time() > self.cfg.get("ablauf", 0):
            self._token_holen({"grant_type": "refresh_token", "refresh_token": self.cfg["refresh"]})
        return self.cfg["access"]

    def _api(self, methode, pfad, daten=None):
        r = urllib.request.Request(API + pfad, method=methode, data=b"" if methode in ("PUT", "POST") else None,
                                   headers={"Authorization": "Bearer " + self._zugang()})
        with urllib.request.urlopen(r, timeout=10) as a:
            t = a.read(); return json.loads(t) if t else {}

    # ---- Befehle (laufen im Hintergrund, blockieren das Spiel nie)
    def befehl(self, name, wert=None): self._befehle.put((name, wert))
    def umschalten(self): self.befehl("pause" if self.spielt else "play")

    def _schleife(self):
        letzte = 0
        while self._lauf:
            try: name, wert = self._befehle.get(timeout=.5)
            except queue.Empty: name = None
            if not self.verbunden: continue
            try:
                if name == "play": self._api("PUT", "/me/player/play"); self.spielt = True
                elif name == "pause": self._api("PUT", "/me/player/pause"); self.spielt = False
                elif name == "next": self._api("POST", "/me/player/next")
                elif name == "prev": self._api("POST", "/me/player/previous")
                elif name == "laut": self._api("PUT", f"/me/player/volume?volume_percent={int(wert)}")
                if name or time.time() - letzte > 4:
                    if name: time.sleep(.6)
                    letzte = time.time(); self._lesen()
            except urllib.error.HTTPError as e:
                if e.code == 404: self.status = "Kein aktives Gerät: öffne Spotify und starte einen Song."
                elif e.code == 403: self.status = "Dafür braucht Spotify ein Premium-Konto."
                elif e.code in (400, 401): self.status = "Anmeldung abgelaufen: bitte neu verbinden."
                else: self.status = f"Spotify-Fehler {e.code}"
            except Exception as e:
                self.status = "Keine Verbindung zu Spotify."

    def _lesen(self):
        j = self._api("GET", "/me/player")
        if not j or not j.get("item"):
            self.titel = ""; self.spielt = False; self.status = "Verbunden. Starte in der Spotify-App einen Song."; return
        i = j["item"]; self.titel = f'{i["name"]} - {", ".join(a["name"] for a in i["artists"])}'
        self.spielt = bool(j.get("is_playing")); self.status = "Spotify verbunden"
        self.lautstaerke = (j.get("device") or {}).get("volume_percent")
