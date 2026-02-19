# Water Level Monitoring — Setup

Follow these steps on a new Windows laptop to set up and run the app.

1) Create and activate a Python virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1    # PowerShell
# or: .\venv\Scripts\activate   # cmd.exe
```

2) Install dependencies

```powershell
pip install -r requirements.txt
```

3) Initialize the MySQL database

Use a MySQL client (MySQL CLI / Workbench) to run:

```powershell
# From project root (Windows PowerShell)
mysql -u root -p < db_init.sql
```

4) If using a CH340 USB-serial adapter, install the CH340 driver so the device appears as a COM port.

5) Configure `app.py` if needed:
- Edit the `SERIAL_PORT` value (default `COM3`) and `db_config` credentials.

6) Run the app

```powershell
python app.py
```

Notes:
- The Flask server runs with `debug=False` and `use_reloader=False` to prevent serial port conflicts.
- If you prefer, you can export the DB credentials to environment variables and update `app.py` accordingly.