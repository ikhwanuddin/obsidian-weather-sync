# Obsidian Weather Sync

`cloud-sync/sync_weather.py` adds every condition Open-Meteo reports in today's
hourly weather to the `weather` list of today's existing daily note. Tags merge,
so morning cloud, afternoon sun, and evening rain all stay. Temperature tags:
`Freezing` at or below 0 °C, `Cold` above 0 °C and below 10 °C, `Hot` at or
above 25 °C.

It writes through a `vault-write` helper that edits the note via Obsidian, so
sync plugins see a normal edit instead of an external disk write.

### Config

Copy `cloud-sync/config.example.json` to `cloud-sync/config.json` (git-ignored)
and fill in:

- `latitude`, `longitude`: where the weather is checked. Two decimals (about
  1 km) is plenty for weather.
- `vault_dir`: absolute path to the Obsidian vault. Notes are expected at
  `Daily Journal/YYYY/MM Month/YYYY-MM-DD.md`.
- `vault_write`: absolute path to the `vault-write` helper.

### Open-Meteo

Open-Meteo's free API needs no account or API key for non-commercial personal
use. The provider's published limits are 10,000 calls/day and 300,000/month;
this sync makes 4 calls/day. Data is CC BY 4.0. This free endpoint is limited
to non-commercial use.

Weather is polled at 04:00, 10:00, 16:00, and 22:00 by the LaunchAgent. Hourly
weather comes from forecast-model data; past hours are archived forecasts, not
direct weather-station observations.

Set it up from this directory:

```sh
cd cloud-sync
uv sync
cp config.example.json config.json   # then edit it
sed "s|/path/to/obsidian-weather-sync|$(cd .. && pwd)|g" com.ikhwanuddin.obsidian-weather-sync.plist \
  > ~/Library/LaunchAgents/com.ikhwanuddin.obsidian-weather-sync.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.ikhwanuddin.obsidian-weather-sync.plist
```

It writes only the current day's existing note and does not create missing notes.
