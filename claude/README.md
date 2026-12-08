# APPrevine
1. API (Node 22.5+; use 24 se pedir flag do SQLite): `cd server && npm start`  (avisos por ntfy: defina NTFY_PREFIXO)
2. Site: `cd web && npm install && npm run dev`
3. Flutter: `cd flutter && flutter create . && flutter run`  (permita HTTP no Android: `android:usesCleartextTraffic="true"`)
Mapas oficiais: exporte GeoJSON (WGS84) do painel SMAMUS, IPH/UFRGS ou SGB e rode `node server.js importar arquivo.geojson "Fonte"`.
