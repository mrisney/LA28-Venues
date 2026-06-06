// Template — copy to config.local.js (gitignored) and fill in your token.
//   cp web/config.local.example.js web/config.local.js

// Public Mapbox token (pk.*). Safe to expose in-browser; restrict it to your
// domain at account.mapbox.com for production.
window.MAPBOX_TOKEN = "pk.REPLACE_ME";

// Optional base map style override.
// window.MAPBOX_STYLE = "mapbox://styles/<user>/<styleid>";

// Transit routing service URL (used by the "Transit" trip mode).
//   DEV (Mac)        : http://localhost:8001/route   (uvicorn direct, CORS)
//   PROD (your Apache): /la28-api/route               (ProxyPass → :8201)
// If omitted, the app defaults to "/api/route".
window.TRANSIT_API = "/la28-api/route";
