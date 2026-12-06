# AgriTwin frontend 2.0
A replacement for the supplied standalone HTML prototype. It preserves the original green theme, soybean reference image and crop viewer concept, and uses a lightweight Vite / JavaScript application with local Three.js. It is not a patch to the separate Next.js source, which was not supplied.

## Windows / VS Code setup
1. Stop any old frontend running on port 3000 (Ctrl+C in that frontend terminal only). Keep your existing FastAPI and serial bridge terminals running.
2. Extract the ZIP. Move the included `AgriTwin-Frontend` folder to `D:\agritwin\AgriTwin-Frontend` (leave the previous `frontend` directory as backup).
3. In a new PowerShell terminal:

```powershell
cd D:\agritwin\AgriTwin-Frontend
npm install
npm run dev
```

Open http://127.0.0.1:3000. Node 20.19+ or 22.12+ recommended (use an actively supported Node version). Initial dependency installation needs internet. Do not open `index.html` as a local file. If PowerShell blocks npm.ps1, use `npm.cmd install` and `npm.cmd run dev`.

## API integration
The frontend calls the existing FastAPI server at http://127.0.0.1:8000 by default. Its existing CORS allowlist includes port 3000 for localhost and 127.0.0.1. No database, firmware, or Python changes are required for local testing. API base URL and coordinates can be changed in Settings; defaults are the existing Solapur-area coordinates, not an inferred or precise farm location.

- GET `/health`
- GET `/api/sensors/latest`
- GET `/api/sensors/history?limit=100`
- GET `/api/weather/forecast?latitude=...&longitude=...`
- GET `/api/twin/status?latitude=...&longitude=...`
- GET `/api/recommendation/latest?latitude=...&longitude=...`

Sensor and history polling is 10 seconds by default (adjustable 10–120); weather and twin refresh every ~5 minutes, recommendation every ~2 minutes, and manual Refresh forces all requests. Weather polling is slower to reduce duplicate Open-Meteo calls. If a recommendation is stale or no longer matches the latest relative moisture, the UI withholds that recommendation and asks for an updated one. Sensors older than two minutes are stale. No random fake live data. Last known cached values can remain visible if an API fails and should not be treated as fresh.

## Navigation & language
Nine hash-based views support browser back/forward and mobile drawer navigation. English, Hindi and Marathi are selected from the top bar; preference and farm settings persist in this browser. The assistant answers in the selected language, using predefined intents (soil readings, weather, irrigation advice, sensor status, ML status). It is not an LLM, does not use paid services, and cannot answer arbitrary agricultural questions. Changing language clears the conversation. No voice input/output.

## Crop view
The default botanical reference is cropped from the supplied `assets/plant-preview.png`; it is an illustration supplied by the user, not a verified photograph of the user's farm. The Explore 3D tab builds a procedural soybean model with textured, curved leaflets, branching veins, irregular stems, hanging pods, soil and shadows. Drag, zoom, rotate, reset; touch gestures on supported devices. Three.js is imported from npm (not CDN). A static reference remains if WebGL or the module fails. The 3D model is not photogrammetry, a scanned plant or a measurement-based crop-health model. For a genuinely photorealistic 3D specimen, a licensed high-quality GLB/glTF plant scan should be supplied and imported later.

## ML and irrigation
The ML page displays the confirmed offline test metrics and sample 15.0 -> 14.38 % VWC prediction, labeled as non-live. Local ESP32 reports relative moisture, not VWC. Live ML is unavailable pending calibration, sufficient historical readings and local validation. Rule-based recommendations are experimental, not crop-specific, and do not control a pump. A 0% reading may be an open-air sensor or calibration problem; verify it before watering. No fabricated crop health score. Forecast is daily, not rolling 24h.

## Build & deployment
```powershell
npm run build
npm run preview
```
Vercel: choose Vite framework, root folder `AgriTwin-Frontend`, output `dist`. Set `VITE_API_BASE_URL` to a deployed HTTPS FastAPI URL and add the exact Vercel origin to FastAPI CORS; an HTTPS Vercel site cannot use a local HTTP backend reliably and other users cannot reach your localhost. Browser settings can override the default URL. Restart / rebuild after env changes. For production, add backend authentication/authorization and suitable request caching/rate limiting before exposing private farm data. Do not include `.env.local`, `node_modules`, `dist` in Git. Commit generated `package-lock.json` after installing.

## Testing status
JS syntax checked. Dashboard rendered with injected mock API data in a local browser. Network and browser navigation policy in the authoring environment prevented normal Vite dependency installation, real API end-to-end tests and actual Three.js/WebGL testing. Run locally and verify all routes, language switching, CSV export, weather, sensor connectivity and the 3D controls. No live farm API was accessed by the authoring environment. 
