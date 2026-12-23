# Byggevejledning — Hama Midi (5 mm) Farvesorterer (Stil B)

Komplet trin-for-trin værkstedsvejledning til hele den 3-modulede **Hama Midi (Ø5,0 × 5,0 mm)** farvesorterer i **Stil B** (mat hvid + antracit 3D-print, 3 mm MDF og 3 mm røget akryl).

![Komplet 3-moduls Hama Midi farvesorterer i Stil B](cad/renders/full_machine_m1_m2_m3_iso.png)

---

## 0. Overblik & Sikkerhed

### Hvordan de 3 moduler arbejder sammen
1. **Modul 1 — Hybrid Bowl Feeder (`cad/module1_bowl_feeder/`)**: En 24 V pot-elektromagnet drevet med 60–120 Hz bipolær sinus-SPWM (fra `DRV8870DDAR` H-broen på hovedkortet) vibrerer spiralskålen på 3× 22° PETG-bladfjedre. Perlerne klatrer én og én op ad spiralen, gennem højde- og bredde-afstrygerne, og glider ud på udløbsslisken.
2. **Modul 2 — Anti-Jam Mørkekammer & Perlehjul (`cad/module2_color_module/`)**: Perlerne hopper over et **1,50 mm vibrationsisolerings-luftgab** ned i et 12-lommers NEMA 17-drevet perlehjul (med blød TPU-wiper ved kl. 1 og TMC2209 StallGuard auto-unjam). Ved kl. 2:40 detekterer `ITR8307` IR-gaten perlen; ved kl. 3:00 belyser 2× Cree 5000K CRI90 LED'er perlens sidevæg og `AS7341` aflæser spektret i 7,0 mm arbejdsafstand. Ved kl. 6:00 falder perlen frit gennem det lodrette Ø6,8 mm drop-rør.
3. **Modul 3 — XY-ramme med 6×6 = 36 farvebakker (`cad/module3_xy_frame/`)**: En kompakt X-under-Y lineær slæde på Ø8 mm hærdede stålstænger, LM8UU-lejer og GT2-remme positionerer en af de **36 udtagelige farvebakker** præcis under Modul 2's faste drop-rør (`0,00 mm` centerfejl, `7,0 mm` faldhøjde til bakkekanten).

### Sikkerhed (24 V & første opstart)
- **Kør altid første smoke-test uden TMC2209 StepSticks monteret!** En omvendt StepStick ødelægger både driver og 5 V/3,3 V-reguleringen.
- **Tilslut eller frakobl ALDRIG steppermotorer (`J3`/`J4`/`J5`) mens 24 V er tændt** — induktive spidsspændinger brænder TMC2209-udgangene af øjeblikkeligt.
- **24 V polvendingsbeskyttelse** (`AOD4185` + `SMBJ28A`) beskytter hovedkortet ved fejlpoling på `J1`, men dobbelttjek altid `+24V` (pin 1) og `GND` (pin 2) med multimeter før strøm.
- Brug en **24 V DC ≥ 5 A (120 W)** strømforsyning med strømbegrænsning / sikring.

---

## 1. Komplet indkøbsliste (BOM)

### A. PCB'er & PCBA (JLCPCB Economic PCBA — manuel upload)
Upload fab-filerne direkte til JLCPCB (**2-lags, 1,6 mm FR-4, 1 oz kobber, Single-Sided Top SMT Assembly**):
- **Main Controller v2 (`108,0 × 70,0 mm`, 69 SMT + 13 THT):** `main-controller/fab/gerbers.zip`, `main-controller/fab/bom.csv`, `main-controller/fab/cpl.csv`. V2 har `J10` til M1-føder-sensoren, `TLV62569` 3,3 V-buck og `LM66200` USB/buck-OR. Firmware v1.2.0 og M1-CAD til sensoren er med i denne revision.
- **Sensor Board (`36,0 × 26,0 mm`, 15 SMT + 1 THT):** `sensor-board/gerbers.zip`, `sensor-board/bom.csv`, `sensor-board/cpl.csv`
- *(THT-sokler, stiftlister, JST-XH og 5,08 mm skrueterminaler er bevidst udeladt af SMT BOM/CPL til hurtig håndlodning.)*

### B. Løse elektronikkomponenter (førstevalg: TME Danmark — `tme.eu/dk/en`)
*Tip: TME sender fra EU-lager i Polen på 2–4 hverdage med 25 % dansk moms inkluderet og 0 kr. i told/importgebyr (~57 kr. fragt).*

| Antal | Komponent | Specifikation / reference |
|---:|---|---|
| 3 | **TMC2209 v1.2/v1.3 StepStick** | SilentStepStick / BIGTREETECH m. køleprofil (UART-pin tilsluttet) |
| 6 | **1×8-pin hun-stiftliste (2,54 mm)** | Sokler til de 3× TMC2209 på `U4`, `U5`, `U6` |
| 2 | **2-pin 5,08 mm skrueterminal** | `J1` (24 V ind) og `J2` (24 V spole ud) |
| 3 | **4-pin 2,54 mm han-header / JST-XH** | `J3` (X), `J4` (Y), `J5` (FEED) steppermotorer |
| 3 | **3-pin 2,54 mm han-header / JST-XH** | `J6` (`X_END`), `J7` (`Y_END`), `J8` (`WHEEL_HOME`) |
| 2 | **7-pin JST-XH (2,50 mm) lodret sokkel** | `J9` på Main Controller + `J1` på Sensor Board + 1× 7-leder 30–40 cm kabel |
| 1 | **4-pin JST-XH (2,50 mm) lodret sokkel** | `J10` feed-exit sensor: pin 1 `+3V3`, pin 2 `GND`, pin 3 `FEED_IR_EN`, pin 4 `FEED_GATE` |
| 3 | **NEMA 17 steppermotor (1,8°, 1,5 A)** | 2× standard 40 mm (Modul 2 perlehjul + Modul 3 X) + 1× 34 mm pancake (Modul 3 Y) |
| 1 | **24 V DC pot-elektromagnet** | Ø40 × 20 mm (via medfølgende adapterring) **eller** Ø50 × 22 mm (direkte i brønd), 15–30 W |
| 3 | **Mekanisk mikroswitch (endstop)** | Standard 3-pin med **9,5 mm M2.5 hulafstand** (KW11 / SS-5GL type) |
| 1 | **24 V DC strømforsyning** | Min. 5 A (120 W), f.eks. Mean Well LRS-150-24 |
| 1 | **USB-C datakabel** | Til flash og seriel log på ESP32-S3 |
| 1 | **IR333-A IR-LED (940 nm, 5 mm THT)** | LCSC `C264290` — lysgiver i M1-udløbssliskens ene væg |
| 1 | **PT334-6C fototransistor (5 mm THT)** | LCSC `C264296` — modtager i den modsatte væg |
| 1 | **4-pin JST-XH kabel 30–40 cm** | `J10` på hovedkort v2: `+3V3`, `GND`, `FEED_IR_EN`, `FEED_GATE` |

### C. Mekanisk hardware, stænger, remme & materialer

| Antal | Del | Eksakte mål / specifikation |
|---:|---|---|
| 2 | **Ø8 mm hærdet stålstang (X-akse)** | Præcis længde: **320 mm** |
| 2 | **Ø8 mm hærdet stålstang (Y-akse)** | Præcis længde: **300 mm** |
| 8 | **LM8UU lineærleje** | Ø8 mm indv., Ø15 mm udv., 24 mm lang (4× X-slæde, 4× Y-slæde) |
| 2 | **GT2 20T tandremskive** | Ø5 mm akselhul, til 6 mm rem (X + Y NEMA 17) |
| 2 | **GT2 20T idler (glat eller fortandet)** | Ø5 mm hul (til M5 akselbolt), til 6 mm rem |
| 1,5 m | **GT2 tandrem (6 mm bred)** | ~700 mm til X-akse + ~640 mm til Y-akse |
| 1 | **Stålskive (anker under skål)** | Ø45 × 3 mm almindeligt magnetisk kulstofstål (IKKE rustfrit A2/A4!), Ø6,5 mm centerhul |
| ~1,5 kg | **Finbeton eller hurtighærdende gips + stålskrot** | Til at støbe tung vibrationsbase i Modul 1 (M8 møtrikker/skruer/stålsplinter i massen øger vægten) |
| 2 | **MDF-plade (3 mm)** | 1× min. 520 × 410 mm (bundplade) + 1× min. 120 × 340 mm (Y-subframe) |
| 2 | **Røget akryl (3 mm)** | 1× min. 520 × 360 mm (bro-dæk) + 1× min. 700 × 250 mm (side/bagskærme + M1 låg + M2 vindue) |
| 1 sæt | **Skruer & Heat-set inserts** | **M3 heat-set inserts** (~55 stk, Ø4,2 × 5,5 mm), **M2.5 heat-set inserts** (~10 stk, Ø3,5 × 4,5 mm), M3×8/10/12/16 mm, M2.5×8/10 mm, 2× M5×25 mm (idlers), 1× M6×20 mm + låsemøtrik (anker) |

---

## 2. Trin 1 — 3D-print (Bambu Lab P1S) & Lasercut (Atomstack A40 Max)

Alle 19 STL-filer er verificeret 100 % watertight (`0` degenererede flader) og passer direkte på Bambu Lab P1S (`<= 250 mm`). Alle 6 lasercut-plader passer på Atomstack A40 Max (`<= 800 × 400 mm`).

### A. 3D-print (Bambu Lab P1S, 0,4 mm dyse)

| Modul | Filnavn (`cad/.../*.stl`) | Antal | Materiale & farve (Stil B) | Laghøjde | Vægge / Infill | Support |
|---|---|---:|---|---|---|---|
| **M1** | `m1_cast_base_shell.stl` | 1 | Mat hvid PLA+ / PETG | 0,20 mm | 4 vægge / 20 % | Nej (print på hovedet) |
| **M1** | `m1_magnet_adapter_ring.stl` | 1 | Antracit PETG | 0,20 mm | 3 vægge / 25 % | Nej (kun ved Ø40 mm magnet) |
| **M1** | `m1_rubber_foot_tpu.stl` | 4 | Sort TPU 95A | 0,20 mm | 3 vægge / 15 % gyroid | Nej |
| **M1** | `m1_flexure_leg.stl` | **3** | **Antracit PETG** *(IKKE PLA!)* | 0,20 mm | 4 vægge / **100 %** | Nej |
| **M1** | `m1_spiral_bowl.stl` | 1 | Mat hvid PLA+ / PETG | 0,16 mm | 3 vægge / 20 % | Nej |
| **M1** | `m1_exit_chute.stl` | 1 | Mat hvid PLA+ / PETG | 0,16 mm | 3 vægge / 25 % | Nej |
| **M2** | `m2_housing_body.stl` | 1 | Mat hvid PLA+ / PETG | 0,20 mm | 4 vægge / 25 % | Let ved indløb |
| **M2** | `m2_dark_chamber_cover.stl` | 1 | **Mat sort PLA/PETG** *(vigtigt!)* | 0,16 mm | 4 vægge / 30 % | Nej |
| **M2** | `m2_bead_wheel.stl` | 1 | **Mat sort / antracit PETG** | 0,16 mm | 4 vægge / 30 % | Nej |
| **M2** | `m2_tpu_wiper.stl` | 1 | Sort TPU 95A | 0,16 mm | 2 vægge / 15 % | Nej |
| **M2** | `m2_controller_tray.stl` | 1 | Mat hvid PLA+ / PETG | 0,20 mm | 3 vægge / 20 % | Nej |
| **M3** | `m3_color_bin.stl` | **36** | Mat lysegrå / hvid PLA | 0,20 mm | 2 vægge / 15 % | Nej (print 9–12 ad gangen) |
| **M3** | `m3_bin_tray.stl` | 1 | Mat hvid PLA+ / PETG | 0,20 mm | 3 vægge / 20 % | Nej |
| **M3** | `m3_corner_motor_mount.stl` | 1 | Mat hvid PETG / PLA+ | 0,20 mm | 4 vægge / 30 % | Nej |
| **M3** | `m3_corner_idler_mount.stl` | 1 | Mat hvid PETG / PLA+ | 0,20 mm | 4 vægge / 30 % | Nej |
| **M3** | `m3_x_carriage_rail.stl` | 1 | Antracit PETG / PLA+ | 0,20 mm | 4 vægge / 35 % | Nej |
| **M3** | `m3_y_end_mount.stl` | **2** | Mat hvid PETG / PLA+ | 0,20 mm | 4 vægge / 30 % | Nej |
| **M3** | `m3_y_carriage_block.stl` | 1 | Antracit PETG / PLA+ | 0,20 mm | 4 vægge / 35 % | Nej |
| **M3** | `m3_m2_bridge_pillar.stl` | **6** | Antracit PETG / PLA+ | 0,20 mm | 4 vægge / 30 % | Nej |

> **Vigtigt om materialer:** Print `m1_flexure_leg` i **PETG** (aldrig PLA — PLA kryber og mister fjederkraft under konstant 60–120 Hz vibration). Print `m2_dark_chamber_cover` og `m2_bead_wheel` i **mat sort/antracit** for at minimere strølys ved `AS7341`-målingen.

### B. Lasercut (Atomstack A40 Max, max 800 × 400 mm)

![Oversigt over lasercut-plader til Modul 3](cad/renders/m3_laser_cut_panels_preview.png)

| Modul | Filnavn (`.svg` / `.dxf`) | Materiale | Mål (mm) | Noter |
|---|---|---|---|---|
| **M1** | `cad/module1_bowl_feeder/m1_lid_acrylic` | 3 mm røget akryl | Ø185 mm | Påfyldningslåg med Ø96 mm hul |
| **M2** | `cad/module2_color_module/m2_side_panel_acrylic` | 3 mm røget akryl | 90 × 104 mm | Frontvindue over perlehjul |
| **M3** | `cad/module3_xy_frame/m3_base_plate_mdf` | 3 mm MDF | **500 × 390 mm** | Hovedbundplade med alle M3-huller |
| **M3** | `cad/module3_xy_frame/m3_y_subframe_mdf` | 3 mm MDF | **104 × 326 mm** | Stivgørende Y-ramme på X-slæde |
| **M3** | `cad/module3_xy_frame/m3_bridge_deck_acrylic` | 3 mm røget akryl | **500 × 340 mm** | Hævet bro til M1+M2 med Ø12 mm drop-hul |
| **M3** | `cad/module3_xy_frame/m3_side_shields_acrylic` | 3 mm røget akryl | **680 × 230 mm** | 2× sidepaneler + 1× bagpanel m. kabelslids |

*Laser-tip (Atomstack A40 Max):* Brug air-assist på 3 mm MDF for rene kanter. På **røget (mørk) akryl** skærer en 40 W blå diode-laser rigtig pænt (1–2 pass med god udsugning), da den mørke pigmentering absorberer 450 nm bølgelængden. Kompenser evt. kerf med `0,08–0,10 mm` på udvendige konturer.

---

## 3. Trin 2 — Samling af Modul 1 (Hybrid Bowl Feeder)

![Modul 1 eksploderet visning](cad/renders/m1_bowl_feeder_exploded.png)

1. **Heat-set inserts:** Pres M3 heat-set inserts i bundflangen af `m1_cast_base_shell` (3×2 ved bladfjedre + 4× til TPU-fødder) og i undersiden af `m1_spiral_bowl` (3×2 ved bladfjedre + 2× til udløbssliske).
2. **Støbning af tung base:** Vend `m1_cast_base_shell` på hovedet. Bland finbeton eller hurtighærdende gips relativt stift og læg lagvis **stålskrot** (gamle skruer, møtrikker, stålklodser) ned i det hule kammer (Ø128 mm). Jo tungere basen er (gerne **1,5–2,0 kg**), desto mindre ryster bordet og desto kraftigere vibrerer skålen! Stryg bunden helt plan og lad den hærde **24 timer** før videre samling.
3. **TPU-fødder & 24 V pot-elektromagnet:**
   - Skru de 4× `m1_rubber_foot_tpu` i bundens udsparinger (R = 76 mm).
   - Monter 24 V pot-elektromagneten i midterbrønden (brug `m1_magnet_adapter_ring` hvis din magnet er Ø40 × 20 mm; Ø50 × 22 mm passer direkte). Før ledningen ud gennem kabelkanalen i siden.
4. **Stålanker under skålen:** Bolt Ø45 × 3 mm kulstofstålskiven centreret fast under bunden af `m1_spiral_bowl` med en M6-bolt + låsemøtrik (forsænk eller vend bolthovedet så intet stikker ud inde i skålen).
5. **3× 22° PETG-bladfjedre & den kritiske 1,0–1,5 mm luftspalte:**
   - Skru de 3× `m1_flexure_leg` fast på basen og på skålen med M3×10 mm skruer + skiver (lad skruerne i de slidsede huller være løse først).
   - Læg et **1,2 mm følerblad** (eller 12 lag almindeligt 80 g printerpapir / et gammelt kreditkort på ~0,8 mm + 4 ark papir) oven på elektromagnetens polflade.
   - Sænk skålen ned så stålankeret hviler plant på følerbladet, spænd alle 6 øverste M3-skruer jævnt til, og træk følerbladet ud.
   - **Kontrol:** Tryk let ned på skålen — den skal fjedre elastisk uden at stålankeret rammer magneten under normal drift (hård metallisk klirren ved opstart = luftspalten er for lille eller amplituden er for høj).
6. **Udløbssliske & akryllåg:** Skru `m1_exit_chute` fast i sporet på skålens udløb så overgangen er helt glat uden trin. Læg det lasercuttede `m1_lid_acrylic` øverst på skålen.
7. **Føder-udgangs lysbarriere (IR333-A + PT334-6C):** Se afsnit 3b herunder — monteres efter slisken er skruet fast, før første perletest.

---

## 3b. Føder-udgangs perlesensor (M1 exit chute)

En IR-lysbarriere sidder på tværs af `m1_exit_chute` ved **`X = 60 mm`** (på den lige ~9,6° faldstrækning mellem knæet ved 26 mm og sliskeenden ved 122,5 mm). Den tæller perler der forlader Modul 1, så firmwaren kan se tom skål, for høj fødetakt og blokering mellem M1 og M2.

### Mekanik
- I den ene ydervæg: **IR333-A** (940 nm IR-LED, 5 mm THT, LCSC `C264290`).
- I den modsatte ydervæg: **PT334-6C** (fototransistor, 5 mm THT, LCSC `C264296`).
- Begge huse presses udefra ind i de **Ø5,1 mm × 6 mm** lommer. Foran hvert hus er der en **Ø1,5 mm** optisk blænde gennem restvæggen.
- **Intet må rage ind i perlebanen.** Indervæggen skal forblive helt plan — tjek med en finger og med en 5 mm Hama-perle, at den glider forbi uden at hakke.
- Sensorcentrum sidder **2,5 mm over sliskebunden** (perlens centrum).
- Ledningerne føres ned gennem de lodrette faldhuller og bagud i kabelkanalen under slisken mod **+X** (samme vej som spolekablet mod hovedkortet).

Print den opdaterede `cad/module1_bowl_feeder/m1_exit_chute.stl` (0,16 mm lag, 3 vægge). De to sensor-bosser vender udad; slisken kan stadig printes med U-sporet opad.

### El & `J10` (hovedkort v2)
`J10` sidder på `main-controller/` v2. 100 Ω serie (`R20`), 10 kΩ pull-up (`R21`) og 100 nF (`C27`) ligger på PCB’en. Firmware v1.2.0 bruger de samme ben:

| `J10` pin | Signal | ESP32-S3 | Forbindelse ved sensoren |
|---:|---|---|---|
| 1 | **`+3V3`** | 3,3 V | PT334-6C collector-forsyning; 10 kΩ pull-up på PCB (`R21`) |
| 2 | **`GND`** | GND | IR-LED katode + fototransistor emitter |
| 3 | **`FEED_IR_EN`** | **GPIO2** | IR333-A anode via **100 Ω** (`R20` på PCB) |
| 4 | **`FEED_GATE`** | **GPIO1** (`ADC1_CH0`) | PT334-6C collector; 10 kΩ pull-up + 100 nF på PCB (`R21`/`C27`) |

GPIO1 er ADC1 og virker sammen med Wi-Fi. GPIO2 må ikke belastes ud over LED + 100 Ω.

Sæt kablet i `J10`, flash v1.2.0, kør `feed sensor` og før en perle forbi — `raw` skal falde kortvarigt og `beads` tælle op.

---

## 4. Trin 3 — Samling af Modul 2 (Anti-Jam Mørkekammer & Perlehjul)

![Modul 2 tværsnit og optisk akse](cad/renders/m2_color_module_section.png)

1. **Heat-set inserts:** Pres 4× **M2.5** heat-set inserts ind i de 4 optiske bosser inde i det mat-sorte `m2_dark_chamber_cover` (præcis `30,00 × 20,00 mm` pitch) og M3 inserts i `m2_housing_body` + `m2_controller_tray`.
2. **Sensor Board (`sensor-board/`):**
   - Sæt 7-pin JST-XH kablet i `J1` på `sensor-board` før montering.
   - Skru `sensor-board` fast med 4× M2.5×6 mm skruer så **komponentsiden (AS7341 + 2× Cree LEDs + ITR8307) peger ind mod perlehjulet (-X)**.
   - Skru `m2_dark_chamber_cover` på bagsiden af `m2_housing_body` ved kl. 3. Nu sidder `AS7341` præcis **7,00 mm** fra perlens farvede sidevæg med optisk adskillelse til `ITR8307` ved kl. 2:40!
3. **NEMA 17 & Perlehjul:**
   - Skru FEED NEMA 17-motoren fast på bagsiden (`-Y`) af `m2_housing_body` med 4× M3×8 mm skruer.
   - Skub `m2_bead_wheel` ind på D-akslen så hjulet løber centreret i huset med ~0,4 mm slør på hver side, og spænd M3 pinolskruen mod D-fladen.
4. **Blød TPU-wiper & `WHEEL_HOME` endstop:**
   - Skub `m2_tpu_wiper` ned i sporet ved kl. 1 så den bløde læbe lige akkurat stryger over perlehjulets yderkant — den fejer dobbelt-perler blidt tilbage uden at kile dem fast.
   - Monter `WHEEL_HOME` mikroswitchen ved kl. 9 (2× M2.5×10 mm).
5. **Røget akryl frontvindue:** Skru `m2_side_panel_acrylic` på forsiden (`+Y`) af `m2_housing_body` med 4× M3×8 mm skruer (spænd forsigtigt så akrylen ikke revner).
6. **Main Controller i controller-bakken:** Skru `main-controller/` ned på de 4× M3 afstandsstykker (`100 × 62 mm` pitch) i `m2_controller_tray`. Kontrollér at ESP32-S3-antennen vender frit ud mod åbningen og USB-C-porten er frit tilgængelig.

---

## 5. Trin 4 — Samling af Modul 3 (XY-ramme, 36 farvebakker & Bro-dæk)

![Modul 3 eksploderet visning](cad/renders/m3_xy_frame_exploded.png)

1. **Heat-set inserts i alle Modul 3-dele:**
   - `m3_m2_bridge_pillar` (6 stk): 2× M3 i bund + 2× M3 i top (24 inserts i alt).
   - `m3_corner_motor_mount` & `m3_corner_idler_mount`: 4× M3 i bund + 2× M3 i top over stanghullerne (pinolskruer).
   - `m3_x_carriage_rail`: 6× M3 i topfladen (til MDF Y-subframe).
   - `m3_y_end_mount` (2 stk): 4× M3 i bund + 2× M3 i top over stanghullerne.
   - `m3_y_carriage_block`: 4× M3 i topfladen (`80 × 80 mm` pitch til bakkebrættet).
2. **X-akse på MDF-bundpladen (`m3_base_plate_mdf`):**
   - Skru `m3_corner_motor_mount` (venstre) og `m3_corner_idler_mount` (højre) fast nedefra gennem `m3_base_plate_mdf` med 8× M3×10 mm skruer.
   - Monter X NEMA 17-motoren med GT2 20T remskive og `X_END` mikroswitchen på `m3_corner_motor_mount`.
   - Klik 4× **LM8UU-lejer** op i lommerne i `m3_x_carriage_rail`, skub de **2× Ø8 × 320 mm X-stænger** igennem, og spænd top-M3 pinolskruerne på begge ende-mounts.
   - Monter GT2 20T idler (M5×25 mm bolt) i `m3_corner_idler_mount`, træk X GT2-remmen igennem klemmen under `m3_x_carriage_rail`, og stram remmen med M3-strammeskruen til den giver en dyb basstreng-tone når du knipser på den.
3. **Y-akse oven på X-slæden:**
   - Bolt `m3_y_subframe_mdf` fast oven på `m3_x_carriage_rail` med 6× M3×8 mm skruer.
   - Skru de 2× `m3_y_end_mount` fast i hver ende af `m3_y_subframe_mdf` (center-til-center `280 mm`). Monter Y NEMA 17 (34 mm pancake) + GT2 20T remskive + `Y_END` mikroswitch i den bagerste ende, og GT2 20T idler i den forreste ende.
   - Klik 4× **LM8UU-lejer** i `m3_y_carriage_block`, skub de **2× Ø8 × 300 mm Y-stænger** igennem, spænd pinolskruerne og monter Y GT2-remmen.
   - **Glid-tjek:** Skub både X og Y hele vejen fra endestop til endestop med hånden (`168 × 168 mm` vandring). Begge akser skal køre silkeblødt uden modstand.
4. **6×6 Bakkebræt & 36 farvebakker:**
   - Skru `m3_bin_tray` (`200 × 200 mm`) fast oven på `m3_y_carriage_block` med 4× M3×10 mm undersænkede skruer (`80 × 80 mm` pitch).
   - Sæt alle 36× `m3_color_bin` ned i gitret.
5. **6× Bro-søjler, røget akryl bro-dæk & sidepaneler:**
   - Skru de 6× `m3_m2_bridge_pillar` (`111 mm` høje) fast nedefra gennem `m3_base_plate_mdf` (12× M3×10 mm).
   - Læg `m3_bridge_deck_acrylic` oven på de 6 søjler og fastgør med 12× M3×10 mm skruer.
   - Monter eventuelt de 3× røgede akryl-skærme (`m3_side_shields_acrylic`) langs venstre, højre og bagside (forsiden holdes åben så du nemt kan tage de 36 bakker ud).
6. **Montering af Modul 1 + Modul 2 oven på bro-dækket:**
   - Skru `m2_housing_body` fast på bro-dækket (4× M3×10 mm) så det lodrette Ø6,8 mm drop-rør sidder koncentrisk midt over bro-dækkets **Ø12 mm hul** ved `(X = 172,0, Y = -84,9)`.
   - Skru `m2_controller_tray` fast bag Modul 2 (4× M3×10 mm) og før motor-/endstop-kabler op gennem kabelslidsen bagerst i bro-dækket.
   - Stil **Modul 1 (Bowl Feeder)** på venstre side af bro-dækket (`X = 0, Y = 0`) så udløbsslisken flugter præcis med Modul 2's indløbstragt med **`1,50 mm` frit luftgab** imellem (ingen fysisk kontakt = ingen vibrationsoverførsel!).
   - **Drop-tjek:** Skub bakkebrættet hen så bakke `(0,0)` står under drop-røret, og slip en håndfuld Hama Midi-perler ned gennem Modul 2 — de skal falde rent ned i bakken med **`7,0 mm` luftspalte** mellem bakkekant og bro-dækkets underside.

---

## 6. Trin 5 — El-tilslutning & kabling (Pin-for-pin)

### Hovedkort (`main-controller/`) — Stikoversigt

| Stik | Funktion | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 | Pin 7 |
|---|---|---|---|---|---|---|---|---|
| **`J1`** | 24 V DC ind (5,08 mm) | **`+24V`** | **`GND`** | — | — | — | — | — |
| **`J2`** | Bowl feeder spole (`DRV8870`) | **`COIL_OUT1`** | **`COIL_OUT2`** | — | — | — | — | — |
| **`J3`** | X-akse NEMA 17 | `X_M1B` | `X_M1A` | `X_M2A` | `X_M2B` | — | — | — |
| **`J4`** | Y-akse NEMA 17 | `Y_M1B` | `Y_M1A` | `Y_M2A` | `Y_M2B` | — | — | — |
| **`J5`** | FEED (perlehjul) NEMA 17 | `FEED_M1B` | `FEED_M1A` | `FEED_M2A` | `FEED_M2B` | — | — | — |
| **`J6`** | `X_END` endstop | `+3V3` | `GND` | `X_END` (sig) | — | — | — | — |
| **`J7`** | `Y_END` endstop | `+3V3` | `GND` | `Y_END` (sig) | — | — | — | — |
| **`J8`** | `WHEEL_HOME` endstop | `+3V3` | `GND` | `WHEEL_HOME` | — | — | — | — |
| **`J9`** | Sensor-bus (7-pin JST-XH) | **`+5V`** | **`+3V3`** | **`GND`** | **`I2C_SDA`** | **`I2C_SCL`** | **`LED_EN`** | **`BEAD_GATE`** |
| **`J10`** | M1 føder-sensor (4-pin JST-XH) | **`+3V3`** | **`GND`** | **`FEED_IR_EN`** | **`FEED_GATE`** | — | — | — |

> **Sensor Board (`J1`):** Pin 1–7 på `sensor-board/ J1` matcher **1:1** med `main-controller/ J9`! Brug et lige-igennem 7-pin JST-XH kabel (dobbelttjek at pin 1 `+5V` rammer pin 1 `+5V` i begge ender!).

### TMC2209 StepStick-adresser (`U4 / U5 / U6`)
Alle 3 drivere deler én enkelttråds UART-bus på ESP32-S3 via hardware-kodet `MS1 / MS2`:
- **`U4` (X-akse):** UART-adresse **`0`** (`MS1=0, MS2=0`)
- **`U5` (Y-akse):** UART-adresse **`1`** (`MS1=1, MS2=0`)
- **`U6` (FEED / perlehjul):** UART-adresse **`2`** (`MS1=0, MS2=1`) — med StallGuard4 til automatisk anti-jam!
- **Retning ved isætning:** Kontrollér silkscreen på både PCB og TMC2209 så **`VMOT`/`GND`** og **`EN`** sidder i den rigtige ende før 24 V tændes!

---

## 7. Trin 6 — Første opstart, Smoke-test & Kalibrering

### 1. Smoke-test (UDEN StepSticks, motorer og spole)
1. Lad `U4`, `U5`, `U6` være **tomme** og `J2`–`J10` frakoblet.
2. Tilslut **kun USB-C** til PC: Kontrollér at 3,3 V power-LED lyser, og at ESP32-S3 dukker op som USB-seriel port. På v2 må USB alene **ikke** løfte `+24V` på `J1`/`J2` (mål med multimeter: `+24V` skal være ~0 V).
3. Frakobl USB-C, tilslut **24 V på `J1`** (tjek polaritet!), og mål med multimeter:
   - **`+5V` rail:** skal ligge mellem `4,85 V` og `5,15 V` (forventet `~4,98 V`).
   - **`+3V3` rail:** skal ligge mellem `3,25 V` og `3,35 V` (forventet `~3,30 V`).
4. Sluk 24 V, vent 10 sekunder på at kondensatorerne aflader, og monter nu de 3× TMC2209 StepSticks (dobbelttjek retning!), 3× NEMA 17 motorer, 3× endstops, 24 V spolen på `J2`, 7-pin JST-XH kablet på `J9` og 4-pin JST-XH kablet på `J10`.

### 2. Flash ESP32-S3 & Test af X/Y-homing + 36 bakker
1. **Flash ESP32-S3 firmware via USB-C** (vælg én metode — TMC2209-strømme på `800 mA RMS` til X/Y og `600 mA RMS` til FEED sættes automatisk ved opstart):
   - **Nemmeste metode (1-klik i Chrome/Edge):** Åbn **[https://rastermanden.github.io/hama-sorter-pcb/](https://rastermanden.github.io/hama-sorter-pcb/)**, klik **Flash ESP32-S3 via USB-C** (hold `BOOT` + tryk `EN` hvis kortet ikke ses første gang), og åbn derefter **Logs & Console** (115200 baud) direkte i browseren.
   - **Fra terminal (PlatformIO):**
     ```bash
     cd firmware
     pio run -t upload
     pio device monitor
     ```
   - Kør `diag` i konsollen for at verificere I2C (`AS7341`), alle 3 `TMC2209` UART-adresser (`0/1/2`), `ITR8307` og alle 3 endstops.
2. Test endstops (`X_END`, `Y_END`, `WHEEL_HOME`) med fingeren før du kører homing — loggen skal skifte rent mellem `HIGH` og `LOW`.
3. Kør X/Y homing til `(X_min, Y_min)`. Med GT2 20T remskiver (`40 mm/omdr.`) og 16× microstepping (`3200 steps/omdr.`) er opløsningen præcis **`80,0 steps/mm`**.
4. Test koordinaterne for de 36 bakker:
   - Bakke `(col, row)` for `col ∈ 0..5, row ∈ 0..5`:
   - `X_mm = X_home_offset + col × 32,0 mm` (total aktiv vandring: `160,0 mm`)
   - `Y_mm = Y_home_offset + row × 32,0 mm` (total aktiv vandring: `160,0 mm`)
   - Kør til alle 4 hjørnebakker `(0,0)`, `(5,0)`, `(0,5)`, `(5,5)` og bekræft visuelt gennem akryl-dækket at drop-røret står dødt centreret over hver bakke.

### 3. Tuning af Bowl Feeder (60–120 Hz Bipolær Sinus-SPWM)
1. Hæld en håndfuld blandede Hama Midi-perler i skålen.
2. Start `DRV8870DDAR` DDS-sinus på **60 Hz** ved lav amplitude (**20–30 % duty**) og skru langsomt op i frekvens (typisk **70–95 Hz** afhængig af støbebasens vægt og PETG-bladfjedrenes stivhed) til du rammer mekanisk resonans:
   - **Tegn på perfekt tuning:** Perlerne "svømmer" lydløst og jævnt op ad spiralskålen i en stabil kø uden at hoppe vildt, og basen står næsten helt stille på TPU-fødderne.
   - **Hvis du hører hård klirren:** Sænk amplituden eller øg luftspalten mellem stålanker og magnet til `1,5 mm`.

### 4. Perlehjul StallGuard & `AS7341` Farvekalibrering
1. Kør FEED-motoren (perlehjulet) én lomme ad gangen (`30° = 266,67 steps` ved 16× microstepping) og kalibrer TMC2209 **StallGuard4** (`SGTHRS`) så hjulet automatisk bakker 15° og prøver igen hvis en defekt/smeltet perle kiler sig fast.
2. Tænd `LED_EN` (de 2× Cree 5000K CRI90 LED'er trækker `23,5 mA/LED` og giver et stabilt, reproducerbart spektrum uden skift i farvetemperatur).
3. **Indlæring af Hama Midi-farver:** Kør 10–15 perler af hver af dine Hama-farver gennem mørkekammeret og gem den normaliserede 8-kanals `AS7341`-vektor (`F1..F8` divideret med `Clear`) i ESP32-S3's NVS/flash. Brug k-NN eller Mahalanobis-afstand i spektralrummet — de 8 smalbåndede kanaler adskiller selv svære par som mørkeblå vs. sort, neon-pink vs. rød og pastel-gul vs. creme med >99 % træfsikkerhed!

---

## 8. Testplan — føder-udgangs sensor

Kør disse tests efter montering af lysbarrieren, tilslutning af `J10` på hovedkort v2 og flash af firmware **v1.2.0**. Mekanik og optik kan tjekkes før kablet sættes i.

1. **Statisk farvetest:** 100 perler × 5 farver, herunder **sort**, **transparent** og **glimmer**. Hver perle føres langsomt forbi sensoren. Krav: hver perle giver præcis ét tælle-event (`feed sensor` / `feed_raw`).
2. **Vibration uden perler:** 10 minutters skålvibration med tom sliske. Krav: **0** falske tællinger.
3. **Blandet tælling:** 3 × 1000 blandede perler. Krav: højst **1 %** afvigelse mellem sensortælling og manuelt/optalt facit.
4. **Tom skål:** Start sortering med tom skål. Krav: rød alarm **«Føder tom/blokeret»** og tilstand `FEED_STARVED` inden for ca. **20 s** (eskalering: amplitude → sweep 60–120 Hz → shake, to runder).
5. **Tvungen M1→M2-blokering:** Lad føderen sende perler, men blokér indløbet til Modul 2. Krav: særskilt fejl **`FEED_BLOCKED`** / «Blokering M1→M2», ikke den samme alarm som tom skål.
6. **Statisk/tør dag:** Gentag punkt 1 og 2 på en tør dag (lav luftfugtighed / mere statisk elektricitet). Krav: stadig ingen falske tællinger og transparente perler detekteres.

Nyttige CLI-kommandoer: `feed sensor`, `feed shake`, `feed sweep`.

---

## 9. Fejlfinding (Hurtig guide)

| Symptom | Sandsynlig årsag | Løsning |
|---|---|---|
| Perler klatrer ikke op i skålen | Forkert frekvens eller for stor luftspalte (>2 mm) | Sweep 60–110 Hz i trin på 2 Hz; juster luftspalte til `1,2 mm` |
| Hård metallisk klirren i Modul 1 | Stålanker rammer magnetpolen | Øg luftspalten til `1,5 mm` eller sænk SPWM-amplituden |
| Dobbelt-perler i perlehjulet | TPU-wiper sidder for højt | Skub `m2_tpu_wiper` 0,5 mm længere ned i sporet ved kl. 1 |
| Farver blandes (f.eks. hvid/gul) | Strølys ind i mørkekammeret | Sørg for at `m2_dark_chamber_cover` er **mat sort** og tæt mod huset |
| Føder-alarm «Føder tom/blokeret» | Tom skål, perler sidder fast før sensoren, eller IR-huse sidder skævt | Fyld skålen, tjek at husene sidder helt i lommerne og at `feed sensor` viser stabil baseline |
| `FEED_BLOCKED` / «Blokering M1→M2» | Perler forlader M1, men når ikke hjul-gaten | Rens 1,50 mm luftgabet og M2-indløbstragten |
| XY-slæde mister steps | For løs GT2-rem eller for lav TMC-strøm | Stram GT2-remmen og sæt UART-strøm til `800 mA RMS` |
