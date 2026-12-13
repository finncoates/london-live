# What's on the map: UK (and beyond)

Checked 23 Nov 2026 on the live site and locally, city by city. **Live** = real positions or live predictions.
**Timetable** = placed where the timetable says it should be now (no live report). Every vehicle sits on its line.

## UK at a glance

| Transport | Where | How it's shown | Source |
|---|---|---|---|
| Tube, DLR, Overground, Elizabeth line, trams, cable car, river buses | London | **Live** (from TfL arrival predictions) | TfL, shared through the relay |
| London buses | London | **Live** (from predictions), up to 30 routes around you at street zoom | TfL |
| Buses | England | **Live GPS** | Bus Open Data Service (BODS) |
| Buses | Scotland, Wales, Northern Ireland | **Live GPS** (where operators share) | bustimes.org |
| Coaches | GB | **Live GPS** (National Express, FlixBus, Citylink…) | BODS / bustimes.org |
| National Rail | GB | **Live** where a nearby station board lists the train; **every other train from the timetable** | National Rail boards (RDM) + Transitous |
| NI Railways | Northern Ireland | **Timetable** | Transitous |
| Eurostar | Both ways: St Pancras ⇄ Paris, Brussels, Lille, Amsterdam | **Live** when on the St Pancras board, otherwise **timetable**, along HS1 and the Channel Tunnel | National Rail boards + Transitous |
| Trams/metros | Edinburgh | **Live GPS** | Transport for Edinburgh |
| Trams/metros | Manchester, Sheffield, Birmingham, Blackpool, Tyne & Wear Metro, Glasgow Subway | **Timetable** | Operators' published timetables (baked into the app) |
| Ferries | Every timetabled UK ferry (CalMac, Red Funnel, Wightlink, Hovertravel, Orkney, Gosport, Brittany Ferries…) | **Timetable**, on the sea route | Transitous |
| Mersey Ferries | Liverpool | **Timetable** | baked timetable |
| Bikes and scooters | London (+ where shared) | **Live** docks/vehicles | TfL / GBFS |

Checked city by city: London, Manchester, Birmingham, Leeds, Liverpool, Newcastle, Sheffield, Nottingham, Bristol,
Cardiff, Swansea, Edinburgh, Glasgow, Aberdeen, Inverness, Belfast, Blackpool, Southampton, Brighton, Norwich,
Plymouth, Oxford, Cambridge, York, Isle of Wight.

## What isn't visible (or isn't live), why, and how it could be

| Missing | Why | How to get it | Effort / cost |
|---|---|---|---|
| **Exact live position of every National Rail train** | The public departure boards only list trains from the station on; the rest are shown from the timetable | **Darwin**: the server is **built and tested** (
ail/darwin, see its SETUP.md); the relay and map already switch to it when it's connected. It needs the always-on machine (Oracle free tier). The Darwin key goes on that server, not the relay | Free. You: create the Oracle account (needs a card for verification), then ~15 min to install |
| **Nottingham trams (NET)** | NET publishes no open timetable or live feed (not in Bus Open Data, not in Transitous). Lines are drawn, no trams | Ask NET (Transdev) for their GTFS timetable, or register for Traveline's TNDS dataset and check whether it includes NET | Free; an email/registration by you |
| **Manchester Metrolink live** | Shown from the timetable (every tram, on its line) | TfGM's developer portal has stopped issuing new live keys, so there's no free route today. If it reopens, add the key as `TFGM_KEY` on the relay (already supported) | Waiting on TfGM |
| **First Bus in Glasgow and Aberdeen** | First doesn't share live positions in Scotland (England's are in BODS by law; Scotland has no such rule) | Nothing open; only First's own app. The routes are drawn | — |
| **Live trams/metros elsewhere** (Sheffield, Birmingham, Blackpool, Tyne & Wear, Glasgow Subway) | No public live feed (Tyne & Wear has an unofficial one) | Timetable for now; Nexus (Tyne & Wear) could be added from its unofficial API | Small |
| **Live ferries** | Ferries are shown from the timetable | Ship positions (AIS) through aisstream.io (free key) on the same Oracle server | Free; needs the server |
| **Heritage railways, cliff railways, airport shuttles** | Not in open timetables | Mostly no data | — |
| **London buses away from you** | By design: only routes near you at street zoom (thousands of buses would slow phones) | — | — |

## Beyond the UK (new)

Anywhere without its own feed now shows the trains, trams, metros and ferries running (buses close up) from
**Transitous** open timetables, with their routes drawn as lines. Checked: **Ireland** (Dublin: Irish Rail + Luas),
**France** (Lyon: TGV, OUIGO, metro, trams; rural France: TGV/TER). Dense Paris is very heavy: it works with small
map tiles but the first view can be slow or miss some vehicles.
Live already (own feeds): Finland/Helsinki, Norway, Berlin, Boston, Tallinn, Gdańsk, Vilnius.
**Ready for the Oracle machine** (rail/darwin/SETUP.md; one command, `connect.ps1`): besides Darwin, the server reads big live feeds the relay can't: every bus, tram and metro live in **the Netherlands**, **Rome**, **Kraków**, **Brisbane** and **Tokyo's Toei buses** (no keys; tested), plus **live ferries by AIS** (free AISStream key), **Ireland's live buses** (free NTA key) and **Tokyo Metro** (free ODPT key). The map hides a city's timetable vehicles only where its live feed has that kind (Amsterdam's metro stays from the timetable; Rotterdam's goes live).

**Whole countries** (Explore → a country → *Whole country (trains)*): zoomed out, every high-speed and intercity train in the country; one step in, every regional train too; at city zoom, metros, trams, ferries and buses as before. All from the timetable (Transitous), refreshed every minute. Countries: Ireland (with Northern Ireland), France, Spain, Germany, Poland, Italy, Switzerland, Austria, the Netherlands, Belgium, Denmark, Sweden, Czechia, Portugal and Japan (Finland's is live GPS).

**Gaps in the open timetables** (nothing the app can do until the operator publishes one): the subways in Osaka, Kyoto, Sapporo and Fukuoka (Tokyo's are there). South Korea, Australia and New Zealand have too little in Transitous for a country view yet.

**Explore menu**: Europe (UK, Ireland, France, Spain), North America (Toronto) and **Asia — Japan** (Tokyo, Osaka, Kyoto, Sapporo, Fukuoka). Japan is timetable-only (Transitous) for now. Live Tokyo trains (Tokyo Metro, Toei, some JR East) come from ODPT (developer.odpt.org): free sign-up, approved in a few days; add the key as `ODPT_KEY` on the relay once you have it.

**Added 1 Dec 2026**: lines drawn from OpenStreetMap where the city's own timetable is closed or shapeless, so the timetable vehicles (Transitous) run along real track: **Stockholm** (tunnelbana, trams, Tvärbanan, Lidingöbanan, Nockebybanan, Roslagsbanan, Saltsjöbanan, pendeltåg, in SL's colours), **Gothenburg**, **Norrköping** and **Lund**'s trams, and Sweden's railway with 834 stations; in Germany **Cologne & Bonn**, **Düsseldorf & Wuppertal** (the Schwebebahn and the airport SkyTrain), the **Ruhr** (Essen, Dortmund, Duisburg, Bochum, Gelsenkirchen, Mülheim) **Bielefeld**, **Frankfurt**, **Darmstadt**, **Kassel**, **Stuttgart**, **Karlsruhe**, **Mannheim & Heidelberg**, **Freiburg**, **Ulm**, **Leipzig**, **Dresden**, **Chemnitz**, **Zwickau**, **Hanover**, **Braunschweig**, **Bremen**, **Nuremberg**, **Augsburg**, **Würzburg**, **Erfurt**, **Magdeburg**, **Halle** and **Rostock**'s U-Bahn, Stadtbahn and trams, mostly in their operators' colours. In Spain **Valencia** (Metrovalencia), **Alicante** (TRAM), **Málaga**, **Granada**, **Bilbao**, **Vitoria-Gasteiz** and **Zaragoza**; in Italy **Turin**, **Naples** (metro lines 1 and 6, the trams and the EAV lines), **Genoa**, **Florence**, **Venice & Mestre**, **Padua**, **Trieste**, **Palermo**, **Catania**, **Cagliari** and **Sassari**. Also **Graz**, **Linz**, **Innsbruck** and **Gmunden** (Austria), **Liège**'s new tram, **Osijek**'s trams (its timetable is still behind a login; the trams come from Transitous), **Murcia**, **Tenerife** and **Palma**, **Grudziądz**, and the trams of **Jena**, **Gera**, **Gotha**, **Nordhausen**, **Cottbus**, **Brandenburg an der Havel**, **Frankfurt (Oder)**, **Schwerin**, **Mainz**, **Saarbrücken** (the Saarbahn), **Plauen**, **Görlitz**, **Dessau** and **Halberstadt**.

**Added 26 Nov 2026**: **Sweden** — Stockholm (SL), Uppsala (UL), Malmö and all of Skåne, Norrköping and Linköping, every bus, tram, metro and boat (from the timetable; live by GPS once the Trafiklab keys are set); **Barcelona** — both tram networks and the FGC drawn with the metro (they were built but only one network loaded); **Madrid** — the Metro's lines and stations; **Rouen, Nicosia, Zagreb** — every network whose area covers the view loads together.

**Added 28–30 Nov 2026**: **Madrid** — the Metro's trains (from its last open timetable, which ended in May 2026; its weekly pattern still holds) and every EMT city bus along its route (EMT's own timetable; Transitous has neither); **Lisbon** — Carris Metropolitana's buses live, and the eléctricos (28E, 15E…) drawn as trams; **live buses and trams** (open feeds, through the relay) in **Warsaw, Poznań, Szczecin, Kaunas, Klaipėda, Zagreb, Turin, Tampere and Porto** (STCP's buses, which the timetable lacks).

**New live feeds**: **Spain** — Renfe's trains live (~430: Cercanías/Rodalies in Madrid, Barcelona, Seville…; AVE/long distance from the timetable); **Rennes** — every STAR bus live; **Toronto** — TTC streetcars and buses live (~1,150; subway from the timetable).
Other cities checked and not possible without a key: Paris (RATP/IDFM: free PRIM key), Ireland's buses (NTA: free key), Netherlands (live positions open, but no route names without a 200 MB timetable), Brussels, Switzerland, Prague, Budapest (keys). Sweden's live feeds are set up and wait for Trafiklab keys.

## The whole world (12 December 2026)

| What | Where | Source |
|---|---|---|
| Every metro, tram, light rail, monorail, funicular and suburban line | 706 more cities, 2,540 lines, with stations and colours | OpenStreetMap (`cities/osm_world_lines.py`) |
| Every passenger railway | 657,000 km of track, 78,000 stations, in every country not drawn before | OpenStreetMap (`cities/world_rail.py`, `world_stations.py`) |
| Vehicles | Wherever a timetable is open (about 100 countries); buses with no route shape follow the streets | Transitous |
| Live GPS | 92 more networks: 28 read straight from the network, 64 once the relay's `/gtfsrt` is deployed | The Mobility Database's open feeds (`cities/world_live.py`) |
| Tokyo | some 2,200 trains of 13 railways with their live delay (needs the relay's `/gtfsrt`) | Mikołaj Kuranowski's feed, CC BY 4.0 |
| Baked timetables | Delhi (with Noida, Gurgaon, Ghaziabad), Mexico City, Dubai, Jakarta, Bengaluru, Guadalajara, Chennai, Kochi, Recife, Fortaleza, Addis Ababa, Casablanca, Palembang; İzmir, Gaziantep, Antalya, Kocaeli. Delhi's, Dubai's, Kochi's and Fortaleza's feeds ended in December 2025: their weekly pattern is kept | The operators' GTFS, as archived by the Mobility Database (`cities/world_sched.py`) |

**Lines but no trains** (the map says so): about 65 metro cities publish no open timetable we know of: nearly all of mainland China, Mumbai,
Kolkata, Moscow, Saint Petersburg, Tehran, Buenos Aires, Lima, Riyadh, Hanoi, Ho Chi Minh City…
(`cities/world_gaps.py` measures this.)

## Whole countries drawn like London (overnight 23–24 November)

| Country | Lines and stations | Buses | Live | Departures |
|---|---|---|---|---|
| **France** | Every metro, tram, local train, funicular, cable car and city ferry in each city's official colours (Paris IDFM, Lyon, Marseille, Toulouse, Lille, Rennes, Bordeaux, Nice, Nantes, Strasbourg, Montpellier, Grenoble, Rouen, Brest, Angers, Tours, Dijon, Clermont-Ferrand, Caen, Le Havre, Reims, Orléans, Mulhouse, Besançon, Avignon, Valenciennes, Toulon…); the whole SNCF passenger railway (24,900 km, 2,950 stations) and Corsica's | Every urban and intercity network in transport.data.gouv.fr's catalogue (≈400), routes matched onto the roads where the published shapes are missing or straight; bus stops close up | 137 networks' GTFS-realtime on the London Live server (Lyon, Bordeaux, Rennes, Brest, Rouen, Montpellier, Nice, Dijon…); elsewhere from the timetable | Every station and stop (Transitous, live where shared) |
| **Netherlands** | Amsterdam (GVB metro 50–54, trams, ferries), Rotterdam (RET metro A–E, trams, Waterbus), The Hague (HTM, RandstadRail), Utrecht; the whole railway (467 stations) | Every operator (Qbuzz, Arriva, Connexxion, RRReis, Bravo, Transdev, EBS…) | Everything (OVapi) | Transitous |
| **Belgium** | Brussels (STIB metro and trams), Antwerp, Ghent and the Coast Tram (De Lijn), Charleroi (TEC); the railway from OpenStreetMap, 635 SNCB stations named in their own language | STIB, De Lijn, TEC | From the timetable (no open live positions) | Transitous |
| **Luxembourg** | Luxtram and Luxembourg City's buses; CFL's railway and stations | Every RGTR and TICE regional bus | From the timetable | Transitous |
| **Ireland** | Dublin (Luas Red and Green, DART), Irish Rail's whole network | Dublin Bus, Go-Ahead, Bus Éireann, Local Link and every other operator | Luas and DART from the timetable; live buses need a free NTA key | Transitous |
| **Denmark** | Copenhagen (Metro M1–M4 including the M3 ring, S-tog), Aarhus and Odense light rail; DSB's railway | Every bus in east and west Denmark | From the timetable | Transitous |
| **Lithuania** | Vilnius and Kaunas; LTG Link's railway | Every city bus and trolleybus and every regional bus (visimarsrutai.lt) | From the timetable | Transitous |
| **Estonia** | Tallinn (live trams and buses), Tartu, Pärnu; Elron's railway; the island ferries | Every county and city bus (22 networks) | Tallinn live by GPS; elsewhere from the timetable | Transitous |
| **Latvia** | Riga (trams), Daugavpils (trams), Liepāja (tram), Jelgava, Jūrmala, Ventspils, Rēzekne, Jēkabpils; Vivi's railway (147 stations) | Every city bus and trolleybus and every regional and intercity bus (pieturas.lv's national timetable) | From the timetable | Transitous |
| **Portugal** | Lisbon (Metro, Carris trams, funiculars and Santa Justa lift, Tagus ferries, Metro Sul do Tejo), Porto (Metro), Coimbra (Metro Mondego busway); the railway from OpenStreetMap, 457 CP stations | Carris, Carris Metropolitana, STCP, TCB, MobiCascais, TUB (Braga), SMTUC (Coimbra), the Algarve (Vamus and town buses), Madeira (Horários do Funchal, SIGA) | From the timetable | Transitous |
| **Slovenia** | SŽ's railway from OpenStreetMap | LPP (Ljubljana), Marprom (Maribor), Celje, Kranj, Koper, Novo mesto, Velenje, Ptuj, Murska Sobota, Nova Gorica, Postojna, Sevnica, Brežice, Jesenice; every intercity bus (Nomago, Arriva, AP Murska Sobota) | From the timetable | Transitous |
| **Croatia** | Zagreb (ZET trams, the funicular, the Sljeme cable car); the railway from OpenStreetMap, 453 HŽ stations; Rab's ferries | ZET, Promet Split, Autotrolej (Rijeka), Liburnija (Zadar), Libertas (Dubrovnik), Karlovac, Šibenik, Sisak, Slavonski Brod, Poreč, Opatija, Crikvenica, Sveta Nedelja, Rab | From the timetable | Transitous |
| **Czechia** | Prague (Metro A–C, trams, the Petřín funicular, ferries), Brno, Ostrava, Plzeň, Olomouc, Liberec and Most trams (routed on OpenStreetMap track where the timetable has no shapes); the railway from OpenStreetMap, 2,731 stations | PID, IDS JMK, PMDP, DPMO, IDZK, and every other town's buses and trolleybuses and every regional and long-distance bus from the national timetable (JDF) | From the timetable | Transitous |
| **Cyprus** | No railway | Every bus in Nicosia, Limassol (EMEL), Larnaca, Paphos and Ayia Napa/Famagusta districts, the intercity buses and the airport express | From the timetable | Transitous |
| **Iceland** | No railway | Strætó (Reykjavík), Reykjanesbær, Akureyri and the national routes | From the timetable | Transitous |
| **Hungary** | Budapest (BKK metro M1–M4, trams, HÉV, the Castle Hill funicular, the chairlift, boats), Debrecen, Miskolc and Szeged trams; Balaton ferries; MÁV's and GySEV's railway from OpenStreetMap, 1,418 stations | BKK, every Volán town network (about 60 towns), Pécs, Szombathely, Veszprém, Kaposvár and other towns' own buses, and every Volán intercity bus | From the timetable | Transitous |
| **Switzerland** | Zürich (with the Forchbahn and Limmattalbahn), Basel, Bern and Geneva trams on their track in their official colours (from OpenStreetMap), Lausanne's metro m1/m2, every lake boat and every mountain cable car and funicular; the railway from OpenStreetMap, 2,128 stations | Every bus and trolleybus in the country (PostAuto and 180 other operators) from the national timetable, matched onto the roads | From the timetable | Transitous |
| **Andorra** | No railway | Every national bus line | From the timetable | Transitous |
| **Greece** | Athens (Metro lines 1–3 and the tram on their track, in their own colours), Thessaloniki's metro (both branches); Hellenic Train's railway from OpenStreetMap, 339 stations | Every OASA bus and trolleybus in Attica (491 routes, 8,243 stops) and every OASTH bus in Thessaloniki (388 routes) | From the timetable, with Hellenic Train's live delays | Transitous |
| **Bulgaria** | Sofia (Metro lines 1–4 and every tram on their track, in their own colours); BDZ's railway from OpenStreetMap, 659 stations | Every bus and trolleybus in Sofia, Plovdiv and Varna | From the timetable, with BDZ's live delays | Transitous |
| **Romania** | Bucharest (Metrorex M1–M5 and every STB tram on their track, in their own colours), Cluj-Napoca's and Timișoara's trams; the railway from OpenStreetMap, 1,643 stations | Every bus and trolleybus in Bucharest, Cluj-Napoca, Timișoara and Brașov | From the timetable, with CFR's live delays | Transitous |
| **Serbia** | Belgrade's trams on their track; the railway from OpenStreetMap, 336 stations (Srbijavoz, with the Soko high-speed line) | Every bus and trolleybus in Belgrade, Novi Sad, Niš and Kragujevac | From the timetable, with Srbijavoz's live delays | Transitous |
| **Slovakia** | Bratislava's trams on their track, in their own colours; the railway and its 979 stations from OpenStreetMap | Every DPB bus and trolleybus in Bratislava, the region's IDS BK buses, and Prešov's trolleybuses and buses | From the timetable, with ZSSK's live delays | Transitous |
| **Bosnia and Herzegovina** | Sarajevo's trams on their track (one tram colour: none published); the railway from OpenStreetMap, ŽFBiH's 115 stations | Every bus and trolleybus in Sarajevo, and the buses of Banja Luka, Mostar and Tuzla | From the timetable, with live delays in Banja Luka, Mostar and Tuzla | Transitous |
| **Moldova** | CFM's railway from OpenStreetMap, 23 stations | Every trolleybus and city bus in Chișinău | From the timetable | Transitous |
| **North Macedonia** | The railway from OpenStreetMap, 54 stations | Every JSP bus in Skopje | From the timetable | Transitous |
| **Albania** | The railway and its 42 stations from OpenStreetMap (no open train timetable) | Every city bus in Tirana | From the timetable | Transitous |
| **Montenegro** | ŽPCG's railway from OpenStreetMap, 55 stations (Bar to Belgrade) | None: Podgorica's buses publish no open timetable | From the timetable | Transitous |
| **Ukraine** | Kyiv's, Lviv's and Odesa's trams on their track; Kyiv's metro lines from OpenStreetMap (no open timetable: no metro trains shown); the railway and its 4,457 stations from OpenStreetMap | Every trolleybus and bus in Kyiv, Lviv and Odesa | From the timetable | Transitous |

France's departmental and regional intercity buses (Fluo Grand-Est, Auvergne-Rhône-Alpes's départements, BreizhGo, liO
Occitanie…) and their school-and-public routes are on the bus map; every circular route keeps its loop.
Also: bikes and scooters for hire in 86 French towns (Vélib', Vélo'v, V³, Lime, Voi, Dott, Pony…); FlixBus and
BlaBlaCar coaches in their own colours; tapping a timetable vehicle shows where it's really going.
**Gaps**: Zagreb's, Olomouc's, Plzeň's and Miskolc's trams have no line colours in the open data or OpenStreetMap (drawn in one tram colour).
Kecskemét's city buses (login) and Dombóvár's (server unreachable) in Hungary. Finland's intercity buses (Fintraffic refuses automated downloads), Austria's regional timetables (not openly
downloadable) are why those countries wait; Slovakia's Košice, Žilina and Banská Bystrica city networks publish no open timetable. Croatia's Pula and Osijek (trams) networks, Jadrolinija's ferries and its intercity buses publish only behind a
login on the national access point (promet-info.hr), so they're missing. Subotica's buses (its open timetable ran out in 2023). Istanbul (only its buses are open, without route shapes), Kyiv's metro timetable. Portugal's regional buses outside Lisbon, Porto, Braga, Coimbra, the Algarve and Madeira publish no open timetable
(Rede Expressos, Transdev, Rodonorte…), so only FlixBus is shown between cities there. Amsterdam's and Le Havre's tram colours now come from OpenStreetMap (some Amsterdam lines still have none);
Paris has no open live positions (IDFM's need a free PRIM key); Lille and Strasbourg publish live data only as SIRI.

## Before a big public launch
- **Transitous** (journey planning, timetable vehicles): free, community-run; tell them before heavy use
  (they ask to be contacted above ~720 plans a day), or host your own copy on the server.
- **Photon** (place search): fair use; can be self-hosted.
- **Esri** satellite photos: get a free ArcGIS key.
- Credits on screen: "Powered by TfL Open Data", National Rail Enquiries, OpenStreetMap, Transitous.

## Estimated trains where no timetable is published (12 December 2026)

In 213 cities (103 in mainland China, 37 in Russia, 15 in India, 8 in Iran and others) nobody publishes an open
timetable for the metro or trams. There the map runs a train each way at the usual frequency for a city of that size
(a metro every 4 to 10 minutes, a tram every 8 to 15, from 06:00 to 23:00 local time), stopping at the line's stations.
These are estimates, not real trains: they are drawn hollow, their card says "estimated", and a stop's board says
"every N min" instead of made-up minutes. A line's estimates disappear as soon as a timetable or live feed for it
shows up. Built by `cities/world_estimate.py` (830 lines); the rules and what is left out are at the top of that file.

Later the same day the same was done for cities built with Europe's files where no timetable is shared: Istanbul
(10 metro lines and 3 tram lines), Kyiv's, Baku's, Yerevan's and Adana's metros (21 lines).

## More live buses in North America (12 December 2026)

A second look at the open live feeds, once North America was awake, added 123 networks (213 in all). 62 of them let a
browser read them and work straight away (Tulsa, Akron, Grand Rapids, Durham and many small towns); the other 61
(Calgary, Atlanta's MARTA buses, St. Louis, Sacramento, Pittsburgh's light rail, Sound Transit and others) wait for
the relay to be deployed again. Feeds whose address carries a key, even a published one (Phoenix, Rochester NY), are
left out: no keys are kept in this repository.

Estimates also run on a few suburban railways as busy as a metro that publish no open timetable: Mumbai's Western,
Central, Harbour and Trans-Harbour lines, Buenos Aires's Mitre, Roca and Belgrano Sur lines, Santiago's Tren Nos, and
Madrid's metro line 3 (missing from Metro de Madrid's last open timetable). Their frequencies are set by hand in
`cities/world_estimate.py` (TRAINS, FORCE). Moscow's Central Circle and Diameters run the same way, and Moscow's and
St Petersburg's metros at their own, much higher, frequencies (FAST). The Gautrain (Johannesburg, Sandton, Pretoria) runs as an
estimate too, at its published frequency and until its last train at about 8.30 pm; South Africa's Metrorail is left
as lines only, being too irregular to estimate honestly. Istanbul's Marmaray (Halkalı to Gebze, 43 stations, from
OpenStreetMap's route) is drawn in `tr-istanbul.json` and estimated at its published train every 15 minutes. Hong Kong's
trams (not in the shared timetable, though the rest of Hong Kong is) are estimated too, a tram every 4 minutes on each
of four routes (FORCE, TRAMHW), which gives one every minute or so along the island's shared track. Rio's SuperVia
suburban trains run as estimates on the three lines drawn (Deodoro, Belford Roxo, Saracuruna).

**US streetcars and light rail.** New Orleans, Tampa (and its airport's SkyConnect), Oklahoma City and Buffalo are not in
the shared timetable: their rail lines run from the operators' own open timetables, baked by `cities/world_sched.py`.
Their buses are still missing.

**Stand-in timetables.** Toronto's subway is baked into `ca-toronto-ttc.json` from the TTC's own open timetable
(`cities/world_sched.py`, FB): the shared timetable drops the TTC for about a week whenever a new one is published
before its start date. The page runs these trains, and lists them on boards, only while the shared timetable has
none of that line.

**Names in Latin letters.** Japan's and Taiwan's station names and destinations are shown in English from
`cities/names-jp.json` (8,500 names) and `cities/names-tw.json`, built from OpenStreetMap's `name:en` of railway stations
(QLever; long-vowel marks dropped; a name read two ways is chosen by where the map is). The page loads them only when
such a place is in view. Korea's (`names-kr.json`) and mainland China's (`names-cn.json`) railway stations likewise;
bus destinations there (depots, crossroads) are still in their own script. Cyrillic, Greek and Georgian names
(Russia, Ukraine, Bulgaria, Belarus, Kazakhstan, Athens, Tbilisi) are put into Latin letters by the page itself, letter
for letter (`latin()`), for stations, destinations and line names alike. Arabic, Hebrew, Persian and Thai names with no
English form in OpenStreetMap stay as they are.

**Europe's S-Bahn lines (13 Dec 2026).** The suburban railway lines of 106 city areas (Munich S1–S8, Zürich's 26,
Vienna, Frankfurt, Stuttgart, Milan, Prague, Cologne, Turin, Rome's FL lines, Barcelona's Rodalies…) are drawn in their
own colours from OpenStreetMap (`cities/eu_suburban.py` → `cities/sub-*.json`), where a city's own file had none; their
trains come from the shared timetable as before. Run it again after `osm_world_lines.py`. Networks whose lines have no
colour in OpenStreetMap (Ostrava, Plzeň, Bratislava) are in one plain colour; Slovakia's numbered Os trains, Russia's
elektrichkas and Lisbon's and Porto's Urbanos are not drawn as lines of their own.

**Porto's STCP buses (13 Dec 2026).** The shared timetable has none and the city's live feed was sending 2 buses, so
they run from STCP's own timetable (dadosabertos.cm-porto.pt, CC0). It covers 26 October to 26 November 2026 and is
carried on week by week (`PLAIN=1` in `cities/gtfs_sched_bus.py`); the cards say 'autumn 2026 timetable'. The live
buses take over once the feed has half of them again.

**City buses from the operators' own timetables (13 Dec 2026).** Where the shared timetable has no local buses,
`cities/bus_cities.py` bakes them from the operator's open feed (`cities/bs-*.json`: routes along the streets, stops,
boards): New Orleans, Tampa, St Petersburg (Florida), Oklahoma City, Tulsa, Buffalo, Birmingham (Alabama), Jacksonville,
Columbus, Fresno, Boise, Omaha, Des Moines, Providence, Hartford and the rest of Connecticut, Anchorage, Saskatoon.
Birmingham's and Fresno's timetables have run out (October and November 2026) and Saskatoon's starts in January 2027:
their weekly pattern is used and the cards say so. Providence and Connecticut show their live buses instead where the
live feed has most of them. Milwaukee is missing: the only open copy ended in August 2025, and the operator's own page
asks for its terms to be accepted first. Run it again about monthly.
The same day: **Delhi, Mumbai, Chennai, Pune, Ahmedabad, Rajkot, Kochi, Athens, İzmir, Dubai, Casablanca, Mexico City
(Metrobús, RTP, trolleybuses, corridors), Guatemala City, Fortaleza, Cali, Porto Alegre, Aguascalientes, Mérida,
Kinshasa, Kigali, Kampala and Freetown**, packed small by `cities/bus_bake.py` (Delhi's 80,000 runs a day are 1.1 MB to
load). Many of these timetables are past their dates, the African ones surveys of 2018 to 2022: the cards say when each
ended. Mumbai, Chennai, Ahmedabad, Rajkot and Cali publish no road shapes: their buses find their way along the streets
in the browser. Kinshasa's survey has no weekend service.

`cities/kind_fix.py` (run after `osm_world_lines.py build`) counts light metros as metros, drops lines that aren't built
(Hanoi 1, 2 and 14, Dhaka 5, Mumbai 11) and names Macau.

**Bus routes in the new bus cities (13 Dec 2026).** `cities/bs_net.py` adds the streets their buses use to the bus map
(`cities/busnet/`), each street once: about 30,000 km in 34 cities. Mumbai, Chennai, Ahmedabad, Rajkot, Cali and
Casablanca have no (or too few) road shapes, so only their buses and stops are drawn. Run it after `bus_cities.py`.
Later the same day: Curitiba (only departures are published: the way on is estimated at 18 km/h, and the cards say so),
Toluca and the State of Mexico, Skopje, Cuenca, Ibagué, Wichita, Nagasaki, Takasaki, Colombo's new metro buses, seven
Malaysian towns' BAS.MY buses, and La Paz's eleven cable car lines (one cabin drawn every 3 minutes).
`cities/bus_gaps.py` lists the cities that have an open timetable and no buses yet.

**Los Angeles and the work list (13 Dec 2026, evening).** LA Metro's 114 bus lines and Santa Monica's Big Blue Bus; then
91 more networks found by `cities/bus_batch.py` (kept in `cities/bus_cities.json`): mostly mid-sized American and
Canadian cities (Syracuse, Dayton, Toledo, Lexington, Baton Rouge, Charleston, West Palm Beach, Fort Wayne, Lincoln,
Kelowna, Trois-Rivières, Barrie…), and Plovdiv, Burgas, Stara Zagora, Miskolc (its trams too), Modena, Piacenza,
Oaxaca, Townsville, Vapi, Aomori, Maebashi and other Japanese towns. About 20 of these timetables are past their dates;
the cards say so.
