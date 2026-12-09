<div align="center">

# 🤖 ManagerX Discord Bot

### *Der intelligente All-in-One Bot für professionelles Community-Management*

<br>

[![Status](https://status.oppro-network.de/api/badge/6/status?style=for-the-badge)](https://status.oppro-network.de)
[![Version](https://img.shields.io/badge/Version-2.1.0-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://github.com/Oppro-net-Development/ManagerX/releases)
[![Next Release](https://img.shields.io/badge/Next_Release-v2.2.0-00D9FF?style=for-the-badge&logo=rocket&logoColor=white)](#-roadmap)
[![Last Commit](https://img.shields.io/github/last-commit/Oppro-net-Development/ManagerX?style=for-the-badge&logo=git&logoColor=white&color=F05032&label=Commit)](https://github.com/Oppro-net-Development/ManagerX/commits/main)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=for-the-badge&logo=opensourceinitiative&logoColor=white)](LICENSE)

<br>

**Entwickelt von** [**ManagerX Development**](https://github.com/ManagerX-Development) **|** ⚡ **Powered by OPPRO.NET Network™**

[**Webseite**](https://managerx-bot.de) • [**Dokumentation**](https://docs.managerx-bot.de)

---

</div>

<br>

## 🎯 Was ist ManagerX?

**ManagerX** ist ein hochmoderne Discord-Management-Lösung, die als Brücke zwischen stabiler Backend-Logik und intuitiver User-Experience fungiert. Entwickelt mit Fokus auf Performance, Sicherheit und Skalierbarkeit, bietet ManagerX alles, was moderne Communities für ein professionelles Management benötigen.

### 🌟 Kernvorteile auf einen Blick

<table>
  <tr>
    <td width="50%" valign="top">
      <h4>⚡ High Performance</h4>
      Optimierte Fast-Caches und eine asynchrone Architektur sorgen für minimale Latenzzeiten, auch bei großen Servern.
    </td>
    <td width="50%" valign="top">
      <h4>🛡️ Enterprise Security</h4>
      Umfassendes Anti-Spam-System, granulare Berechtigungen und detaillierte Audit-Logs für volle Kontrolle.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>🎨 Dynamic UI/UX</h4>
      Nutzung von modernsten Discord-Features wie <b>Containers</b>, <b>DesignerViews</b> und interaktiven Buttons.
    </td>
    <td width="50%" valign="top">
      <h4>🌐 Global Connectivity</h4>
      Verbinde deine Community mit unserem integrierten Globalchat oder nutze die API für externe Integrationen.
    </td>
  </tr>
</table>

<br>

---

## ✨ Feature-Highlights

### 📖 Wikipedia System (v2.0)
*Unser Stolz: Das vollständig integrierte Wikipedia-Interface.*
- **Echtzeit-Suche**: Schnelle Ergebnisse mit Autocomplete-Support.
- **Multilingual**: Unterstützt DE, EN, FR, ES, IT, JA, RU.
- **Interaktives Design**: Intuitive Steuerung über DesignerView (Buttons & Selects).
- **Zufällige Entdeckungen**: Lass dich von neuen Themen überraschen.
- **Smart Cache**: Blitzschnelle Ladezeiten durch intelligentes Daten-Management.

### 🛠️ Management & Moderation
- **Vollständiges Toolkit**: Vom einfachen Kick bis zum permanenten Ban mit Beweissicherung.
- **Automatisierung**: Auto-Moderation, Spam-Filter und automatisierte Rollenvergabe.
- **Temp-VC**: Dynamische Voice-Channels mit User-Steuerung und Auto-Cleanup.

### 🎮 Fun & Community
- **Interaktive Spiele**: 4Gewinnt, TicTacToe und mehr direkt in Discord.
- **Leveling**: XP-System mit Rank-Cards und Belohnungen für aktive Mitglieder.
- **Globalchat**: Ein sicheres Netzwerk zum serverübergreifenden Austausch.

<br>

---

## ⚙️ Technischer Stack

ManagerX basiert auf einem modernen und erweiterbaren Tech-Stack:

- **Core**: Python 3.10+ & [Pycord](https://pycord.dev)
- **Framework**: [Ezcord](https://github.com/ezcord-dev/ezcord) für schnelles Cog-Management
- **UI Components**: Discord Container & DesignerView (v2)
- **Database**: MariaDB (Standard) oder SQLite
- **API/Dashboard**: FastAPI & React/Vite (TailwindCSS)

<br>

---

## 🚀 Installation & Setup

### 📋 Voraussetzungen
- Python 3.10 bis einschließlich 3.13
- Node.js und npm nur, wenn der vorgebaute Dashboard-Build aktualisiert werden soll
- Ein Discord Bot Token (erhältlich im [Developer Portal](https://discord.com/developers/applications))
- Git (für die Source-Installation)

### 📦 Schnellstart (Linux/macOS)
```bash
# Repository klonen
git clone https://github.com/ManagerX-Development/ManagerX.git
cd ManagerX

# Python-Abhängigkeiten
python3 -m venv venv
source venv/bin/activate
pip install -r requirements/req.txt

# API, Dashboard und Bot starten
python main.py
```

### 🪟 Schnellstart (Windows)
```powershell
# Repository klonen
git clone https://github.com/ManagerX-Development/ManagerX.git
cd ManagerX

# Python-Abhängigkeiten
python -m venv venv
venv\Scripts\activate
pip install -r requirements\req.txt

# API, Dashboard und Bot starten
python main.py
```

Der aktuelle Frontend-Build wird als `build.zip` mit ausgeliefert. `main.py`
entpackt ihn bei Bedarf mit Pythons Standardbibliothek und stellt die Website
danach über FastAPI bereit. Auf dem Server wird dafür **kein Node.js und kein
npm** benötigt. Bei Änderungen am Frontend muss der Build lokal mit
`npm run build` erzeugt und `build.zip` aktualisiert werden. Im Build verwendet
das Frontend standardmäßig die relative API-Adresse `/v1`; für eine separate
API kann beim Build `VITE_API_URL` gesetzt werden.
Der Webserver bindet an den vom Hosting gesetzten Port `SERVER_PORT` oder `PORT`;
wenn beide fehlen, wird `api.port` aus `config/config.yaml` verwendet. Bei einer
Server-Zuweisung wie Port `24039` ist damit keine manuelle Portänderung nötig.

### Datenbank auswählen

Das Backend wird in `config/config.yaml` unter `database.backend` ausgewählt.
MariaDB bleibt Standard; für SQLite den Wert auf `sqlite` ändern. Die SQLite-Datei
liegt standardmäßig separat unter `data/sqlite/managerx.sqlite3`; den Pfad kannst
du über `database.sqlite.path` ändern. Der Ordner wird beim Start automatisch
angelegt. MariaDB-Zugangsdaten bleiben in `config/.env` (`DB_HOST`, `DB_PORT`,
`DB_USER`, `DB_PASSWORD` und `DB_NAME`). Ein Backend-Wechsel kopiert keine
vorhandenen Daten automatisch.

```yaml
database:
  backend: "sqlite" # mariadb oder sqlite
  sqlite:
    path: "data/sqlite/managerx.sqlite3"
```

### Roblox-Verifizierung

Die Verifizierung wird über ein Panel direkt auf dem Discord-Server gestartet,
das Administratoren im Dashboard unter **Einstellungen → Roblox-Verifizierung**
in einem Textkanal veröffentlichen. Das Panel hat einen Button für die
Roblox-Verifizierung. Ohne Gruppen-ID wird nur das Roblox-Konto verifiziert;
wenn der Server eine Roblox-Gruppen-ID einrichtet, werden Mitgliedschaft und
Rang automatisch mitgeprüft. Optional können exakten Rängen Discord-Rollen
zugeordnet werden. Zusätzlich kann eine allgemeine Verifizierungsrolle
eingerichtet werden, die auch ohne Gruppe vergeben wird. Dafür benötigt der Bot
**Rollen verwalten** und muss in der Rollenliste über allen Zielrollen stehen.

Trage in `config/.env` die Roblox-OAuth-App-Werte `RBX_CLIENT_ID`,
`RBX_SECRET` und `RBX_REDIRECT_URI` ein. Die Redirect-URI muss sowohl dort als
auch in der Roblox-App exakt übereinstimmen, zum Beispiel
`https://managerx-bot.de/v1/public/roblox/callback`. Aktiviere die Scopes
`openid` und `profile`. Beide Panel-Buttons verwenden den einmaligen OAuth-
Login. Die normale Variante verknüpft das Roblox-Konto; die optionale
Gruppenvariante prüft zusätzlich die konfigurierte Gruppe und weist
gegebenenfalls die Rang-Rolle zu.

### Discord-Ticket-System

Das Ticket-System wird im Server mit einer Person eingerichtet, die **Server
verwalten** darf:

1. `/tickets setup` wählen und Ticket-Kategorie, Support-Rolle, Log-Kanal,
   Ticket-Limit und optional Erinnerungen bei Inaktivität setzen (0 deaktiviert
   Erinnerungen).
2. Mit `/tickets add-category` Ticket-Bereiche anlegen. Optionale Fragen werden
   jeweils in eine eigene Zeile geschrieben (bis zu fünf Fragen pro Bereich).
3. Im Dashboard unter **Einstellungen → Ticket-System** Panel-Titel,
   Beschreibung, Farbe und optional ein eigenes PNG-, JPEG-, WebP- oder
   GIF-Banner (maximal 8 MB) konfigurieren.
4. Mit `/tickets panel` das Erstellungs-Panel im aktuellen Kanal posten.

Banner-Uploads werden öffentlich unter `/uploads/tickets/` bereitgestellt, damit
Discord sie im Panel anzeigen kann. Das Dashboard erlaubt Server-Administratoren
außerdem, Ticket-Kategorie, Support-Rolle, Log-Kanal, Ticket-Limit und
Inaktivitäts-Erinnerungen zu bearbeiten.

Das Support-Team kann Tickets über die Buttons übernehmen/freigeben und mit
`/tickets priority` priorisieren. Mit `/tickets add-user`,
`/tickets remove-user` und `/tickets participants` wird der Zugriff verwaltet.
Ticket-Ersteller und Support-Team können Tickets mit einem optionalen
Schließgrund schließen oder wieder öffnen. `/tickets list` zeigt Tickets,
`/tickets stats` die Kennzahlen.

Antwortvorlagen werden mit `/tickets template-add` gespeichert, mit
`/tickets template-list` angezeigt und mit `/tickets reply` im Ticket gesendet;
`{user}` und `{ticket_id}` sind verfügbare Platzhalter. In `/tickets setup`
kann eine Inaktivitäts-Erinnerung an das Team aktiviert werden (0 Stunden
deaktiviert sie). Beim Schließen wird ein Transkript mit Nachrichten, Anhängen
und Ticket-Aktivitäten im eingestellten Log-Kanal abgelegt. Transkripte werden
nicht automatisch gelöscht. Geschlossene Tickets kann das Support-Team löschen.





## 🤝 Support & Mitwirken

Brauchst du Hilfe oder möchtest du das Projekt unterstützen?

[![Discord](https://img.shields.io/badge/Discord-Join%20Now-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/9T28DWup3g)
[![GitHub Issues](https://img.shields.io/github/issues/Oppro-net-Development/ManagerX?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Oppro-net-Development/ManagerX/issues)

<br>

**ManagerX** wird mit ❤️ von [OPPRO.NET](https://oppro-network.de) entwickelt.
*Copyright © 2026 ManagerX Development • Lizenziert unter GPL-3.0*
