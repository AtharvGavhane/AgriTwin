AGRI-TWIN DOCKER STARTER KIT

1. Close all old AgriTwin backend, serial bridge, weather collector and frontend
   terminals with Ctrl+C. Close Arduino Serial Monitor. Keep ESP32 connected.
2. Back up backend/agritwin.db after all writers stop. Extract this archive into
   D:\agritwin, merging folders without deleting any existing files.
3. In backend/app/database.py add `import os` with the imports and replace the
   DATABASE_PATH assignment with:

   DATABASE_PATH = Path(os.environ.get(
       "AGRITWIN_DATABASE_PATH",
       str(Path(__file__).resolve().parent.parent / "agritwin.db")
   ))

   Keep get_connection(), init_db(), and every table/index definition unchanged.
4. Start Docker Desktop (the script can also attempt to open it). Double-click
   Start-AgriTwin.bat. The first run builds Linux images, imports the old database
   into a named Docker volume and starts the services and Windows serial bridge.
   The original database remains untouched. The frontend's default backend URL
   is http://127.0.0.1:8000. Check that URL in Settings if needed.
5. Double-click Stop-AgriTwin.bat to stop the stack. Do NOT use docker compose
   down -v: that deletes the persistent database volume.

After migration, the active database is /data/agritwin.db in Docker, not the
original Windows database. Do not run the old backend or weather collector in
parallel. Run Docker verification commands from D:\agritwin:
  docker compose ps
  docker compose logs --tail 30 backend weather
  docker compose exec backend python -c "from app.database import get_connection; c=get_connection(); print(dict(c.execute('SELECT COUNT(*) AS total FROM sensor_readings').fetchone())); c.close()"

For serial logs use:
  Get-Content .\.agritwin-run\serial.log -Tail 20

If startup fails, use Stop-AgriTwin.bat, then inspect the error before retrying.
If PowerShell policy blocks the scripts, ask the administrator to authorize them;
do not weaken Windows security. The scripts do not bypass execution policy.
If npm ci or pip installation fails, send the exact build error. Dependencies
are selected for the current API only; the experimental ML model is not deployed.
Weather API access still requires internet. Only localhost ports are published.

These files are prepared against the shared backend snippets and V3 frontend
manifest. Docker image builds and Windows scripts require testing on your PC.
