# Roomdrop

A Flask and SQLite file exchange for devices on the same trusted network. The creator uploads files and recipients join with a 12-character room code. The file list refreshes every four seconds.

## Run

Use Python 3.11 or newer. Run `python -m pip install -r requirements.txt` inside a virtual environment, then `python app.py`. Open http://127.0.0.1:3300. Run `python -m unittest` for transfer and access tests.

For LAN access in PowerShell, run `$env:HOST="0.0.0.0"` before starting the app. Open the host's private IP on port 3300 from another device. Only use trusted Wi-Fi. HTTP traffic is unencrypted.

## Storage and access

Room creation returns a separate upload secret stored in the creator's browser tab. Keep that tab open. Anyone with the room code can download files for one hour. The limit is 50 MiB per file. Files use random storage names under instance/. Run `python -m flask --app app cleanup` to delete expired files and records. Expiration blocks access immediately but does not run disk cleanup automatically. There is no total disk quota.
