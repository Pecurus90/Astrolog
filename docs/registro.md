# Registro delle regole

Generato da `tools/registro.py --scrivi`: non si scrive a mano. La casa di ogni valore
e' il codice, con la fonte accanto: C norma (ente, documentazione o codice ufficiale),
U usanza di comunita' (forum, blog, un solo operatore: reale ma debole), D metodo di
un'altra disciplina applicato ai nostri dati (statistica, fisica...), M misura nostra,
P decisione di Marco, T tecnico (non una regola).

Valori: 1009; senza fonte: 0.
Fonti: C norma: 413; U usanza: 17; D metodo: 128; M misura: 31; P decisione: 75; T tecnico: 354.

## Valori e tabelle nel codice (`backend/astrolog`)

### api/access.py

| simbolo | valore | fonte |
|---|---|---|
| _LOGIN_BYTES | `8192` | T |

### api/app.py

| simbolo | valore | fonte |
|---|---|---|
| _WEATHER_TICK_S | `60` | T |

### api/archive.py

| simbolo | valore | fonte |
|---|---|---|
| Texts | `Annotated[list[Annotated[str, Query(max_length=120)]], Query(max_le...` | T |
| Ids | `Annotated[list[int], Query(max_length=60)]` | T |
| archive_page(limit=) | `Query(20, ge=1, le=500)` | P docs/domini/archivio.md |
| archive_page(q=) | `Query(None, max_length=200)` | T |
| archive_page(key=) | `Query(None, max_length=200)` | T |

### api/dome.py

| simbolo | valore | fonte |
|---|---|---|
| sky_fixed@router.get | `router.get("/sky/chart", response_class=Response, responses={200: {...` | C RFC 9110 15.3.1: 200 OK |
| sky_milky_way@router.get | `"/sky/milky-way", response_class=Response, responses={200: {"conten...` | C RFC 9110 15.3.1: 200 OK |

### api/event_helps.py

| simbolo | valore | fonte |
|---|---|---|
| _STATUS | `{Miss.NO_TILE: 404, Miss.UNREACHABLE: 504}` | C RFC 9110 15.5.5 and 15.6.5 |
| ground_tile@router.get | `responses={200: {"content": {"image/png": {}}}},` | C RFC 9110 15.3.1: 200 OK |

### api/folders.py

| simbolo | valore | fonte |
|---|---|---|
| PROBE_SECONDS | `10` | C Nielsen 1993: 10 s attention limit |
| list_folders(limit=) | `Query(100, ge=1, le=1000)` | T |
| create_folder@router.post | `router.post("/folders", response_model=FolderOut, status_code=201)` | C RFC 9110 15.3.2: 201 Created |

### api/gear_write.py

| simbolo | valore | fonte |
|---|---|---|
| add_instrument@router.post | `router.post("/gear/instruments", response_model=GearWritten, status...` | C RFC 9110 15.3.2: 201 Created |
| add_filter@router.post | `router.post("/gear/filters", response_model=GearWritten, status_cod...` | C RFC 9110 15.3.2: 201 Created |
| add_rig@router.post | `router.post("/gear/rigs", response_model=GearWritten, status_code=201)` | C RFC 9110 15.3.2: 201 Created |
| delete_instrument@router.delete | `router.delete("/gear/instruments/{instrument_id}", status_code=204)` | C RFC 9110 15.3.5: 204 No Content |
| delete_filter@router.delete | `router.delete("/gear/filters/{filter_id}", status_code=204)` | C RFC 9110 15.3.5: 204 No Content |

### api/live.py

| simbolo | valore | fonte |
|---|---|---|
| _BIGGEST | `2**63 - 1` | C SQLite datatypes: INTEGER, up to 8 bytes signed |
| picture_of_card@router.get | `responses={200: {"content": {"image/jpeg": {}}}},` | C RFC 9110 15.3.1: 200 OK |

### api/login.py

| simbolo | valore | fonte |
|---|---|---|
| (_QUEUE, _FROM_ONE) | `32, 8` | T |
| type Password = Annotated[str, StringCon | `type Password = Annotated[str, StringConstraints(max_length=4 * acc...` | T |
| log_out@router.post | `router.post("/logout", status_code=204)` | C RFC 9110 15.3.5: done, nothing to say |

### api/models_gear.py

| simbolo | valore | fonte |
|---|---|---|
| InstrumentCard.qe_pct | `le=100,` | D a share of the light: not over the whole |
| InstrumentCard.obstruction_pct | `lt=100,` | D a share of the diameter: under the whole |

### api/models_live.py

| simbolo | valore | fonte |
|---|---|---|
| _EVERY_S | `15.0` | D ACCORDO, 26/12 |
| _SLOWEST_S | `300.0` | T |

### api/models_night_measures.py

| simbolo | valore | fonte |
|---|---|---|
| NightMeasures.site_bortle | `le=9,` | C Bortle 2001: nine classes |

### api/models_night_plan.py

| simbolo | valore | fonte |
|---|---|---|
| _OFFSET | `Field(default=None, ge=-180, le=180)` | D notte-col-plugin.md par. 5: within 3 h |
| (_COLDEST_C, _WARMEST_C) | `-50, 30` | C ZWO ASI183 manual v1.4: Delta T 40-45 C at 30 C ambient |
| _SUN_LOWEST_DEG | `-20` | D notte-col-plugin.md par. 6: -20 <= sole_deg < 0 |
| (_GUIDE_LOWEST, _GUIDE_HIGHEST) | `0.5, 3.0` | D notte-col-plugin.md par. 6: limite_guida |
| NightSetupIn.streak_px | `le=50,` | T |
| NightSetupIn.field_pct | `ge=10,` | T |
| NightSetupIn.field_pct | `le=100,` | T |
| NightSetupIn.guide_loss_pct | `ge=5,` | T |
| NightSetupIn.guide_loss_pct | `le=100,` | T |
| PluginBlock.recentre_arcmin | `le=10,` | D notte-col-plugin.md par. 6: 1 to 10 |
| PluginBlock.exposure_most_s | `ge=3,` | D notte-col-plugin.md par. 6: over an exposure of 2 s at least |
| PluginBlock.peak_pct | `ge=20,` | D notte-col-plugin.md par. 6: 20 to 80 |
| PluginBlock.peak_pct | `le=80,` | D notte-col-plugin.md par. 6: 20 to 80 |
| PluginFlatSky.altitude_deg | `Field(gt=0, le=90, alias="altezza_deg")` | D notte-col-plugin.md par. 6 |
| PluginFlatSky.azimuth_deg | `Field(ge=0, lt=360, alias="azimut_deg", description="East of north.")` | D notte-col-plugin.md par. 6: 0 <= azimut_deg < 360 |
| PluginGuideLimit.min_points | `Field(ge=3, le=60, alias="punti_minimi")` | D the plugin's GuideLimitReader |
| TrialNight.dithers | `Field(ge=1, le=10, alias="dither_n")` | D notte-col-plugin.md par. 8: 1 to 10 |

### api/models_planner.py

| simbolo | valore | fonte |
|---|---|---|
| OnlineName.name | `Field(min_length=1, max_length=200)` | T |
| ListQuery.limit | `Field(12, ge=1, description="All of them: `total`.")` | D tavola v84 Planner:870 |
| ListQuery.duration_min | `ge=30,` | D tavola v84 Planner:879 |
| ListQuery.duration_min | `le=480,` | D tavola v84 Planner:879 |
| ListQuery.overlap_pct | `Field(OVERLAP_START_PCT, ge=0, lt=100, description="N.I.N.A.'s to s...` | C N.I.N.A. Framing Assistant: overlapPercentage = 0.2 |
| ListQuery.dec_min | `Field(None, ge=-90, le=90)` | T |
| ListQuery.dec_max | `Field(None, ge=-90, le=90)` | T |
| ListQuery.ra_min | `Field(None, ge=0, le=360, description="Round: from 300 to 30 crosse...` | T |
| ListQuery.ra_max | `Field(None, ge=0, le=360)` | T |
| ListQuery.constellation | `Field(None, max_length=3, description="IAU code.")` | C IAU constellation abbreviations: three letters |

### api/models_planner_body_frame.py

| simbolo | valore | fonte |
|---|---|---|
| BodyMosaicIn.overlap_pct | `Field(OVERLAP_START_PCT, ge=0, le=50)` | D tavola v139 PlannerSolare2 |
| BodyShotIn.factor | `ge=0.2,` | D tavola v139 PlannerSolare2: up to 5 |
| BodyShotIn.factor | `le=5,` | D tavola v139 PlannerSolare2: up to 5 |
| BodyShotIn.rotation_deg | `lt=360,` | T |

### api/models_planner_create.py

| simbolo | valore | fonte |
|---|---|---|
| FilterRowIn.frames | `le=10000,` | T |
| CreateIn.filters | `max_length=64,` | T |
| CreateIn.star_filters | `Field(None, max_length=64)` | T |

### api/models_planner_frame.py

| simbolo | valore | fonte |
|---|---|---|
| TrialIn.focal_mm | `Field(gt=0, le=20000)` | T |
| TrialIn.factor | `Field(1.0, gt=0, le=5, description="Reducer below 1, Barlow above.")` | T |
| TrialIn.pixel_um | `Field(gt=0, le=50)` | T |
| TrialIn.width_px | `Field(gt=0, le=100000)` | T |
| TrialIn.height_px | `Field(gt=0, le=100000)` | T |
| TrialIn.aperture_mm | `le=5000,` | T |
| FrameIn.rigs | `max_length=2,` | D tavola v84 Planner:949: a second setup, dashed |
| FrameIn.rotation_deg | `lt=360,` | T |
| FrameIn.overlap_pct | `Field(OVERLAP_START_PCT, ge=0, le=90)` | C N.I.N.A. Framing Assistant: overlapPercentage = 0.2 |
| FrameIn.ra_deg | `lt=360,` | T |
| FrameIn.dec_deg | `Field(None, ge=-90, le=90)` | T |
| FrameIn.altitude_deg | `le=90,` | T |

### api/models_projects.py

| simbolo | valore | fonte |
|---|---|---|
| Framing.ra_deg | `Field(ge=0, lt=360)` | T |
| Framing.dec_deg | `Field(ge=-90, le=90)` | T |
| Framing.rotation_deg | `Field(ge=0, lt=180, description="North through East, 0-180.")` | P ADR 0023 |
| Framing.overlap_pct | `Field(default=20, ge=0, lt=100)` | C N.I.N.A. Framing Assistant: overlapPercentage = 0.2 |
| _Name | `Annotated[str, StringConstraints(strip_whitespace=True, min_length=...` | T |
| Start.binning | `Field(default=None, ge=1, le=4)` | T |
| GoalRow.filter | `max_length=200,` | T |

### api/models_selection.py

| simbolo | valore | fonte |
|---|---|---|
| EXPRESSION_LENGTH | `2000` | T |
| MAX_FRAMES | `100_000` | T |

### api/models_site.py

| simbolo | valore | fonte |
|---|---|---|
| SkyMonthMark.month | `Field(ge=1, le=12)` | C Gregorian calendar |
| PointPut.azimuth_deg | `Field(ge=0, lt=360)` | C azimuth, a full turn |
| PointPut.altitude_deg | `Field(ge=-90, le=90)` | C altitude |
| SiteCreate.latitude | `Field(ge=-90, le=90)` | C geographic latitude |
| SiteCreate.longitude | `Field(ge=-180, le=180)` | C geographic longitude |
| SiteCreate.bortle | `Field(None, ge=1, le=9)` | C Bortle 2001: nine classes |
| SiteEdit.latitude | `Field(None, ge=-90, le=90)` | C geographic latitude |
| SiteEdit.longitude | `Field(None, ge=-180, le=180)` | C geographic longitude |
| SiteEdit.bortle | `Field(None, ge=1, le=9)` | C Bortle 2001: nine classes |

### api/models_tonight.py

| simbolo | valore | fonte |
|---|---|---|
| IlluminationPct | `Annotated[int, Field(ge=0, le=100)]` | T |
| MoonOut.ceiling_deg | `le=90,` | T |

### api/models_year.py

| simbolo | valore | fonte |
|---|---|---|
| YearMonthOut.month | `Field(ge=1, le=12)` | T |
| YearFilterOut.ring_from | `le=100,` | T |
| YearFilterOut.ring_to | `le=100,` | T |

### api/nights.py

| simbolo | valore | fonte |
|---|---|---|
| _Values | `Annotated[list[str] \| None, Query(max_length=120)]` | T |
| night_list(limit=) | `Query(20, ge=1, le=500)` | P docs/domini/notti.md |
| night_list(q=) | `Query(None, max_length=200)` | T |

### api/nina_link.py

| simbolo | valore | fonte |
|---|---|---|
| _NAME_MAX | `60` | D ADR 0055: it fits its row |

### api/notifications.py

| simbolo | valore | fonte |
|---|---|---|
| _LONGEST | `2000` | T |
| _TRY_LASTS_S | `60` | T |

### api/orbits.py

| simbolo | valore | fonte |
|---|---|---|
| refresh_orbits@router.post | `router.post("/orbits/refresh", response_model=OrbitsOut, status_cod...` | C RFC 9110 15.3.3: 202 Accepted, the work runs after the answer |

### api/phones.py

| simbolo | valore | fonte |
|---|---|---|
| PairIn.code | `Field(max_length=20)` | T |

### api/pipeline.py

| simbolo | valore | fonte |
|---|---|---|
| ETA_AFTER_S | `60` | P docs/domini/navigazione.md |

### api/planner.py

| simbolo | valore | fonte |
|---|---|---|
| planner_search_name(q=) | `Query("", max_length=200)` | T |
| planner_search_name(limit=) | `Query(7, ge=1, le=20)` | D tavola v84 Planner:749: 7 on the desktop |

### api/planner_body.py

| simbolo | valore | fonte |
|---|---|---|
| _QUARTER | `90` | C Meeus, Astronomical Algorithms, 2nd ed., ch. 53 |
| _SEASONS | `12` | C NASA Planetary Fact Sheet: Jupiter's year is 11.9 of ours |
| _MARGIN | `dt.timedelta(days=body_sky.DAYS + 2)` | T |

### api/planner_globes.py

| simbolo | valore | fonte |
|---|---|---|
| planner_globe@router.get | `responses={200: {"content": {t: {} for t in _TYPES.values()}}},` | C RFC 9110 15.3.1: 200 OK |
| planner_sun_picture@router.get | `responses={200: {"content": {_TYPES["png"]: {}}}},` | C RFC 9110 15.3.1: 200 OK |

### api/plugin_values.py

| simbolo | valore | fonte |
|---|---|---|
| _HUGE | `1e15` | T |

### api/previews.py

| simbolo | valore | fonte |
|---|---|---|
| _KEY | `Query(..., max_length=200)` | T |
| get_preview@router.get | `router.get(PATH, response_class=Response, responses={200: {"content...` | C RFC 9110 15.3.1: 200 OK |
| delete_preview@router.delete | `router.delete(PATH, status_code=204, response_class=Response)` | C RFC 9110 15.3.5: 204 No Content |

### api/projects.py

| simbolo | valore | fonte |
|---|---|---|
| create_project@router.post | `router.post("/projects", response_model=ProjectDetail, status_code=...` | C RFC 9110 15.3.2: 201 Created |

### api/research.py

| simbolo | valore | fonte |
|---|---|---|
| search_binary(name=) | `Query(min_length=1, max_length=40)` | T |

### api/research_measures.py

| simbolo | valore | fonte |
|---|---|---|
| asked(year=) | `Query(None, ge=1, le=9999)` | C ISO 8601: a year is four figures |

### api/research_orbit.py

| simbolo | valore | fonte |
|---|---|---|
| MONTH | `timedelta(days=30)` | P the board's |
| MONTHS_MOST | `600` | T |

### api/research_overview.py

| simbolo | valore | fonte |
|---|---|---|
| read_news@router.put | `router.put("/news/read", status_code=204)` | C RFC 9110: no content |

### api/research_register.py

| simbolo | valore | fonte |
|---|---|---|
| TEXT_MOST | `32 * 1024 * 1024` | T |
| UNREAD_SHOWN | `12` | T |
| LINE_SHOWN | `200` | T |
| NOTE_MOST | `40_000` | T |
| NAMES_MOST | `3000` | T |
| RegisterFileIn.name | `Field(min_length=1, max_length=255)` | C the longest name of a file system |
| delete_file@router.delete | `router.delete("/files/{file_id}", status_code=204)` | C RFC 9110: no content |

### api/research_sent.py

| simbolo | valore | fonte |
|---|---|---|
| mark_published@router.put | `router.put("/files/{file_id}/published", status_code=204)` | C RFC 9110: no content |

### api/research_statistics.py

| simbolo | valore | fonte |
|---|---|---|
| read_statistics(year=) | `Query(None, ge=1, le=9999)` | C ISO 8601: a year is four figures |
| read_standing(year=) | `Query(ge=1, le=9999)` | C ISO 8601: a year is four figures |

### api/review.py

| simbolo | valore | fonte |
|---|---|---|
| settled_objects(limit=) | `Query(50, ge=1, le=500)` | T |

### api/review_write.py

| simbolo | valore | fonte |
|---|---|---|
| _REFUSALS | `(gear.MergeRefusedError, 422, "merge_refused"),` | C RFC 9110 15.5.21: 422 |
| _REFUSALS | `(folders.NotAskedError, 422, "not_asked"),` | C RFC 9110 15.5.21: 422 |
| _REFUSALS | `(decl.UnknownTargetError, 422, "unknown_target"),` | C RFC 9110 15.5.21: 422 |
| _REFUSALS | `(rigs.NotOfKindError, 422, "not_of_kind"),` | C RFC 9110 15.5.21: 422 |
| _REFUSALS | `(rigs.WrongKindError, 422, "wrong_kind"),` | C RFC 9110 15.5.21: 422 |
| _REFUSALS | `(rig_wheel.PlacesError, 422, "places_do_not_fit"),` | C RFC 9110 15.5.21: 422 |
| _REFUSALS | `(gear_create.SpellingTakenError, 409, "spelling_taken"),` | C RFC 9110 15.5.10: 409 |
| _REFUSALS | `(rigs.RigExistsError, 409, "rig_exists"),` | C RFC 9110 15.5.10: 409 |
| _REFUSALS | `(added_objects.OnlineNotFoundError, 409, "online_not_found"),` | C RFC 9110 15.5.10: 409 |

### api/scan.py

| simbolo | valore | fonte |
|---|---|---|
| scan_all@router.post | `router.post("/scan", response_model=ScanAllStarted, status_code=202)` | C RFC 9110 15.3.3: 202 Accepted |

### api/scan_history.py

| simbolo | valore | fonte |
|---|---|---|
| scans(limit=) | `Query(20, ge=1, le=200)` | T |
| scan_unread(limit=) | `Query(100, ge=1, le=1000)` | T |

### api/search.py

| simbolo | valore | fonte |
|---|---|---|
| search_archive(q=) | `Query("", max_length=200)` | T |
| search_archive(limit=) | `Query(5, ge=1, le=20)` | T |

### api/selection_preview.py

| simbolo | valore | fonte |
|---|---|---|
| frame_preview@router.get | `responses={200: {"content": {"image/webp": {}}}},` | C RFC 9110 15.3.1: 200 OK |

### api/selection_starts.py

| simbolo | valore | fonte |
|---|---|---|
| Key | `Annotated[str, Query(max_length=500)]` | T |

### api/site_horizon.py

| simbolo | valore | fonte |
|---|---|---|
| _FILE_NAME | `Query(min_length=1, max_length=120)` | T |
| _AZIMUTH | `Query(ge=0, lt=360)` | C azimuth, a full turn |

### api/sites.py

| simbolo | valore | fonte |
|---|---|---|
| preview_point(latitude=) | `Query(ge=-90, le=90)` | C geographic latitude |
| preview_point(longitude=) | `Query(ge=-180, le=180)` | C geographic longitude |
| list_sites(limit=) | `Query(100, ge=1, le=1000)` | T |
| create_site@router.post | `router.post("/sites", response_model=SiteOut, status_code=201)` | C RFC 9110 15.3.2: 201 Created |

### api/sky.py

| simbolo | valore | fonte |
|---|---|---|
| _STATUS | `{Miss.NO_TILE: 404, Miss.UNREACHABLE: 504}` | C RFC 9110 15.5.5: 404, 15.6.5: 504 |
| sky_map_list(dec_deg=) | `Query(..., ge=-90, le=90)` | T |
| sky_map_file@router.get | `responses={200: {"content": {"image/jpeg": {}, "image/png": {}, _TY...` | C RFC 9110 15.3.1: 200 OK |

### api/sky_events.py

| simbolo | valore | fonte |
|---|---|---|
| VERSION | `3` | T |
| (PAST_DAYS, SATELLITE_DAYS) | `7, 14` | C transit-finder.com/help: over 10-14 days "a rough approximation" |
| (SKY_DAYS, SHADOW_DAYS) | `1100, 365` | D tavola v139: 1100 |
| WITHIN_KM | `80.0` | U transit-finder.com/help: "Default is 80 km" |
| _HALF_DAY | `dt.timedelta(hours=12)` | P ADR 0035 |

### api/sky_objects.py

| simbolo | valore | fonte |
|---|---|---|
| SkyQuery.ra_deg | `Field(ge=0, le=360)` | T |
| SkyQuery.dec_deg | `Field(ge=-90, le=90)` | T |
| SkyViewQuery.radius_deg | `Field(gt=0, le=180, description="From the centre to the view's corn...` | T |
| SkyPointQuery.tolerance_deg | `Field(ge=0, le=10)` | T |

### api/solar_projects.py

| simbolo | valore | fonte |
|---|---|---|
| create_solar_project@router.post | `router.post("/solar-projects", response_model=SolarProjectDetail, s...` | C RFC 9110 15.3.2: 201 Created |

### api/statistics.py

| simbolo | valore | fonte |
|---|---|---|
| _Year | `Annotated[int \| None, Query(ge=1900, le=9999)]` | T |

### api/sun_card.py

| simbolo | valore | fonte |
|---|---|---|
| _LATE | `dt.timedelta(hours=3)` | T |
| _LARGEST | `3` | C tavola v139, Dashboard.dc.html:499 |
| _A_GROUP | `10` | C NOAA SWPC, glossary, "sunspot number": R = k(10g + s) |
| (_SLOT, _SLOTS_A_DAY, _DAYS) | `dt.timedelta(hours=3), 8, 3` | C NOAA SWPC, planetary K-index: 3-hour |
| _LOOKS | `6` | T |
| (_ACTIVE_KP, _STORM_KP) | `4, 5` | C NOAA SWPC, planetary K-index: alerts from 4, "5 or more indicating a geomagnetic storm" |
| _TOP_KP | `9` | C NOAA Space Weather Scales, G4: "Kp = 8, including a 9-" |
| _FLARES_SPAN | `dt.timedelta(hours=24)` | C NOAA SWPC, glossary, "solar activity" |
| (_STRONG_M, _MANY) | `5.0, 5` | C as above |

### api/weather.py

| simbolo | valore | fonte |
|---|---|---|
| FULL_NIGHTS | `3` | P docs/domini/meteo.md: three full nights |
| MAX_NIGHTS | `7` | P docs/domini/meteo.md |

### astap.py

| simbolo | valore | fonte |
|---|---|---|
| TIMEOUT_S | `60` | M over twice the slowest blind solve that succeeds, 23 s, spina-solve.md |
| SEARCH_RADIUS_DEG | `30` | C N.I.N.A. PlateSolveSettings.cs searchRadius = 30 |
| BLIND_RADIUS_DEG | `180` | C ASTAP default radius_search1; N.I.N.A. forces 180 without coordinates |
| _POLE_DEG | `90.0` | T |
| FZ_SINCE | `(2026, 7, 17)` | C ASTAP source: RICE_1 in astap_cli from 2026.07.17 |

### catalog/globes.py

| simbolo | valore | fonte |
|---|---|---|
| _MOON_DEG_KM | `math.radians(1) * 1737.4` | C IAU WGCCRE 2015, table 5 |
| _NEAR_DEG | `0.6` | T |
| (RINGS_FROM, RINGS_TO) | `1.163, 2.339` | M the Cassini and Encke gaps of the strip on the NASA Saturnian Rings Fact Sheet's radii |

### catalog/load.py

| simbolo | valore | fonte |
|---|---|---|
| PARSEC_LY | `3.2616` | C IAU 2015 Resolution B2: 1 pc = 648000/pi au = 3.26156 ly |
| MORE_MOONS | `1.5` | D tavola v76, Riepilogo:132 |
| LIKE_THE_MOON | `0.9` | D tavola v76, Riepilogo:132 |
| PARSEC_STEP | `10` | D tavola v76, Riepilogo:156 |
| NO_PARSECS | `1_000_000` | D tavola v76, Riepilogo:156 |

### catalog/sky_labels.py

| simbolo | valore | fonte |
|---|---|---|
| WHOLE_SKY_DEG | `180.0` | T |

### clock.py

| simbolo | valore | fonte |
|---|---|---|
| _START_HOUR | `12` | P docs/domini/effemeridi.md |

### db/config.py

| simbolo | valore | fonte |
|---|---|---|
| _MARGIN_PCT | `125 - 100` | C Target Scheduler, Exposure Throttle: 125% of the desired exposures are taken |
| KEYS | `"planner_alt_deg": Key(int, 30, "massa d'aria 2 (AAVSO, IRAF)"),` | C AAVSO, IRAF: airmass 2, 30 degrees |
| KEYS | `"planner_min_min": Key(int, 60, "nessuna convenzione: scegli tu"),` | P docs/domini/planner.md |
| KEYS | `"planner_season_pct": Key(int, 67, "nessuna convenzione: scegli tu ...` | P docs/domini/planner.md |
| KEYS | `"planner_month_min": Key(int, 180, "nessuna convenzione: scegli tu"),` | P docs/domini/planner.md |
| KEYS | `"planner_new_min": Key(int, 600, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_broad_s": Key(int, 120, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_narrow_s": Key(int, 300, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_lrgb_l": Key(int, 4, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_sho_ha": Key(int, 4, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_sho_oiii": Key(int, 3, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_sho_sii": Key(int, 3, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_stars_frames": Key(int, 20, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_stars_s": Key(int, 30, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_small_pct": Key(int, 10, _YOURS),` | P docs/domini/planner.md |
| KEYS | `"planner_solar_alt_deg": Key(int, 30, "massa d'aria 2"),` | C airmass 2, 30 degrees, as a low object: ADR 0022 |
| KEYS | `"planner_adc_deg": Key(int, 35, "BAA, M. Lewis 2021"),` | U M. Lewis, JBAA 131(5), 2021 |
| KEYS | `"planner_spot_deg": Key(int, 91, _SPOT),` | U Sky & Telescope, from JUPOS |
| KEYS | `"planner_spot_drift": Key(int, 175, _SPOT),` | U Sky & Telescope, from JUPOS |
| KEYS | `"planner_meeting_deg": Key(int, 5, _YOURS),` | P docs/domini/eventi.md |
| KEYS | `"moon_broad_deg": Key(int, 120, "ACP e Telescopius"),` | U ACP, Telescopius; C Target Scheduler GetMoonAvoidanceLorentzianSeparation |
| KEYS | `"moon_broad_days": Key(int, 10, "nessuna convenzione: scegli tu"),` | P docs/domini/planner.md |
| KEYS | `"moon_oiii_deg": Key(int, 90, "Telescopius"),` | U Telescopius |
| KEYS | `"moon_oiii_days": Key(int, 10, "nessuna convenzione: scegli tu"),` | P docs/domini/planner.md |
| KEYS | `"moon_narrow_deg": Key(int, 60, "Target Scheduler"),` | C Target Scheduler |
| KEYS | `"moon_narrow_days": Key(int, 7, "Target Scheduler"),` | C Target Scheduler |
| KEYS | `20,` | U MPC WhatsUp: the default least distance from the Moon |
| MOON_FLOORS | `(-5, 0, 5, 10)` | C Bara et al. 2021, arXiv 2104.10616: TESS, under -5 degrees the Moon is not felt |
| RANGES | `"moon_good_pct": (0, 100),` | T |
| RANGES | `"moon_limit_pct": (0, 100),` | T |
| RANGES | `"planner_alt_deg": (0, 90),` | T |
| RANGES | `"planner_min_min": (15, 720),` | T |
| RANGES | `"planner_season_pct": (10, 100),` | T |
| RANGES | `"planner_month_min": (0, 720),` | T |
| RANGES | `"planner_new_min": (30, 6000),` | T |
| RANGES | `"planner_broad_s": (1, 1800),` | T |
| RANGES | `"planner_narrow_s": (1, 1800),` | T |
| RANGES | `(1, 20),` | T |
| RANGES | `"planner_stars_frames": (1, 1000),` | T |
| RANGES | `"planner_stars_s": (1, 1800),` | T |
| RANGES | `"planner_margin_pct": (0, 100),` | T |
| RANGES | `"planner_small_pct": (1, 100),` | T |
| RANGES | `"planner_solar_alt_deg": (0, 90),` | T |
| RANGES | `"planner_adc_deg": (0, 90),` | T |
| RANGES | `"planner_spot_deg": (0, 360),` | T |
| RANGES | `"planner_spot_drift": (-1000, 1000),` | T |
| RANGES | `"planner_meeting_deg": (1, 10),` | T |
| RANGES | `"moon_broad_deg": (0, 180),` | T |
| RANGES | `"moon_broad_days": (1, 15),` | T |
| RANGES | `"moon_oiii_deg": (0, 180),` | T |
| RANGES | `"moon_oiii_days": (1, 15),` | T |
| RANGES | `"moon_narrow_deg": (0, 180),` | T |
| RANGES | `"research_moon_deg": (0, 180),` | T |
| RANGES | `"moon_narrow_days": (1, 15),` | T |
| RANGES | `"nina_dither_every": (1, 100),` | T |
| STEPS | `{"planner_new_min": 30}` | D tavola v84 Planner:922 |

### ephemeris/__init__.py

| simbolo | valore | fonte |
|---|---|---|
| (EARTH_KM, EARTH_POLAR_KM) | `6378.137, 6356.752314` | C WGS84: a = 6378137 m, 1/f = 298.257223563 |
| SUN_ARCSEC | `959.63` | C Auwers 1891, in Espenak's elements and in SunPy's constants: 959.63 |
| GRID_STEP_MIN | `3` | T |
| TRACK_STEP_MIN | `15` | T |
| DOME_STEP_MIN | `30` | T |
| CALENDAR_STEP_MIN | `5` | T |
| SYNODIC_MONTH_DAYS | `29.530588861` | C Meeus, Astronomical Algorithms, 2nd ed., ch. 49 |
| MAX_DECLINATION_DEG | `28.8` | C lunar standstill: declination up to 28.725 degrees, Wikipedia "Lunar standstill" |
| CEILING_STEP_DEG | `15` | T |

### ephemeris/airmass.py

| simbolo | valore | fonte |
|---|---|---|
| SEEING_POWER | `0.6` | C ESO La Silla seeing, eso.org/sci/facilities/lasilla/astclim/seeing.html |

### ephemeris/bodies.py

| simbolo | valore | fonte |
|---|---|---|
| _DAY_S | `24 * SECONDS_PER_HOUR` | C ISO 8601: a day is 24 hours |
| _SKY_DEG_H | `360 * 1.00273781191135448 / 24` | C IERS Conventions 2010, eq. 5.15 |

### ephemeris/dome.py

| simbolo | valore | fonte |
|---|---|---|
| (_TURN_DIGITS, _PLACE_DIGITS) | `7, 4` | T |

### ephemeris/eclipses.py

| simbolo | valore | fonte |
|---|---|---|
| (MOON_K, MOON_K_DARK) | `0.2725076, 0.272281` | C NASA, SEmono/reference/radius.html: k = 0.2725076 exterior contacts, 0.272281 interior |
| _AIR | `1.01` | C Danjon's rule, NASA LEcat5/shadow.html: 1.01 |
| (_AROUND_H, _STEP_S) | `5, 20` | T |

### ephemeris/edges.py

| simbolo | valore | fonte |
|---|---|---|
| FREE_DEG | `90.0` | C altitude of the zenith |
| _ROUND | `2` | T |
| _BESIDE_DEG | `0.01` | T |

### ephemeris/from_above.py

| simbolo | valore | fonte |
|---|---|---|
| POINTS | `120` | T |
| (NEAREST_AU, FARTHEST_AU) | `1.9, 5.6` | P the board's |
| MARGIN | `1.08` | P the board's |
| BEYOND | `2.0` | T |
| NAMED_FROM | `0.17` | P the board's: forty of its 235 units |
| _MINUTES_A_DAY | `1440` | U |

### ephemeris/geomagnetic.py

| simbolo | valore | fonte |
|---|---|---|
| POLE | `(80.87, -72.84)` | C IAGA IGRF-14, coefficients g10, g11, h11 of 2025 carried to 2027 |
| SEEN_FROM | `((9, 40), (8, 45), (7, 50), (6, 55))` | C NOAA Space Weather Scales, geomagnetic storms G2-G5: "typically 55, 50, 45, 40 degrees" |
| (_EDGE_DEG, _EDGE_STEP_DEG) | `66, 2` | C NOAA SWPC, Tips on Viewing the Aurora: "approximately 66 degrees", "about 2 degrees" |

### ephemeris/globe.py

| simbolo | valore | fonte |
|---|---|---|
| RADIUS_KM | `"sun": 695700, "moon": 1737.4, "mercury": 2440.53, "venus": 6051.8,...` | C IAU WGCCRE 2015, Archinal et al. 2018, table 4; NAIF pck00011.tpc |
| RADIUS_KM | `"jupiter": 71492, "saturn": 60268, "uranus": 25559, "neptune": 24764,` | C IAU WGCCRE 2015, Archinal et al. 2018, table 4; NAIF pck00011.tpc |
| FLATTENING | `"sun": 0, "moon": 0, "mercury": 1 - 2438.26 / 2440.53, "venus": 0,` | C as above |
| FLATTENING | `"mars": 1 - 3376.20 / 3396.19, "jupiter": 1 - 66854 / 71492, "satur...` | C as above |
| FLATTENING | `"uranus": 1 - 24973 / 25559, "neptune": 1 - 24341 / 24764,` | C as above |
| _SPIN | `"sun": (286.13, 0, 63.87, 0, 84.176, 14.1844),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"moon": (269.9949, 0.0031, 66.5392, 0.0130, 38.3213, 13.17635815),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"mercury": (281.0103, -0.0328, 61.4155, -0.0049, 329.5988, 6.1385108),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"venus": (272.76, 0, 67.16, 0, 160.20, -1.4813688),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"mars": (317.269202, -0.10927547, 54.432516, -0.05827105, 176.04986...` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"jupiter": (268.056595, -0.006499, 64.495303, 0.002413, 284.95, 870...` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"saturn": (40.589, -0.036, 83.537, -0.004, 38.90, 810.7939024),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"uranus": (257.311, 0, -15.175, 0, 203.81, -501.1600928),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _SPIN | `"neptune": (299.36, 0, 43.46, 0, 249.978, 541.1397757),` | C IAU WGCCRE 2015, tables 1-2; the Moon 2009 |
| _MOON_TERMS | `(125.045, -0.0529921, -3.8787, 1.5419, 3.5610), (250.089, -0.105984...` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _MOON_TERMS | `(260.008, 13.0120009, 0.0700, -0.0278, -0.0642), (176.625, 13.34071...` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _MOON_TERMS | `(357.529, 0.9856003, 0, 0, 0.0252), (311.589, 26.4057084, 0.0072, -...` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _MOON_TERMS | `(134.963, 13.0649930, 0, 0.0009, -0.0047), (276.617, 0.3287146, 0, ...` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _MOON_TERMS | `(34.226, 1.7484877, 0, 0, 0.0028), (15.134, -0.1589763, -0.0052, 0....` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _MOON_TERMS | `(119.743, 0.0036096, 0, 0, 0.0040), (239.961, 0.1643573, 0, 0, 0.00...` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _MOON_TERMS | `(25.053, 12.9590088, 0.0043, -0.0009, -0.0044),` | C IAU WGCCRE 2009, table 2, E1-E13 |
| _SLOW_TERMS | `"mars": ((79.398797, 0.5042615, 0.419057, 0, 0), (166.325722, 0.504...` | C IAU WGCCRE 2015, tables 1-2 |
| _SLOW_TERMS | `(95.391654, 0.5042615, 0, 0, 0.584542)),` | C IAU WGCCRE 2015, tables 1-2 |
| _SLOW_TERMS | `"neptune": ((357.85, 52.316, 0.70, -0.51, -0.48),),` | C IAU WGCCRE 2015, tables 1-2 |
| _SECOND_SYSTEM | `(43.3, 870.270)` | C IAU WGCCRE 2015, table 1, note on Jupiter's systems I and II |
| J2000_JD | `2451545.0` | C IAU: the epoch J2000.0 |
| _CENTURY_DAYS | `36525` | C IAU |
| _MONTH_DAYS | `365.25 / 12` | C IAU |
| _SYNODIC_DAYS | `"mercury": 115.9, "venus": 583.9, "mars": 779.9, "jupiter": 398.9, ...` | C NASA Planetary Fact Sheet, synodic periods |
| _SYNODIC_DAYS | `"uranus": 369.7, "neptune": 367.5,` | C NASA Planetary Fact Sheet, synodic periods |

### ephemeris/horizon.py

| simbolo | valore | fonte |
|---|---|---|
| MIN_POINTS | `2` | C N.I.N.A. CustomHorizon.cs, GroomHorizonData: fewer than two entries is not a horizon |
| FULL_TURN | `360.0` | C N.I.N.A. CustomHorizon.cs, GroomHorizonData: the edges 0 and 360 |

### ephemeris/jovian.py

| simbolo | valore | fonte |
|---|---|---|
| _EPOCH_JD | `2433282.5` | C IMCCE L1.2: Julian day 2433282.5, 1950 January 1.0 TT |
| (_SEARCH_MIN, _FINE_S) | `4, 30` | T |
| _SIDE_H | `5` | T |
| MOON_RADIUS_KM | `GalileanMoon.IO: 1821.49, GalileanMoon.EUROPA: 1560.8, GalileanMoon...` | C JPL Horizons, physical data of 501-504 |
| MOON_RADIUS_KM | `GalileanMoon.CALLISTO: 2410.3,` | C JPL Horizons, physical data of 501-504 |

### ephemeris/kepler.py

| simbolo | valore | fonte |
|---|---|---|
| DAY_S | `86400.0` | C IAU: the day of 86400 SI seconds |
| MU_SUN | `GM_SUN_DE440_km3_s2 / AU_KM**3 * DAY_S**2` | C JPL DE440: GM of the Sun, via skyfield.constants |
| _LAGUERRE_N | `5` | C |
| _ITERATIONS | `60` | T |
| _TOLERANCE | `1e-13` | T |
| _SERIES_BELOW | `0.1` | T |

### ephemeris/many.py

| simbolo | valore | fonte |
|---|---|---|
| _BLOCK | `1_000_000` | T |
| _WRAP_DEG | `90.0` | T |

### ephemeris/meetings.py

| simbolo | valore | fonte |
|---|---|---|
| (_MOON_STEP_H, _PLANET_STEP_H) | `1, 6` | T |
| (_AROUND_H, _STEP_S) | `3, 20` | T |
| _REACH_DEG | `1.31` | C Meeus ch. 55 and 47: the Moon at its nearest |

### ephemeris/minor.py

| simbolo | valore | fonte |
|---|---|---|
| ACTIVE_AU | `2.808` | C Marsden, Sekanina & Yeomans 1973, AJ 78, 211: g(r), r0 = 2.808 au |
| MEASURED_Q_AU | `0.29` | M NEOWISE, q 0.293 au: the closest perihelion crossed in test_ephemeris_minor, 0,01' |
| CLOSE_D | `3.0` | M 0.0005 au of error three days from it, 15 au a few hours from it |
| FOLLOWED_D | `11_000.0` | T |
| _HG | `((3.33, 0.63), (1.87, 1.22))` | C Bowell et al. 1989, Asteroids II, p. 549: the H, G phase function |

### ephemeris/moon.py

| simbolo | valore | fonte |
|---|---|---|
| _MAIN_PHASES | `_MAIN_PHASES = ((0, MoonPhase.NEW), (90, MoonPhase.FIRST_QUARTER), ...` | C USNO https://aa.usno.navy.mil/faq/moon_phases: phase angle 0, 90, 180, 270; crescent < half |
| _MAIN_PHASES | `(270, MoonPhase.LAST_QUARTER))` | C USNO https://aa.usno.navy.mil/faq/moon_phases: phase angle 0, 90, 180, 270; crescent < half |

### ephemeris/mpc.py

| simbolo | valore | fonte |
|---|---|---|
| _CENTURY | `{"I": 1800, "J": 1900, "K": 2000}` | C MPC MPOrbitFormat.html: packed dates, century letter I=1800, J=1900, K=2000 |

### ephemeris/nbody.py

| simbolo | valore | fonte |
|---|---|---|
| _PLANETS_GM | `"mercury barycenter": 22031.780000,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"venus barycenter": 324858.592000,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"earth barycenter": 403503.235502,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"mars barycenter": 42828.375214,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"jupiter barycenter": 126712764.800000,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"saturn barycenter": 37940585.200000,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"uranus barycenter": 5794548.600000,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _PLANETS_GM | `"neptune barycenter": 6836527.100580,` | C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8 |
| _GM | `np.array(list(_PLANETS_GM.values())) / AU_KM**3 * DAY_S**2` | C Folkner 2014, above |

### ephemeris/planets.py

| simbolo | valore | fonte |
|---|---|---|
| PLANET_RISESET_DEG | `-0.5667` | C USNO https://aa.usno.navy.mil/faq/RST_defs: stars and planets at zenith distance 90d 34m |

### ephemeris/satellites.py

| simbolo | valore | fonte |
|---|---|---|
| SIZE_M | `{Satellite.ISS: 109.0, Satellite.TIANGONG: 55.0, Satellite.HUBBLE: ...` | C NASA, Space Station Facts and Figures; english.www.gov.cn, Wentian; NASA, Hubble |
| (_SEARCH_S, _PASS_S) | `30, 1` | T |
| (_NEAR_S, _FINE_S) | `6.0, 0.01` | T |
| (_TRACK_KM, _TRACK_POINTS) | `400.0, 61` | T |
| _PLACE_DECIMALS | `5` | T |
| (_TRACK_S, _TRACK_STEP_S) | `80.0, 0.2` | T |
| _ROUNDS | `3` | T |

### ephemeris/stations.py

| simbolo | valore | fonte |
|---|---|---|
| _RADIUS_AU | `6378.137 / 149_597_870.7` | C WGS 84; IAU 2012 B2 |

### ephemeris/sun.py

| simbolo | valore | fonte |
|---|---|---|
| _HALF_HOUR | `dt.timedelta(minutes=30)` | T |
| _YEAR | `366` | T |
| _AROUND_MIDNIGHT | `range(-30, 31, 10)` | T |
| _HAIR | `1e-9` | T |

### frame_previews.py

| simbolo | valore | fonte |
|---|---|---|
| FREE_BYTES | `2**30` | T |

### ground_map.py

| simbolo | valore | fonte |
|---|---|---|
| KEPT_S | `30 * 86400` | C the same policy: "cache each tile for at least 7 days" |
| ZOOMS | `range(5, 18)` | T |

### home_net.py

| simbolo | valore | fonte |
|---|---|---|
| _FAR | `("192.0.2.1", 9)` | C RFC 5737 par. 3: TEST-NET-1, documentation |

### levels.py

| simbolo | valore | fonte |
|---|---|---|
| TILT_GOOD_PCT | `10.0` | C ASTAP manual: "equal or less than 10% ... good"; software-ok |
| TILT_PROBLEM_PCT | `20.0` | C ASTAP manual: "equal or more than 20% ... tilt problem"; software-ok |
| IDEAL_LOW_PX | `2.0` | C astronomy.tools CCD Suitability; Nyquist, Dhillon PHY217; Starizona |
| IDEAL_HIGH_PX | `3.0` | C astronomy.tools CCD Suitability; Nyquist, Dhillon PHY217; Starizona |
| MOON_GREY_PCT | `25.0` | C ING Technical Note 127: dark time lit fraction under 0.25 |
| MOON_BRIGHT_PCT | `65.0` | C ING Technical Note 127: grey time to 0.65, then bright |

### login/account.py

| simbolo | valore | fonte |
|---|---|---|
| PASSWORD_MIN | `15` | C NIST SP 800-63B-4 3.1.1.2: 15 characters when it is the only factor |
| PASSWORD_MAX | `128` | C NIST SP 800-63B-4 3.1.1.2: at least 64 must be allowed |
| USER_MAX | `60` | D ADR 0058: it fits its row |
| (_N, _R, _P) | `2**14, 8, 5` | C OWASP Password Storage: N=2^14 (16 MiB), r=8, p=5, for a NAS with little memory |
| _SALT_BYTES | `16` | C NIST SP 800-63B-4 3.1.1.2: at least 32 bits; RFC 7914 test vectors use 16 |

### login/sessions.py

| simbolo | valore | fonte |
|---|---|---|
| STAYS_S | `30 * 24 * SECONDS_PER_HOUR` | D ADR 0058 |
| VISIT_S | `24 * SECONDS_PER_HOUR` | C NIST SP 800-63B-4 2.2.3: 24 hours, AAL2's |
| _AGENT_KEPT | `300` | T |

### login/tries.py

| simbolo | valore | fonte |
|---|---|---|
| FREE | `5` | D ADR 0058 |
| _FIRST_WAIT_S | `30` | C NIST SP 800-63B-4 3.2.2: "e.g., 30 seconds up to an hour" |
| CLOSED_AT | `100` | C NIST SP 800-63B-4 3.2.2: no more than 100, then the password is disabled |
| _KEPT | `1000` | T |

### measure_list.py

| simbolo | valore | fonte |
|---|---|---|
| STARTS | `(1, 51, 101, 201, 401, 801, 1601, 3201, 6401)` | C ImageAnalysis par. 2.1.7; software-ok |

### net.py

| simbolo | valore | fonte |
|---|---|---|
| TIMEOUT_S | `15` | P ADR 0038 |
| WATCHED_TIMEOUT_S | `10` | C Nielsen 1993: 10 s attention limit |
| _REFUSALS | `frozenset({400, 401, 403})` | C RFC 9110 15.5.1-15.5.4 |
| _KEY_REFUSED | `frozenset({401, 403})` | C RFC 9110 15.5.2, 15.5.4 |
| _LIMIT | `429` | C RFC 6585 4 |

### notify/app_alerts.py

| simbolo | valore | fonte |
|---|---|---|
| (_HOUR_S, _DAY_S) | `3600, 86400` | T |
| _QUIET_S | `2 * 60` | T |
| (_SCAN_LASTS_S, _TROUBLE_LASTS_S) | `2 * _HOUR_S, _DAY_S` | T |
| _AWAY_S | `10 * 60` | T |
| _LOST_DAYS | `14` | T |
| _EVENING_H | `17` | T |
| _WORSE | `5` | T notifiche.md par. 1 |
| _MORNING_H | `9` | T |
| (_LOW_GIB, _ENOUGH_GIB) | `2, 3` | T |
| _GIB | `2**30` | C IEC 80000-13: gibi |

### notify/devices.py

| simbolo | valore | fonte |
|---|---|---|
| _KEY_BYTES | `32` | C RFC 8292 3.2: VAPID signs with ES256, on P-256 |
| _SHOWN | `16` | D notifiche.md par. 3: enough to be its own, too few to be called |

### notify/nina_alerts.py

| simbolo | valore | fonte |
|---|---|---|
| (_MINUTE_S, _HOUR_S) | `60, 3600` | T |
| _RESTART_S | `5 * _MINUTE_S` | T notifiche.md par. 1 |
| _REARM_S | `5 * _MINUTE_S` | T notifiche.md par. 1 |
| _SETTLE_S | `2 * _MINUTE_S` | T |
| _CLOSING_S | `3 * _MINUTE_S` | T |
| _LATE_S | `10 * _MINUTE_S` | T |
| _OFFLINE_S | `5 * _MINUTE_S` | T notifiche.md par. 1 |
| (_MISSED, _QUIET_S) | `3, 15 * _MINUTE_S` | D tavola Torre di controllo v92, as `tower._silent` |
| _TIDY_S | `15 * _MINUTE_S` | T |
| _SEVERAL | `2` | D tavola Torre di controllo v93 |
| (_SOON_S, _LONG_S) | `2 * _HOUR_S, 8 * _HOUR_S` | T |

### notify/push.py

| simbolo | valore | fonte |
|---|---|---|
| _GONE | `frozenset({404, 410})` | C RFC 8030 7.3 |
| _LATER | `429` | C RFC 8030 8.4 |
| _SERVER | `500` | C RFC 9110 15.6 |

### notify/register.py

| simbolo | valore | fonte |
|---|---|---|
| _AGAIN_S | `30` | T |
| _AGAIN_MOST_S | `15 * 60` | T |
| (TITLE_MOST, BODY_MOST) | `120, 400` | C RFC 8030 7.2: 4096 bytes a service must take |
| _PRINT | `16` | T |

### notify/research_alerts.py

| simbolo | valore | fonte |
|---|---|---|
| _DAY_S | `24 * SECONDS_PER_HOUR` | C ISO 8601: a day is 24 hours |
| (_EVENING_LASTS_S, _SAID_LASTS_S) | `4 * SECONDS_PER_HOUR, _DAY_S` | T |
| _NEW_S | `7 * _DAY_S` | T |
| _PATHS_S | `12 * SECONDS_PER_HOUR` | T |
| _CIRCULAR_S | `2 * _DAY_S` | T |
| _NAMED | `dt.timedelta(days=60)` | T |
| _FOLLOWED_DAYS | `90` | T |

### notify/rounds.py

| simbolo | valore | fonte |
|---|---|---|
| _TICK_S | `60 / 3` | T |
| _SLOW_S | `5 * 60` | T |
| _SLEPT_S | `3 * 60` | T |

### notify/words.py

| simbolo | valore | fonte |
|---|---|---|
| _NAMED_MOST | `3` | T |

### optics_limits.py

| simbolo | valore | fonte |
|---|---|---|
| DIFFRACTION_FWHM_PER_LAMBDA_D | `1.029` | C en.wikipedia.org/wiki/Airy_disk: "full width at half maximum ... 1.029" |
| V_BAND_NM | `551.0` | C en.wikipedia.org/wiki/Photometric_system: V 551 nm |
| PIXEL_FWHM_PER_PIXEL | `2 * math.sqrt(2 * math.log(2)) / math.sqrt(12)` | P ADR 0039 |

### orbits/fetch.py

| simbolo | valore | fonte |
|---|---|---|
| EVERY_DAYS | `30` | P ADR 0026 |
| BRIGHT_AT_OPPOSITION | `12.0` | U BAA Computing Section, asteroid charts |
| DEFAULT_G | `0.15` | C Bowell et al. 1989: G when none was measured |
| NEAR_EARTH_Q_AU | `1.3` | C CNEOS: a near-Earth object has perihelion under 1.3 au |

### orbits/satellites.py

| simbolo | valore | fonte |
|---|---|---|
| (EVERY_H, RETRY_H) | `6, 2` | T |
| AGAIN | `timedelta(hours=2)` | C CelesTrak, usage-policy.php: updates once every 2 hours |

### pipeline/altitude.py

| simbolo | valore | fonte |
|---|---|---|
| _DEG_PER_HOUR | `15.0` | C 360 degrees in 24 sidereal hours |

### pipeline/background.py

| simbolo | valore | fonte |
|---|---|---|
| EDGE_SHARE | `1 / 65535` | C ImageAnalysis par. 2.1.2: e = 1/65535 of [0, 1 |
| MAX_TILES | `16` | C ImageAnalysis par. 2.1.3: a grid of up to 16 x 16 tiles; software-ok |
| MIN_TILE_PX | `32` | C ImageAnalysis par. 2.1.3: tiles of at least 32 x 32 pixels; software-ok |
| SURFACE_SAMPLES | `257` | T |
| BANDING_REACH | `50` | C ImageAnalysis par. 2.1.3: within fifty rows; software-ok |
| MEDIAN_SE | `1.2533` | C ImageAnalysis eq. 15; Kenney & Keeping 1962; software-ok |

### pipeline/capacity.py

| simbolo | valore | fonte |
|---|---|---|
| ASTAP_RAM_BYTES | `160 * 2**20` | P ADR 0033, D7: measured per process on 26 MP |
| RAM_SHARE | `4` | P ADR 0033, D7 |
| CORE_SHARE | `2` | P ADR 0033, D7 |
| THREADS_PER_CORE | `2` | T |

### pipeline/changes.py

| simbolo | valore | fonte |
|---|---|---|
| LEFT_OUT_KEPT | `100` | P ADR 0038 |

### pipeline/cores.py

| simbolo | valore | fonte |
|---|---|---|
| MIN_STRIP_ROWS | `256` | T |
| MIN_PARALLEL_VALUES | `1_000_000` | T |
| STARS_A_CORE | `500` | T |
| MEDIAN_SAMPLE | `100_000` | T |
| MEDIAN_SAMPLE_SIGMAS | `6.0` | T |

### pipeline/debayer.py

| simbolo | valore | fonte |
|---|---|---|
| COLOURS | `"RGGB": ((0, 1), (1, 2)),` | C BAYERPAT: letters row by row from pixel 0 |
| COLOURS | `"BGGR": ((2, 1), (1, 0)),` | C BAYERPAT: letters row by row from pixel 0 |
| COLOURS | `"GBRG": ((1, 2), (0, 1)),` | C BAYERPAT: letters row by row from pixel 0 |
| COLOURS | `"GRBG": ((1, 0), (2, 1)),` | C BAYERPAT: letters row by row from pixel 0 |
| (K1, K2) | `1.5, 0.5` | C Chang 1999 |
| BORDER | `2` | T |
| STRIP | `256` | T |
| _STRAIGHT | `((7, 17, 1), (2, 12, 1), (6, 16, 0.5), (8, 18, 0.5), (1, 11, 0.5), ...` | C Chang 1999 |
| _STRAIGHT | `((13, 11, 1), (14, 12, 1), (8, 6, 0.5), (18, 16, 0.5), (9, 7, 0.5),...` | C Chang 1999 |
| _STRAIGHT | `((17, 7, 1), (22, 12, 1), (18, 8, 0.5), (16, 6, 0.5), (23, 13, 0.5)...` | C Chang 1999 |
| _STRAIGHT | `((11, 13, 1), (10, 12, 1), (16, 18, 0.5), (6, 8, 0.5), (15, 17, 0.5...` | C Chang 1999 |
| _GREEN | `((8, 16, 1), (4, 12, 1), (3, 11, 1), (9, 17, 1)),` | C Chang 1999 |
| _GREEN | `((18, 6, 1), (24, 12, 1), (19, 7, 1), (23, 11, 1)),` | C Chang 1999 |
| _GREEN | `((6, 18, 1), (0, 12, 1), (5, 17, 1), (1, 13, 1)),` | C Chang 1999 |
| _GREEN | `((16, 8, 1), (20, 12, 1), (21, 13, 1), (15, 7, 1)),` | C Chang 1999 |
| _OTHER | `((8, 16, 1), (4, 12, 1), (7, 11, 0.5), (13, 17, 0.5), (3, 7, 0.5), ...` | C Chang 1999 |
| _OTHER | `((18, 6, 1), (24, 12, 1), (13, 7, 0.5), (17, 11, 0.5), (19, 13, 0.5...` | C Chang 1999 |
| _OTHER | `((6, 18, 1), (0, 12, 1), (11, 17, 0.5), (7, 13, 0.5), (5, 11, 0.5),...` | C Chang 1999 |
| _OTHER | `((16, 8, 1), (20, 12, 1), (17, 13, 0.5), (11, 7, 0.5), (21, 17, 0.5...` | C Chang 1999 |
| _GREEN_SUMS | `(1, 2, 3, 7, 11, 12, 13), (7, 9, 12, 13, 14, 17, 19), (11, 12, 13, ...` | C Chang 1999 |
| _GREEN_SUMS | `(5, 7, 10, 11, 12, 15, 17), (3, 7, 8, 9, 13), (13, 17, 18, 19, 23),...` | C Chang 1999 |
| _GREEN_SUMS | `(11, 15, 16, 17, 21),` | C Chang 1999 |
| _OTHER_SUMS | `(2, 6, 7, 8, 12), (8, 12, 13, 14, 18), (12, 16, 17, 18, 22), (6, 10...` | C Chang 1999 |
| _OTHER_SUMS | `(3, 4, 7, 8, 9, 12, 13), (12, 13, 17, 18, 19, 23, 24), (0, 1, 5, 6,...` | C Chang 1999 |
| _OTHER_SUMS | `(11, 12, 15, 16, 17, 20, 21),` | C Chang 1999 |

### pipeline/detect.py

| simbolo | valore | fonte |
|---|---|---|
| STRUCTURE_LAYERS | `5` | C StarDetector structureLayers, SubframeSelector default; software-ok |
| STRUCTURE_REACH | `2 ** (STRUCTURE_LAYERS - 1)` | D kernel radius: 2^L + 1 px across |
| STRUCTURE_CUT | `0.01` | M plan 26.48.1: sigma doubling per layer, 1.3 / 2.5 / 5 / 10 px |
| STRUCTURE_BLUR | `STRUCTURE_REACH / np.sqrt(-2 * np.log(STRUCTURE_CUT))` | D Gaussian at the cut |
| STRUCTURE_SIGMA | `2.11` | M plan 26.48.2: 2.09-2.12 on 7 sparse mono; misure.md |
| MIN_PIXELS | `3` | M plan 26.48.1: his smallest star 3 px in 185 frames, more in the rest |
| MAX_DISTORTION | `0.6` | C StarDetector maxDistortion, SubframeSelector default; software-ok |
| MIN_COVERAGE | `(1 - MAX_DISTORTION) * np.pi / 4` | D a disc fills pi / 4 of its square |
| APERTURE_SNR | `16.5` | M plan 26.48.1: 16.2-16.7 per profile, his structures and ring |
| APERTURE_PX | `2` | M plan 26.45: the aperture whose threshold does not follow the FWHM |
| PEAK_RADIUS | `2` | C PJSR StarDetector defaults; software-ok; C StarDetector localDetectionFilterRadius default; software-ok |
| BRIGHT_LEVEL | `0.75` | C StarDetector localMaximaDetectionLimit default; software-ok |
| RING_MARGIN | `6` | M plan 26.48: as RING_GROW |
| MIN_RING | `16` | T |
| PREFILTER_SNR | `8.0` | M plan 26.48: no star of his under it |
| FLUX_GROW | `3` | M plan 26.48.1: flux within 5% of the truth; 2 px 10% short at sigma 3.5 |
| GROW_MARGIN | `2 * FLUX_GROW + 2` | D chessboard distance: two steps of FLUX_GROW, one row each |
| _EIGHT | `np.ones((3, 3), dtype=bool)` | D 8-connected: diagonal pixels of a star join it |

### pipeline/field.py

| simbolo | valore | fonte |
|---|---|---|
| PSF_SNR_C3 | `1.316e-7` | C PixInsight ImageWeighting, eq. 23-24; software-ok |
| PSF_SNR_C4 | `4.987e6` | C PixInsight ImageWeighting, eq. 23-24; software-ok |
| PSFSW_C1 | `5.326e-6` | C PixInsight ImageWeighting, eq. 22; software-ok |
| PSFSW_C2 | `9.0e6` | C PixInsight ImageWeighting, eq. 22; software-ok |
| MESH_PX | `64` | C sep docs: Background bw, bh default |
| PLANE_EXPLAINS | `0.5` | D R^2 over one half: the plane explains the larger part |
| TILT_MIN_STARS | `32` | C ImageAnalysis par. 2.1.6: at least 32 fitted stars; software-ok |

### pipeline/fingerprint.py

| simbolo | valore | fonte |
|---|---|---|
| FINGERPRINT_BYTES | `65536` | P docs/domini/spina.md |
| BLOCK | `2880` | C FITS 4.0 3.1: 2880-byte blocks |
| CARD | `80` | C FITS 4.0 4.1.1: 80-character records |
| _BYTES | `{8: 1, 16: 2, 32: 4, 64: 8, -32: 4, -64: 8}` | C FITS 4.0 table 8: BITPIX |
| _MAX_AXES | `999` | C FITS 4.0 4.4.1.1: NAXIS at most 999 |
| _MAX_BYTES | `2**62` | T |

### pipeline/inspection.py

| simbolo | valore | fonte |
|---|---|---|
| THIRDS | `3` | C ASTAP unit_inspector_plot.pas CCDinspector: the nine areas; software-ok |
| OUTER_SHARE | `0.75` | C ASTAP manual, hnsky.org/astap.htm, Image inspection; software-ok |

### pipeline/measure.py

| simbolo | valore | fonte |
|---|---|---|
| FRAMES_AT_ONCE | `2` | T |
| BYTES_PER_PIXEL | `85` | T |

### pipeline/mmt.py

| simbolo | valore | fonte |
|---|---|---|
| LAYERS | `8` | C ImageWeighting par. 2.3: models at the scale of 256 pixels; software-ok |
| SN_HALF_NORMAL | `2.054326` | C ImageWeighting eq. 15, 20: 1 / 0.4867777; software-ok |

### pipeline/night_measures.py

| simbolo | valore | fonte |
|---|---|---|
| TREND | `24` | D tavola v76, MisureFrame:226 |
| TREND_MIN | `4` | D tavola v76, MisureFrame:226 |

### pipeline/noise.py

| simbolo | valore | fonte |
|---|---|---|
| B3 | `np.array([1, 4, 6, 4, 1]) / 16` | C Starck & Murtagh, starlet B3 spline kernel |
| LAYERS | `4` | C PixInsight ImageWeighting par. 3.1.2: the first four wavelet layers; software-ok |
| K_SIGMA | `3.0` | C Starck & Murtagh 1998 par. 2.2: k "often" 3 |
| BIAS | `0.974` | C Starck & Murtagh 1998 par. 3: sigma divided by 0.974 |
| TOLERANCE | `1e-4` | T |
| MAX_ROUNDS | `20` | T |
| NOISE_FLOOR_ADU | `0.2887` | D uniform quantization noise, step/sqrt(12) |
| TAPS | `(np.float32(B3[0]), np.float32(B3[1]), np.float32(B3[2]))` | C Starck & Murtagh, B3 |
| MEDIAN_LAYER2_GAIN | `0.1492` | M plan 26.48.2: 3x3 median of Gaussian noise, 4 x 4 MP, +-0.0001 |

### pipeline/pixel_stats.py

| simbolo | valore | fonte |
|---|---|---|
| BWMV_MADS | `9.0` | C ImageAnalysis eq. 10: u = (v - M) / (9 MAD); software-ok |
| BWMV_NORMAL | `0.990905` | C ImageAnalysis eq. 9: sqrt BWMV consistent with a normal; software-ok |
| ENTROPY_BINS | `16` | C ImageAnalysis eq. 11: bins of Sigma / 16; software-ok |
| SCALE_REJECTION | `4.0` | C ImageAnalysis par. 2.1.4: farther than four times; software-ok |
| SCALE_ROUNDS | `2` | C ImageAnalysis par. 2.1.4: computed again twice; software-ok |

### pipeline/pixels.py

| simbolo | valore | fonte |
|---|---|---|
| MIN_IMAGE_SIDE_PX | `20` | T |
| _TYPES | `{8: ">u1", 16: ">i2", 32: ">i4"}` | C FITS 4.0 table 8: BITPIX |

### pipeline/preview.py

| simbolo | valore | fonte |
|---|---|---|
| SHADOWS_CLIP | `-2.8` | P docs/adr/0051-anteprima-del-frame.md |
| TARGET_BACKGROUND | `0.25` | P docs/adr/0051-anteprima-del-frame.md |
| LONG_SIDE_PX | `1200` | P docs/adr/0051-anteprima-del-frame.md |
| TILE_PX | `(600, 400)` | P docs/adr/0051-anteprima-del-frame.md |
| QUALITY | `80` | P docs/adr/0051-anteprima-del-frame.md |
| SAMPLE_STEP | `4` | T |
| IDENTITY | `0.5` | T |

### pipeline/psf_fit.py

| simbolo | valore | fonte |
|---|---|---|
| BETA | `4.0` | C ImageAnalysis par. 2.1.6: default PSF type Moffat beta 4; software-ok |
| MEDIAN_DROP | `0.01` | C ImageAnalysis par. 2.1.6; PJSR PSF, Adaptive sampling region; software-ok |
| MAX_FITS | `8000` | C ImageAnalysis Maximum PSF fits default, brightest first; software-ok |
| MAX_FLUX_FITS | `24576` | C ImageCalibration maxStars default, read in PJSR; software-ok |
| MAX_HALF_PX | `64` | T |
| WINSOR | `0.1` | C ImageAnalysis par. 2.1.6: residual a 10% Winsorized mean; software-ok |
| EVALUATIONS_PER_PARAMETER | `50` | T |
| LM_TOLERANCE | `1e-8` | C scipy least_squares default ftol, xtol, gtol |
| CONVERGED | `(1, 2, 3, 4)` | C MINPACK lmder info: 1-4 converged, 5 out of evaluations |
| POOL_STARS | `500` | T |
| CHUNKS_PER_CORE | `4` | T |
| _HALF | `2 ** (1 / BETA) - 1` | D Moffat 1969: half maximum where (1 + q)^-beta = 1/2 |

### pipeline/psf_flux.py

| simbolo | valore | fonte |
|---|---|---|
| TENTH | `0.1` | C PixInsight ImageWeighting par. 2.2: the PSF over a tenth of its peak; software-ok |
| TENTH_RADIUS | `math.sqrt(2 * math.log(1 / TENTH))` | D Gaussian: exp(-r^2 / 2) = TENTH |
| MIN_AXIS_PX | `0.5` | D a pixel's own half-width |
| SUBPIX | `5` | C sep docs: sum_ellipse default subpixel sampling |
| LOCAL_SKY_PX | `24` | C SExtractor BACKPHOTO_THICK default 24 |
| RING_OUTER | `1.5` | T |

### pipeline/recognise.py

| simbolo | valore | fonte |
|---|---|---|
| SAMPLE_FILES | `5` | P ADR 0017 |

### pipeline/scan.py

| simbolo | valore | fonte |
|---|---|---|
| BATCH | `100` | T |
| UNKNOWN_KEPT | `100` | P ADR 0038 |
| UNKNOWN_TRACKED | `10_000` | T |
| MIN_AGE_S | `30` | T |

### pipeline/scan_history.py

| simbolo | valore | fonte |
|---|---|---|
| UNREAD_SHOWN | `5` | T |

### pipeline/scanner.py

| simbolo | valore | fonte |
|---|---|---|
| MAX_HEADER_BLOCKS | `100` | T |

### pipeline/setup_gusts.py

| simbolo | valore | fonte |
|---|---|---|
| _HALF_HOUR | `timedelta(minutes=30)` | T |

### pipeline/setup_rules.py

| simbolo | valore | fonte |
|---|---|---|
| ELONGATED_ECCENTRICITY | `0.6` | U ADR 0039: b/a 0.8, forum usage; sqrt(1 - 0.8^2) = 0.6 |
| UNUSABLE_SHARE | `3.0` | P ADR 0039 |
| LOW_SIGNAL_SHARE | `0.5` | C DSPX manual, pre-processing.html 9.2.4 Clouds; software-ok |
| GROUP_SHARE | `1 / 3` | C DSPX manual, pre-processing.html 9.2.4, after the table; software-ok |
| FOCUS_WORSE_SHARE | `0.05` | C N.I.N.A. AutofocusAfterHFRIncreaseTrigger.cs, Amount Default = 5 |
| FOCUS_BEST_PERCENTILE | `0.10` | P ADR 0022: the 10th percentile of the night and filter |
| JUDGEABLE_FLOOR_ARCSEC | `3.0` | P ADR 0022: F over 3" is "not judgeable on this setup" |

### pipeline/shape.py

| simbolo | valore | fonte |
|---|---|---|
| WINDOW_FWHM | `2.0` | T |
| WINDOW_MIN_PX | `3.0` | T |
| DOUGHNUT_SIGMA | `3.0` | C Starck and Murtagh 1998: significance at 3 sigma, as noise.py |
| FIT_SHARE | `0.5` | D the median's breakdown point, one half (Hampel 1971) |
| UNMEASURABLE_ECCENTRICITY | `0.99` | P ADR 0022: eccentricity from 0.99, shape not measurable |
| DIRECTION_ECCENTRICITY | `0.4` | P ADR 0022: direction only from eccentricity 0.4 |
| DIRECTION_ALPHA | `0.05` | C Zar, Biostatistical Analysis, 27.1: Rayleigh test, alpha 0.05 |
| SIGMA_TO_FWHM | `2.3548` | D Gaussian profile: FWHM = 2 sqrt(2 ln 2) sigma |
| MIN_STARS | `5` | D order statistics, distribution-free |

### pipeline/site_sky.py

| simbolo | valore | fonte |
|---|---|---|
| SKY_LOW_DEG | `30.0` | C AAVSO, IRAF: airmass 2, 30 degrees |
| MOON_BELOW_DEG | `-5.0` | C Bara et al. 2021, arXiv 2104.10616 |
| WINDOW_MONTHS | `12` | D ADR 0039 |
| MIN_MONTHS | `4` | D ADR 0039: "6 months" skews up to 0.13 mag |
| MAX_HOLE_MONTHS | `3` | D ADR 0039 |
| YEAR_DAYS | `365.25` | C Shah et al. 2025, arXiv 2507.11343 App. F |

### pipeline/sky.py

| simbolo | valore | fonte |
|---|---|---|
| _J2000_PRECESSION | `erfa.bp06(2451545.0, 0.0)[1]` | C IAU 2006 precession at J2000.0 TT |

### pipeline/sky_measure.py

| simbolo | valore | fonte |
|---|---|---|
| AXIS_SPLIT_DEG | `45.0` | T |

### pipeline/solve.py

| simbolo | valore | fonte |
|---|---|---|
| PASSES | `2` | P ADR 0036, D5 |
| SCALE_TOLERANCE | `0.05` | C ASTAP manual, "preferably 5% accuracy" |

### pipeline/sqm.py

| simbolo | valore | fonte |
|---|---|---|
| ANNULUS_RADIUS | `14` | C ASTAP unit_sqm.pas calculate_sqm: annulus_radius:=14 |
| SIGNAL_SIGMA | `3.0` | C ASTAP HFD: val>3.0*sd_bg is signal |
| STAR_FLOOR_SIGMA | `12.0` | C ASTAP HFD: sumval<=12*sd_bg, no star |
| BOXED_SHARE | `2 / 9` | C ASTAP HFD: 2 of the 9 pixels of the box lit |
| DROP_OFF | `0.1` | C ASTAP HFD: distance_histogram<=0.1*distance_top_value |
| DISK_SHARE | `0.35` | C ASTAP HFD: illuminated_pixels<0.35*sqr(r+r-2), not a disk |
| (MIN_HFD, MAX_HFD) | `0.8, 15.0` | C ASTAP plot_and_measure_stars: hfd1<15 and hfd1>=0.8 |
| MIN_SNR | `30.0` | C ASTAP plot_and_measure_stars: snr>30, "found emperical" |
| STARS_PER_PIXEL | `730 / (2328 * 1760)` | C ASTAP plot_and_measure_stars |
| OUTSIDE_PX | `50` | C ASTAP plot_star: x>-50 and x<=width+50, counted toward the quota |
| SATURATION_MARGIN | `1001.0` | C ASTAP plot_star: pixel<data_max-1000, data_max=datamax_org-1 |
| OUTLIER_SIGMA | `1.5` | C ASTAP get_best_mean: noise<1.50*sd |
| FLUX_BIAS_MAG | `21.0` | C ASTAP plot_and_measure_stars: 21 {bias} |
| (EDGE_WIDTH, EDGE_HEIGHT) | `0.042, 0.015` | C ASTAP get_hist: unused sensor areas up to 4.2%, 1.5% |
| HISTOGRAM_TOP | `65000` | C ASTAP get_hist: col<65000, bright stars out |
| MEAN_OVER_MODE | `1.5` | C ASTAP get_background: his_mean>1.5*backgr, use the mean |
| SIXTEEN_BIT | `65535.0` | T |
| WIDE_RANGE | `1.5` | C ASTAP load_fits: measured_max<=1.5 or >65535*1.5, rescaled |
| EXTINCTION_MAG | `0.2811` | C ASTAP unit_hjd.pas atmospheric_absorption |
| ZENITH_EXTINCTION_MAG | `0.28` | C ASTAP unit_sqm.pas: correction at zenith defined as zero |

### pipeline/star_catalogue.py

| simbolo | valore | fonte |
|---|---|---|
| RING_CELLS | `RING_CELLS = (1, 3, 9, 15, 21, 27, 33, 38, 43, 48, 52, 56, 60, 63, ...` | C ASTAP unit_star_database.pas area_and_boundaries1476 |
| RING_CELLS | `69, 68, 67, 65, 63, 60, 56, 52, 48, 43, 38, 33, 27, 21, 15, 9, 3, 1)` | C ASTAP unit_star_database.pas area_and_boundaries1476 |
| RING_DEG | `90 / 17.5` | C ASTAP unit_star_database.pas dec_boundaries1476 |
| DEC_EDGES | `(-90.0, *(-90 + RING_DEG / 2 + RING_DEG * k for k in range(35)), 90.0)` | C ASTAP unit_star_database.pas dec_boundaries1476 |
| HEADER_BYTES | `110` | C ASTAP astap.htm Appendix 3: 110 byte header, record size in the last |
| RA_STEP | `360.0 / (2**24 - 1)` | C ASTAP readdatabase1476: 3 byte RA |
| DEC_STEP | `90.0 / (128 * 2**16 - 1)` | C ASTAP readdatabase1476: 3 byte two's complement Dec |
| MAGNITUDE_RECORD | `0xFFFFFF` | C ASTAP readdatabase1476: RA all ones marks a header record |
| MAX_FIELD_DEG | `5.142857` | C ASTAP find_areas |
| MIN_SHARE | `0.01` | C ASTAP find_areas: too small, ignore |

### pipeline/stars.py

| simbolo | valore | fonte |
|---|---|---|
| THRESHOLD_SIGMA | `5.0` | C Siril find_star default: 5 sigma over sky, software-ok |
| SATURATED_SHARE | `0.9` | P ADR 0022: peak under 90% of saturation |
| MIN_AXIS_RATIO | `0.5` | C Siril find_star default roundness, software-ok |
| ROOM_FWHM | `3.0` | P plan 25.1: away from the edge and from neighbours more than 3 FWHM |
| APERTURE_FWHM | `3.0` | D Moffat 1969, enclosed flux 1-(1+r^2/a^2)^(1-b) |
| RADII | `96` | T |
| SUBPIX | `5` | C sep docs: sum_circle default subpixel sampling |
| GRID | `3` | P ADR 0022 |
| PER_CELL | `60` | P ADR 0022 |

### pipeline/timeouts.py

| simbolo | valore | fonte |
|---|---|---|
| LEVEL | `0.999` | D ADR 0039, one success in a thousand cut |
| MIN_SOLVED | `20` | D ADR 0039 |
| FLOOR_S | `30` | D ADR 0039 |
| RECENT | `500` | T |

### pipeline/trails.py

| simbolo | valore | fonte |
|---|---|---|
| BINNED_SIDE | `1500` | C ImageAnalysis par. 2.1.3: about 1500 px on the largest side; software-ok |
| TILE_PX | `32` | C ImageAnalysis par. 2.1.3: tile medians of 32 x 32 binned px; software-ok |
| INVALID_REACH | `3` | C ImageAnalysis par. 2.1.3: and those within three binned px; software-ok |
| FLAG_SIGMA | `2.0` | C ImageAnalysis par. 2.1.3: two standard deviations over; software-ok |
| BRIGHT_SHARE | `0.02` | C ImageAnalysis par. 2.1.3; software-ok |
| BRIGHT_SCALE | `3.0` | C ImageAnalysis par. 2.1.3; software-ok |
| ANGLE_STEP_DEG | `0.25` | C ImageAnalysis par. 2.1.3: Hough in steps of 0.25 degrees; software-ok |
| STRADDLE_PX | `0.5` | D the two pixel centres within one px of a line lie half a px each side |
| RUN_SIDE_SHARE | `0.25` | C ImageAnalysis par. 2.1.3: a quarter of the smallest side; software-ok |
| FLAGGED_SHARE | `0.35` | C ImageAnalysis par. 2.1.3: at least 35% of the samples; software-ok |
| RUN_WINDOW | `25` | T |
| SHOULDERS | `(2, 3)` | C ImageAnalysis par. 2.1.3: two and three binned px away; software-ok |
| SIDES | `(4, 6)` | T |
| MAX_TRAILS | `16` | C ImageAnalysis par. 2.1.3: up to 16 trails per frame; software-ok |
| MAX_CANDIDATES | `100` | T |
| REMOVED_PX | `2` | T |
| FINE_ANGLE_DEG | `0.05` | T |
| FINE_SHIFT_PX | `0.1` | T |
| EXAMINED_REACH | `(1.0, 3)` | T |
| CHORD_SHAPES | `4` | T |
| _EIGHT | `np.ones((3, 3), dtype=np.int8)` | D 8-connected: diagonal pixels touch |

### pipeline/transparency.py

| simbolo | valore | fonte |
|---|---|---|
| WIDTH | `50` | C ImageAnalysis par. 2.1.7; software-ok |
| SATURATED_SHARE | `0.75` | C ImageAnalysis par. 2.1.7; software-ok |
| MAX_SATURATED | `0.4` | C ImageAnalysis par. 2.1.7; software-ok |
| MIN_FIT_FRAMES | `5` | C ImageAnalysis par. 2.1.7: five frames with air masses; software-ok |
| MIN_SPAN | `0.05` | C ImageAnalysis par. 2.1.7: air masses closer, only the constant; software-ok |
| MAG | `2.5` | D Pogson 1856: 5 magnitudes a factor 100 |

### pipeline/values.py

| simbolo | valore | fonte |
|---|---|---|
| (SQLITE_MIN, SQLITE_MAX) | `-(2**63), 2**63 - 1` | C SQLite: 64-bit signed integers |
| COLDEST_C | `-273.15` | C NIST SP 811 4.2.1.1: T0 = 273.15 K |

### pipeline/walk.py

| simbolo | valore | fonte |
|---|---|---|
| FILE_ATTRIBUTE_RECALL_ON_OPEN | `0x00040000` | C Microsoft File Attribute Constants |
| FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS | `0x00400000` | C Microsoft File Attribute Constants |
| SF_DATALESS | `0x40000000` | C Apple TN3150; xnu sys/stat.h |
| LONG_PATH_THRESHOLD | `240` | T |

### place.py

| simbolo | valore | fonte |
|---|---|---|
| _KM_PER_DEGREE | `111.2` | C IUGG mean radius R1 6371.0088 km: 2*pi*R1/360 = 111.195 |
| search(limit=) | `5` | T |

### research/binaries.py

| simbolo | valore | fonte |
|---|---|---|
| LEAST_STARS | `1000` | T |

### research/by_measure.py

| simbolo | valore | fonte |
|---|---|---|
| SHOWN | `1.6` | T |

### research/campaigns.py

| simbolo | valore | fonte |
|---|---|---|
| LEAST_STARS | `80` | T |

### research/circulars.py

| simbolo | valore | fonte |
|---|---|---|
| (EVERY, RETRY) | `timedelta(hours=6), timedelta(hours=1)` | T |
| LEAST_ROWS | `100 // 5` | T |

### research/designations.py

| simbolo | valore | fonte |
|---|---|---|
| _TILDE_FROM | `620_000` | C the same |

### research/elements.py

| simbolo | valore | fonte |
|---|---|---|
| (KNOWN, UNKNOWN) | `timedelta(days=7), timedelta(days=1)` | T |
| ALBEDOS | `(0.25, 0.05)` | C JPL CNEOS, Asteroid Size Estimator |
| _SIZE_KM | `1329` | C Harris & Harris 1997: D = 1329 / sqrt(p) 10^(-H/5), km |

### research/exoplanets.py

| simbolo | valore | fonte |
|---|---|---|
| EVERY_DAYS | `7` | T |
| LEAST_PLANETS | `300` | T |
| SHALLOWEST_MMAG | `3.0` | T |
| LARGEST_IN | `40.0` | T |
| _TELESCOPE | `(0.86, 0.098, -0.889, -0.383)` | P 25/12: on the half not fitted, nine in ten within 0.77 and 1.52 times its number |
| _SMALLEST_IN | `5.0` | C ExoClock, planets_json: no planet asks for less |
| _DAY_H | `24` | C ISO 8601: a day is 24 hours |
| _MMAG | `1000` | C SI: milli |

### research/moving.py

| simbolo | valore | fonte |
|---|---|---|
| FAINTEST | `21.0` | C MPC NEA Observation Planning Aid: the form's own faint limit |
| ZENITH_MOST_DEG | `70` | C MPC, NEOCP query form: `oalt` 20, the lowest altitude it proposes |
| (MOST_TO_CONFIRM, MOST_NEOS, MOST_COMETS) | `10, 30, 20` | T |
| HOURS | `8 * 24` | D piano-della-notte.md: the strip's seven nights, whole |
| (EVERY_H, RETRY_H) | `6, 1` | T |
| _CONFIRM_FORM | `"oalt": str(90 - ZENITH_MOST_DEG), "W": "j",` | C MPC, the three query forms, as a browser sends them; motions in "/min |
| _WHOLE_SKY | `minor.Cone(0.0, 0.0, 180.0)` | T |

### research/mpc_pages.py

| simbolo | valore | fonte |
|---|---|---|
| _SHORTEST | `3` | D notte-col-plugin.md: the block's name has at least three characters |

### research/newcomers.py

| simbolo | valore | fonte |
|---|---|---|
| _REMEMBERED | `timedelta(days=60)` | T |

### research/objects.py

| simbolo | valore | fonte |
|---|---|---|
| MEASURES_MOST | `5000` | T |
| SCALE_LEAST | `0.2` | T |

### research/others.py

| simbolo | valore | fonte |
|---|---|---|
| WINDOW | `timedelta(days=2)` | T |
| (STATIONS_LEAST, MEASURES_LEAST) | `2, 3` | T |
| (ROUND_MOST, QUESTIONS_MOST) | `residuals.ROUND_MOST // 4, 4` | T |
| APART | `timedelta(hours=6)` | T |
| (OF_EACH, STATIONS_MOST) | `3, 12` | T |
| (MINE_MOST, OTHERS_MOST) | `60, residuals.AT_A_TIME - 60` | T |
| (WEEKLY, SETTLED) | `timedelta(days=7), residuals.SETTLED` | T |
| PLACES_EVERY | `timedelta(days=30)` | T |
| _TIMEOUT_S | `60` | P 26/12: 9 s for Eros |
| _UNKNOWN | `500` | P 26/12: a name made up |

### research/overview.py

| simbolo | valore | fonte |
|---|---|---|
| (NEWS_MOST, NIGHTS_MOST) | `12, 10` | T |

### research/published.py

| simbolo | valore | fonte |
|---|---|---|
| AT_A_TIME | `2000` | T |
| _NAME_MOST | `60` | C MPC OpticalObs: columns 1-12 may be blank |
| SENT_WITHIN | `timedelta(days=7)` | T |

### research/ranking.py

| simbolo | valore | fonte |
|---|---|---|
| FIRST_YEAR | `1993` | C MPEC Watch: its first page |
| BACK_OFF | `timedelta(hours=6)` | T |
| SETTLED | `timedelta(days=7)` | T |
| LEAST_ROWS | `1000` | T |
| (FIRST_SHOWN, AROUND) | `2, 1` | P ricerca-registro.md, the board's |
| _fetch | `partial(net.fetch, timeout_s=60)` | T |

### research/register.py

| simbolo | valore | fonte |
|---|---|---|
| SAME | `timedelta(seconds=0.5)` | C MPC OpticalObs: 0.00001 days, half of it either way |
| SAME_DEG | `1 / 3600` | C MPC OpticalObs: 0.01 s of time is 0.15 arcsec; an arcsecond holds it |
| A_NIGHT | `timedelta(hours=12)` | C MPC OpticalObs: one name an object in the same message |
| _LOOKED | `200` | T |

### research/report_issue.py

| simbolo | valore | fonte |
|---|---|---|
| STARS_MOST | `6` | P ricerca-registro.md, "Il report" |
| WORDS_MOST | `2000` | T |
| NAME_MOST | `100` | T |

### research/report_pages.py

| simbolo | valore | fonte |
|---|---|---|
| STARS_PROPOSED | `4` | P ricerca-registro.md, "Il report" |
| CALENDARS_MOST | `3` | T |
| MONTHS_MOST | `24` | T |
| NIGHTS_MOST | `62` | T |
| LEVELS | `4` | T |
| _DAYS | `7` | U |

### research/report_template.py

| simbolo | valore | fonte |
|---|---|---|
| LOGO_BYTES | `5_000_000` | T |
| LOGO_MOST | `LOGO_BYTES * 4 // 3 + 4` | C RFC 4648, 4 |
| LOGO_SIDES | `(900, 300)` | C 300 dots an inch for print: 7.6 by 2.5 cm |
| TITLE_MOST | `120` | T |

### research/reports.py

| simbolo | valore | fonte |
|---|---|---|
| _YEARS | `range(1800, 2100)` | C MPC PackedDes: the centuries packed |
| _WIDE80 | `80` | C MPC OpticalObs: columns 78-80 |
| _COLUMNS | `15` | C the same: STARID to NOTES |
| _HEADING_MOST | `1000` | C ADES: all its columns together are under it |
| _JD | `(2_400_000.5, 2_500_000.0)` | C MJD 0 and MJD 99 999.5 |

### research/residuals.py

| simbolo | valore | fonte |
|---|---|---|
| AT_A_TIME | `200` | T |
| ROUND_MOST | `40` | C JPL Fair Use: one at a time, only those necessary |
| BACK_OFF | `timedelta(hours=6)` | C JPL Fair Use: back off |
| (YOUNG, SETTLED) | `timedelta(days=30), timedelta(days=90)` | T |
| FEWEST | `3` | T |
| CLOCK_OFF_S | `0.5` | T |
| CLOCK_SIGMAS | `2` | C 95 in a hundred, of a normal scatter |
| (GOOD_TO, FAIR_TO) | `0.5, 1.0` | T |

### research/statistics.py

| simbolo | valore | fonte |
|---|---|---|
| (BANDS_MOST, BAND_FEWEST) | `4, 8` | T |
| NIGHTS_MOST | `6` | T |
| SIGMAS | `2` | C 95 in a hundred, of a normal scatter |
| _VALUE | `Factor.SPEED: lambda _, x: x.speed * 60,` | U 60 minutes an hour |

### research/supernovae.py

| simbolo | valore | fonte |
|---|---|---|
| LEAST_ROWS | `100` | T |
| _OLD_YEARS | `2` | T |

### research/variables.py

| simbolo | valore | fonte |
|---|---|---|
| FAINTEST_MAX | `11.0` | T |
| FAST_FAINTEST_MAX | `13.0` | T |
| LEAST_CHANGE | `0.3` | D six times the error a frame may have: the maximum stands out |
| LEAST_STARS | `1000` | T |
| _DR3_EPOCH_JD | `2455197.5` | C the same table |
| SAME_ARCSEC | `8.0` | T |
| DENIED_SIGMAS | `3` | C three standard deviations |
| _TIMEOUT_S | `60` | P 25/12: 14 to 19 s from the mirror |

### robust.py

| simbolo | valore | fonte |
|---|---|---|
| QN_CONSTANT | `2.21914` | C Rousseeuw & Croux, JASA 88:1273, 1993, p. 1277 after (3.7) |
| SMALL_SAMPLE | `0.399356, 0.99365, 0.51321, 0.84401, 0.61220,` | C robustbase 0.99-7 R/qnsn.R, Maechler's simulation, Nsim 2^27 |
| SMALL_SAMPLE | `0.85877, 0.66993, 0.87344, 0.72014, 0.88906, 0.75743,` | C robustbase 0.99-7 R/qnsn.R, Maechler's simulation, Nsim 2^27 |
| ODD_TERMS | `(1.60188, -2.1284, -5.172)` | C robustbase 0.99-7 R/qnsn.R, Qn.finite.c |
| EVEN_TERMS | `(3.67561, 1.9654, 6.987, -77.0)` | C robustbase 0.99-7 R/qnsn.R, Qn.finite.c |
| RELATIVE_QN | `2.5` | D Leys et al. 2013, J. Exp. Soc. Psychol. 49:764; ADR 0039 with Qn |
| MIN_VALUES | `10` | P ADR 0032: at least 10 frames, under that the relative bound is silent |
| WINDOW_PER_VALUE | `8` | T |
| BIWEIGHT_C | `6.0` | C PixInsight ImageAnalysis par. 2.2, Robust Statistics; software-ok |
| BIWEIGHT_ITERATIONS | `20` | C PixInsight ImageAnalysis par. 2.2, Robust Statistics; software-ok |
| BIWEIGHT_TOLERANCE | `1e-10` | C PixInsight ImageAnalysis par. 2.2, eq. 110; software-ok |
| BIWEIGHT_FIT_C | `4.685` | C Holland & Welsch 1977, Commun. Stat. A6:813, Tukey's biweight |
| BIWEIGHT_FIT_ITERATIONS | `50` | T |
| EXACT_FIT | `1e-12` | T |
| SN_OUTER | `20001` | M plan 26.51: three R* sets of 13 M, his Stat.Sn |
| SN_HALVINGS | `60` | T |
| CHAUVENET_EXPECTED | `0.5` | C Maples et al. 2018, ApJS 238:2, par. 2-4; C Maples et al. 2018, eq. 1: Chauvenet's criterion |
| DEVIATION_PERCENTILE | `0.683` | C Maples et al. 2018, par. 2.2: technique 1 |
| MEDIAN_CORRECTION | `(1.7198, 1.022)` | C Maples et al. 2018, Table 3, N > 100 |
| MEAN_CORRECTION | `(0.7240, 0.773)` | C Maples et al. 2018, Table 3, N > 100 |
| CHAUVENET_MIN | `3` | C Maples et al. 2018, par. 2: at least two distinct values stay |

### selection/disk.py

| simbolo | valore | fonte |
|---|---|---|
| _WINDOWS | `_WINDOWS = {5: Failure.READ_ONLY, 17: Failure.OTHER_DISK, 19: Failu...` | C Microsoft winerror.h |
| _WINDOWS | `32: Failure.IN_USE, 33: Failure.IN_USE}` | C Microsoft winerror.h |

### selection/formula.py

| simbolo | valore | fonte |
|---|---|---|
| MAX_DEPTH | `50` | T |

### selection/rules.py

| simbolo | valore | fonte |
|---|---|---|
| RELATIVE_START | `2.5` | D Leys et al. 2013, J. Exp. Soc. Psychol. 49:764; ADR 0039 with Qn |
| MOON_SEPARATION_START | `30.0` | D DECISIONI v63 2.1: Distanza dalla Luna < 30 gradi |

### selection/shots.py

| simbolo | valore | fonte |
|---|---|---|
| PERCENT | `100.0` | U |

### selection/trash.py

| simbolo | valore | fonte |
|---|---|---|
| DRIVE_FIXED | `3` | C Microsoft fileapi.h GetDriveTypeW |
| MNT_LOCAL | `0x1000` | C Apple sys/mount.h MNT_LOCAL |
| _StatFs._fields_ | `("f_ffree", ctypes.c_uint64), ("f_fsid", ctypes.c_int32 * 2),` | C Apple sys/mount.h: struct statfs with 64-bit inodes |
| _StatFs._fields_ | `("f_fstypename", ctypes.c_char * 16), ("f_mntonname", ctypes.c_char...` | C Apple sys/mount.h: struct statfs with 64-bit inodes |
| _StatFs._fields_ | `("f_mntfromname", ctypes.c_char * 1024), ("f_flags_ext", ctypes.c_u...` | C Apple sys/mount.h: struct statfs with 64-bit inodes |
| _StatFs._fields_ | `("f_reserved", ctypes.c_uint32 * 7)]` | C Apple sys/mount.h: struct statfs with 64-bit inodes |

### sky_maps.py

| simbolo | valore | fonte |
|---|---|---|
| CEILING_BYTES | `2 * 1024**3` | T |
| _ROOM | `0.9` | T |
| SILENCE_S | `15` | T |
| KEPT_S | `30 * 86400` | T |
| Source.dec_min | `-90.0` | T |
| Source.dec_max | `90.0` | T |
| _NSNS_SOUTH | `-16.0` | M CDS MocServer, four right ascensions |
| _DUST | `Look(0.0, 6000.0, "log")` | M twelve fields: 2 is the darkest 1% near M 81, 2545 the brightest 1% in Cygnus |
| SOURCES | `SkyMap.DSS2: Source("DSS/DSSColor", 9, "jpeg", "Digitized Sky Surve...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `"Pan-STARRS/DR1/color-i-r-g", 11, "jpeg", "Pan-STARRS \u00b7 PS1 Sc...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `SkyMap.HA: Source("simg.de/simg.de_P_NSNS_DR0_2_halpha8", 6, "png",...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `SkyMap.OIII: Source("simg.de/simg.de_P_NSNS_DR0_2_oiii8", 6, "png",...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `SkyMap.SII: Source("simg.de/simg.de_P_NSNS_DR0_2_sii8", 6, "png", _...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `SkyMap.OHS: Source("simg.de/simg.de_P_NSNS_DR0_2_ohs8", 6, "png", _...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `"SHASSA-H3", 4, "jpeg", "SHASSA \u00b7 Swarthmore College", dec_max...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| SOURCES | `"WSSA", 7, "fits", "WISE 12 \u00b5m \u00b7 Meisner & Finkbeiner 201...` | C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright |
| _PER_FOLDER | `10_000` | C IVOA HiPS 1.0, 4.1: NorderK/DirD/NpixN, D = (N / 10000) * 10000 |

### solar_activity.py

| simbolo | valore | fonte |
|---|---|---|
| (EVERY, RETRY) | `timedelta(hours=1), timedelta(minutes=30)` | T |
| _DAYS_KEPT | `4` | T |

### spine/body_frame.py

| simbolo | valore | fonte |
|---|---|---|
| WAVELENGTH_NM | `PlanetaryFilter.NONE: 400, PlanetaryFilter.L: 550, PlanetaryFilter....` | P docs/domini/planner.md, tavola v139 PlannerSolare2: 400 nm without a filter |
| WAVELENGTH_NM | `PlanetaryFilter.G: 530, PlanetaryFilter.B: 450, PlanetaryFilter.IR6...` | P docs/domini/planner.md, tavola v139 PlannerSolare2: 400 nm without a filter |
| WAVELENGTH_NM | `PlanetaryFilter.CH4: 889, PlanetaryFilter.HA: 656, PlanetaryFilter....` | P docs/domini/planner.md, tavola v139 PlannerSolare2: 400 nm without a filter |
| WAVELENGTH_NM | `PlanetaryFilter.CAK: 393,` | P docs/domini/planner.md, tavola v139 PlannerSolare2: 400 nm without a filter |
| _RINGS_KM | `136775` | C NASA Saturnian Rings Fact Sheet |
| _PANELS_MOST | `1000` | T |
| _SIDE_POINTS | `720` | T |
| _SAME_DIGITS | `9` | T |

### spine/body_sky.py

| simbolo | valore | fonte |
|---|---|---|
| _STEP_MIN | `5` | T |
| _CURVE_EVERY | `3` | T |
| DAYS | `5` | P docs/domini/sistema-solare.md |
| _LOOK_AHEAD | `dt.timedelta(hours=24)` | P docs/domini/sistema-solare.md |

### spine/catalog_sky.py

| simbolo | valore | fonte |
|---|---|---|
| VERSION | `4` | T |
| STEP_DEG | `5` | P docs/domini/planner.md, "Trova": altitude from 0 to 80 in steps of 5 |
| TOP_DEG | `80` | P docs/domini/planner.md, "Trova" |
| SECTORS | `8` | P docs/domini/planner.md, "Trova": eight sectors of 45 degrees from north |
| SECTOR_DEG | `360 / SECTORS` | P docs/domini/planner.md, "Trova" |

### spine/download_times.py

| simbolo | valore | fonte |
|---|---|---|
| NIGHTS | `10` | T |

### spine/gear_usage.py

| simbolo | valore | fonte |
|---|---|---|
| BAR_FLOOR_PCT | `3.0` | T |

### spine/guide_limit.py

| simbolo | valore | fonte |
|---|---|---|
| LOSS_PCT | `30` | P docs/domini/notte-col-plugin.md par. 6: each setup can change it |
| MIN_POINTS | `30` | M docs/domini/notte-col-plugin.md par. 6: 711 frames replayed |
| FWHM_PER_RMS | `2 * math.sqrt(math.log(2))` | C en.wikipedia.org/wiki/Full_width_at_half_maximum |
| (_LOWEST, _OVER_USUAL) | `0.8, 1.5` | D the plugin's docs/ACCORDO.md, "limite_guida" |
| _HIGHEST | `3.0` | D the plugin's docs/ACCORDO.md, "limite_guida" |
| _NIGHTS | `10` | D the plugin's research "perdita accettata", par. 2 |
| _FEWEST_NIGHTS | `3` | D the plugin's research "perdita accettata", par. 2 |
| _FEWEST_FRAMES | `5` | D the plugin's docs/ASTROLOG-IN-ATTESA.md par. 1 |
| _SHORTEST_S | `60` | D the plugin's research "perdita accettata", par. 2 |

### spine/identify.py

| simbolo | valore | fonte |
|---|---|---|
| CANDIDATES_LIMIT | `6` | P docs/domini/spina-identify.md |

### spine/identify_bodies.py

| simbolo | valore | fonte |
|---|---|---|
| POINTED_SIDE_FRACTION | `0.25` | P ADR 0026; T |
| POINTED_CAP_DEG | `0.25` | T |
| FAINTEST_TARGET | `Kind.ASTEROID: 12.0,` | T |
| FAINTEST_TARGET | `Kind.COMET: 14.0,` | U BAA Comet Section, Comet Prospects for 2024: "comets brighter than magnitude 14" |

### spine/identify_decide.py

| simbolo | valore | fonte |
|---|---|---|
| _RANK | `IdentityConfidence.LOW: 2,` | P docs/domini/spina-identify.md |

### spine/identify_geometry.py

| simbolo | valore | fonte |
|---|---|---|
| MIN_SEARCH_RADIUS_DEG | `3.0` | P docs/domini/spina-identify.md |

### spine/identify_score.py

| simbolo | valore | fonte |
|---|---|---|
| W_MAGNITUDE | `1.4` | M ADR 0038: archive, held out by object |
| W_SIZE | `0.6` | M ADR 0038: archive, held out by object |
| W_CENTERING | `1.2` | M ADR 0038: archive, held out by object |
| SEP_FLOOR_DEG | `0.05` | M ADR 0038: archive, held out by object |
| SCALE_CAP_DEG | `3.0` | M ADR 0038: archive, held out by object |
| CATALOG_PRIORITY | `"M": 1.0, "C": 0.9, "NGC": 0.7, "IC": 0.55,` | M ADR 0038: archive, held out by object |
| CATALOG_PRIORITY | `"Sh2": 0.4, "LBN": 0.3, "LDN": 0.3, "vdB": 0.3, "Ced": 0.3,` | M ADR 0038: archive, held out by object |
| CATALOG_PRIORITY | `"B": 0.3, "Abell": 0.3, "RCW": 0.3,` | M ADR 0038: archive, held out by object |
| CATALOG_PRIORITY | `"Arp": 0.3, "HCG": 0.3, "Mel": 0.3, "Cl": 0.3, "WR": 0.3, "PK": 0.3,` | M ADR 0038: archive, held out by object |
| CATALOG_PRIORITY | `**dict.fromkeys(designation.LESSER_CODES, 0.3),` | M ADR 0038: archive, held out by object |
| CATALOG_PRIORITY_DEFAULT | `0.2` | M ADR 0038: archive, held out by object |
| AMBIGUOUS_SCORE_RATIO | `0.6` | M ADR 0038: archive, held out by object |
| NESTED_SCORE_RATIO | `0.9` | M ADR 0038: archive, silent disagreements 37 to 15 |
| AMBIGUOUS_SEPARATION_DEG | `0.4` | M ADR 0038: archive, held out by object |

### spine/live_picture.py

| simbolo | valore | fonte |
|---|---|---|
| MAX_BYTES | `2 * 1024 * 1024` | D ACCORDO, 26/12: under 2 MB, long side 1280 px |

### spine/live_status.py

| simbolo | valore | fonte |
|---|---|---|
| MISSED | `3` | D ACCORDO, 26/12, and the board v92.3 |

### spine/moon_calendar.py

| simbolo | valore | fonte |
|---|---|---|
| VERSION | `2` | T |

### spine/moon_terminator.py

| simbolo | valore | fonte |
|---|---|---|
| HIGHEST_SUN_DEG | `10.0` | T |
| _LOWEST_EARTH_DEG | `15.0` | T |
| MOST | `{ReliefKind.CRATER: 9, ReliefKind.MOUNTAIN: 4}` | T |

### spine/mosaic_geometry.py

| simbolo | valore | fonte |
|---|---|---|
| SAME_POINTING_FRACTION | `0.25` | M ADR 0038: declared panels 54/54 |

### spine/mosaic_weight.py

| simbolo | valore | fonte |
|---|---|---|
| MIN_SHARE | `0.25` | P docs/domini/mosaico.md |

### spine/night_answer.py

| simbolo | valore | fonte |
|---|---|---|
| PEAK_PCT | `45` | M |
| TRIALS | `4` | U AstroLog plugin, "Calculate exposure time" |
| SOLVE_S | `15` | T |
| USUAL_S | `{"slew_s": 180, "focus_s": 300, "download_s": 5}` | D trial_plan.py: over real nights |
| RECENTRE_AFTER | `dt.timedelta(hours=2)` | D the plugin's ADR-002, choice 3 |
| (_DRIFT_SHARE, _DRIFT_ARCMIN) | `0.05, (1, 10)` | T; D ACCORDO R3 |

### spine/night_clock.py

| simbolo | valore | fonte |
|---|---|---|
| (_FAST_ARCSEC_S, _SHARE_PX) | `0.5, 0.1` | D the plugin's ADR-006: 30 arcsec a minute |
| _MOVING_S | `0.2` | D the plugin's ADR-006 |

### spine/night_compose.py

| simbolo | valore | fonte |
|---|---|---|
| LAST_FRAME_MIN | `2` | D notte-col-plugin.md par. 5: the last block ends 2 min early, last save |
| START_SLOTS | `3` | D tavola v97 368: a block may start where 15 free, usable minutes follow |

### spine/night_detail.py

| simbolo | valore | fonte |
|---|---|---|
| MILLION | `1_000_000` | D tavola v76, Riepilogo:130 |
| WHOLE_MILLIONS | `10_000_000` | D tavola v76, Riepilogo:130 |

### spine/night_flats.py

| simbolo | valore | fonte |
|---|---|---|
| SUN_DEG | `-10.0` | C GOTO, Dyer et al. 2020, arXiv 2003.06317 par. 4.3.4: morning flats once the Sun reaches -10 |
| ALTITUDE_DEG | `80.0` | C pyobs, Husser et al. 2022, arXiv 2203.12642 par. 5.3.2, after Chromey & Hasselbacher 1996 |

### spine/night_moons.py

| simbolo | valore | fonte |
|---|---|---|
| VERSION | `2` | T |

### spine/night_plan.py

| simbolo | valore | fonte |
|---|---|---|
| HAND_MIN | `15` | D tavola v97 389: a block dragged or stretched by hand keeps at least 15 min |
| SNAP_MIN | `8` | D tavola v97 389: an edge within 8 min of a neighbour's change snaps to it |
| ROUND_FRAMES | `range(1, 21)` | D tavola Piano della notte v100: `giri` Math.min(20, nv) |

### spine/night_setup.py

| simbolo | valore | fonte |
|---|---|---|
| _CENTRING_FRAMES | `2` | D notte-col-plugin.md par. 5: 2 frames, the slew itself not counted |

### spine/night_sky.py

| simbolo | valore | fonte |
|---|---|---|
| STEP_MIN | `5` | D tavola v97 Piano della notte: blocks move by 5 min, arrows by 5 |

### spine/night_steps.py

| simbolo | valore | fonte |
|---|---|---|
| (_NIGHTS, _TRIALS) | `10, 1` | T |

### spine/night_view.py

| simbolo | valore | fonte |
|---|---|---|
| PALETTE | `4` | D tavola Piano della notte v100: tema.js `pal`, four tints |
| _WEEK_DAYS | `7` | C ISO 8601: a week is seven days |
| _DROP_MAX_S | `2 * 3600` | D tavola Piano della notte v100: `dsH`, min(120, ore da riprendere) |

### spine/nights.py

| simbolo | valore | fonte |
|---|---|---|
| _SLIVER_PCT | `2` | T |

### spine/nina_computers.py

| simbolo | valore | fonte |
|---|---|---|
| _SHOWN | `4` | D tavola SezioneServizi v99: a key is told by its last four characters |
| _EVERY_S | `60.0` | D ADR 0055 |

### spine/normalize.py

| simbolo | valore | fonte |
|---|---|---|
| _ROUNDS | `2` | P ADR 0016 |

### spine/phones.py

| simbolo | valore | fonte |
|---|---|---|
| _DIGITS | `6` | C NIST SP 800-63B-4 3.1.3.2: a short secret has at least six decimal digits |
| CODE_LASTS_S | `10 * 60` | C NIST SP 800-63B-4 3.1.3.2: at most ten minutes |
| _TRIES | `5` | T |

### spine/planner_create.py

| simbolo | valore | fonte |
|---|---|---|
| GOAL_STEP_S | `1800` | D tavola v84 Planner:922: half hours, 30 min the least per filter |

### spine/planner_frame.py

| simbolo | valore | fonte |
|---|---|---|
| OUTLINE_POINTS | `72` | T |

### spine/planner_search.py

| simbolo | valore | fonte |
|---|---|---|
| NAME_FROM | `3` | D tavola v84 cupola.js:86-98: common names from three characters |
| MISSPELT_FROM | `4` | D old catalogs/lookup.py:363: one letter off from four characters |

### spine/previews.py

| simbolo | valore | fonte |
|---|---|---|
| MAX_BYTES | `40 * 1024 * 1024` | P docs/domini/archivio.md |
| MAX_PIXELS | `60_000_000` | T |
| LONG_SIDE | `1200` | T |
| QUALITY | `85` | T |
| _ORIENTATION | `2: Image.Transpose.FLIP_LEFT_RIGHT,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _ORIENTATION | `3: Image.Transpose.ROTATE_180,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _ORIENTATION | `4: Image.Transpose.FLIP_TOP_BOTTOM,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _ORIENTATION | `5: Image.Transpose.TRANSPOSE,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _ORIENTATION | `6: Image.Transpose.ROTATE_270,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _ORIENTATION | `7: Image.Transpose.TRANSVERSE,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _ORIENTATION | `8: Image.Transpose.ROTATE_90,` | C CIPA DC-008 Exif 2.32, tag 0x0112 Orientation |
| _EXIF_ORIENTATION | `0x0112` | C CIPA DC-008 Exif 2.32: Orientation |

### spine/project_ahead.py

| simbolo | valore | fonte |
|---|---|---|
| VERSION | `3` | T |
| HORIZON_NIGHTS | `366` | P docs/domini/planner.md, "La pagina Progetti": the next night, within a year |

### spine/project_offers.py

| simbolo | valore | fonte |
|---|---|---|
| OVERLAP_PCT | `20.0` | C N.I.N.A. Framing Assistant: overlapPercentage = 0.2 |
| _OVERLAP_AGREE_PCT | `5.0` | T a grid has one overlap: two axes measured apart by rounding and dither, not by more |

### spine/project_panels.py

| simbolo | valore | fonte |
|---|---|---|
| _BRANCH_TOLERANCE | `1e-5` | C N.I.N.A. Coordinates.cs ShiftStenographic: asin branch picked when mg misses deltaY by 1e-5 |
| MOSAIC_MAX | `6` | D tavola v84 Planner:957-958 |
| OVERLAP_START_PCT | `20.0` | C N.I.N.A. Framing Assistant: overlapPercentage = 0.2 |

### spine/project_seasons.py

| simbolo | valore | fonte |
|---|---|---|
| MID_MONTH | `15` | P docs/domini/planner.md, "Le soglie dell'utente": the 15th of the month |

### spine/project_tonight.py

| simbolo | valore | fonte |
|---|---|---|
| HALF_HOUR | `dt.timedelta(minutes=30)` | T |
| _GAP_S | `60` | T |

### spine/research_campaigns.py

| simbolo | valore | fonte |
|---|---|---|
| ALIVE | `dt.timedelta(days=365)` | T |
| LATEST | `10.0` | T |
| CYCLE_FITS | `(dt.timedelta(hours=1), dt.timedelta(hours=5))` | T |
| SERIES | `dt.timedelta(days=0.1)` | P 26/12: the least `obs_cadence` of 1426 rows |

### spine/research_done.py

| simbolo | valore | fonte |
|---|---|---|
| HOLE_MOST | `0.1` | D ricerca.md, "Gia' fatta": a tenth of it, edges too |
| _HOLE_MOVING | `0.25` | T |

### spine/research_events.py

| simbolo | valore | fonte |
|---|---|---|
| _DAY_S | `24 * SECONDS_PER_HOUR` | C ISO 8601: a day is 24 hours |
| _DAY_MIN | `_DAY_S / 60` | C ISO 8601: an hour is 60 minutes |
| AU_LIGHT_D | `499.004784 / _DAY_S` | C IAU 2012: au over c, 499.004784 s |
| BRANCH_D | `1 / 24` | D piano-della-notte.md, Ricerca: an hour per branch at least |
| BASE_LEAST_D | `30 / 1440` | C Conti, A Guide to TTV Target Observing 3.4: 30 minutes at least |
| BASE_BEST_D | `60 / 1440` | C ExoClock I 4.1: one hour before and after |
| SIGMAS | `2` | C two standard deviations hold 95 % of the errors |
| INCH_MM | `25.4` | C the international inch |
| TRANSIT_ALT_DEG | `20.0` | C ExoClock I 3.1.2: at least 20 degrees above the horizon |

### spine/research_exposure.py

| simbolo | valore | fonte |
|---|---|---|
| PEAK_SHARE | `0.65` | C AAVSO Guide to CCD/CMOS Photometry 2022 3.3.7: 60-70 % of linearity |
| LONGEST_S | `300` | C AAVSO Guide 2022: time series from 30 s to 5 min |
| ERROR_MOST_MAG | `0.054` | C AAVSO Guide 2022 p. 99: signal to noise over 20 |
| ENOUGH_MAG | `0.01` | C AAVSO CCD Observing Manual 2011 pp. 19, 24: .01 mag, error 1/(S/N) |
| STACK_MAG | `0.03` | C Stahl et al. 2019: 0.03 mag of systematic uncertainty in BVRI |
| STACKED_MOST | `16` | C Richmond and Vietje, JAAVSO 45 (2017): 5 to 16 a filter |
| TRANSIT_S | `120` | D the plugin's research, Exoplanet Watch Observer's Manual 3.2: 30 to 120 s |
| _MAG | `2.5 / math.log(10)` | C Pogson: m = -2.5 log10 F |
| FRAMES_LEAST | `50` | D piano-della-notte.md: enough points on both branches |
| A_CYCLE | `100` | C AAVSO Guide 2022 8.2: one every hundredth of the period |
| START_S | `60` | C ExoClock I, Kokori et al. 2020: 60 s the reference exposure |
| STEPS_S | `(10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 300)` | C AAVSO Guide 2022 4.7.1: exposures of 10 s or more; D the usual dark lengths |
| _SOFT_S | `(2, 3, 5)` | D the plugin's ACCORDO: whole seconds, 2 at least |
| DEFOCUS_S | `30` | C AAVSO Guide 2022: time series from 30 s to 5 min |
| _FRAMES | `50` | T |
| _PEAK | `4 * math.log(2) / math.pi` | C 2-D Gaussian, FWHM = 2 sqrt(2 ln 2) sigma |
| WIDE_PX | `6.0` | C AAVSO Guide to CCD/CMOS Photometry: 2-3 pixels a FWHM; over six, too fine |
| BINNED | `2` | C the same: over 2x2 is not recommended |
| _APERTURE | `1.5` | D aperture radius in FWHM: the star's light whole |

### spine/research_formula.py

| simbolo | valore | fonte |
|---|---|---|
| _PHOTONS | `{"U": 4.68e5, "B": 1.297e6, "V": 8.88e5, "R": 1.114e6, "I": 6.76e5}` | C SVO Filter Profile Service, Generic/Bessell: Vega zero point times W_eff over h c / lambda |
| _ORDINARY | `{"R": 0.44, "I": 0.85}` | C Mamajek, EEM_dwarf_UBVIJHK_colors_Teff: K0V |
| _COLD | `{"R": 1.45, "I": 3.28}` | C Mamajek, same table: 3060 K, V-Rc 1.446 and V-Ic 3.278 |
| _RED_PIXEL | `1.2` | D R's 700 photons an angstrom over 1000, V-Rc 1.45, against V's |
| _CLEAR | `2.98e6` | D V's 994 photons an angstrom times 3000 |
| _BARE | `4.3e6` | D B + V + R + I of a K0 star |
| _COLD_BARE | `1.6` | D the same sum with the M5 colours: 19.2 against 4.3 |
| _THROUGH | `0.9 * 0.9` | D a triplet and a photometric filter, 90 % each |
| _AIR | `10 ** (-0.4 * 0.2 * 1.2)` | D a common extinction in V, at 56 degrees |
| _SKY_MAG | `19.0` | D a suburban site |
| FASTEST | `1.9` | C Starizona HyperStar 11 v4: f/1.9, 540 mm |
| _LONGEST_MM | `540.0` | C the same telescope |
| _BEST_QE | `0.95` | T |
| _SHARPEST_ARCSEC | `2.0` | C astronomy.tools/calculators/ccd_suitability: common seeing 2-4" |
| _LEAST_BITS | `12` | C ZWO ASI1600, ASI294 in bin 1: 12 bit |
| _SMALL_WELL_E | `2**_LEAST_BITS / 8` | T |
| _WELL_SHARE | `0.7` | T |
| _LARGEST_UM | `9.0` | T |
| _SHORTEST_MM | `135.0` | T |
| _BIAS_SHARE | `1 / 64` | T |
| _SNR_10CM | `5.8e6` | D 3.4e7 electrons/s over the sky of 19 mag in 1.5 FWHM |
| _TEN_CM_MM | `100.0` | D the same telescope |

### spine/research_moving.py

| simbolo | valore | fonte |
|---|---|---|
| STREAK_ARCSEC | `6.0` | D notte-col-plugin.md, R4 blocks: about six arcseconds |
| FIELD_PCT | `80` | U NEOCP Helper, SensorAreaUsage: 0.8 |
| POSITIONS | `3` | C MPC, Reporting Observations: at least three observations a night |
| ARC_MIN | `60` | C MPC, Reporting Observations: over a period of an hour or so |
| ARC_LEAST_MIN | `30` | C BAA, NEO follow-up 5.3: 30 to 60 minutes |
| PARTS_MOST | `3` | C BAA, NEO follow-up 5.3: a fast one is centred again along its track |
| STACK_LEAST | `11` | C MPC, Tycho Tracker: minimum 11; dithering "absolutely essential" |
| (DITHER_EVERY, LONG_S) | `(5, 10), 30` | D the plugin's ACCORDO: 5 to 10, or it takes half the time |
| DITHER_S | `45` | D trial_plan.py: 35-61 s over real nights |
| SNR_LEAST | `5` | T |
| START_MAG | `18.0` | T |
| HEAD_FAINTER_MAG | `3.0` | T |
| _GAP | `dt.timedelta(minutes=61)` | D research/moving.py: hourly rows at the widest |
| NIGHTS | `2` | C MPC, Reporting Observations: two nights close to each other |

### spine/research_search.py

| simbolo | valore | fonte |
|---|---|---|
| (_AHEAD_DAYS, _STRETCH_DAYS) | `366, 10` | T |
| _DRIFT | `dt.timedelta(minutes=2)` | T |
| _GREEK | `ch: _GCVS.get(name, name[:3])` | C GCVS: three letters |
| _GREEK | `for ch in map(chr, range(0x3B1, 0x3CA))` | C GCVS: three letters |
| _GREEK | `if (name := unicodedata.name(ch).rpartition(" ")[2])` | C GCVS: three letters |

### spine/research_supernovae.py

| simbolo | valore | fonte |
|---|---|---|
| FRESH | `dt.timedelta(days=30)` | C Bright Supernova: "*", more than a month old |
| (NEAR_EVERY_D, LATER_EVERY_D) | `2, 4` | T |
| NEAR_DAYS | `15` | C Phillips 1993: dm15, the decline of a type Ia in its first 15 days |
| (FADE_FIRST_MAG, FADE_LATER_MAG) | `1.1 / NEAR_DAYS, 0.0098` | C Phillips 1993; Co-56, 77.2 days |
| FADE_FIRST | `2 * dt.timedelta(NEAR_DAYS)` | C Phillips 1993, fig. 1: a type Ia's break at 30 |
| REDDENS_MAG | `1.1` | C Phillips et al. 1999, eq. 1: B-V 1.08 thirty days after the maximum |
| GONE | `dt.timedelta(days=365)` | C Stahl et al. 2019 3.3: once faded beyond detection; T the year |
| GALAXY_FRAMES | `5` | C Richmond and Vietje, JAAVSO 45 (2017): 5 in each passband |
| BEFORE | `dt.timedelta(days=60)` | T |

### spine/research_visits.py

| simbolo | valore | fonte |
|---|---|---|
| FRAMES | `3` | T |
| STRAY_A_CYCLE | `0.03` | C Percy and Colivas 1999: so for 391 Miras; T how much |
| PEAK_OFF | `dt.timedelta(hours=1.4)` | P 25/12: nine in ten of 41 stars, against the Milwaukee Astronomical Society's of 2027 |
| NEW_A_NIGHT | `5` | T |

### spine/rewrite.py

| simbolo | valore | fonte |
|---|---|---|
| MARK_WEIGHT | `{None: 0, RewriteMark.REWRITTEN: 1, RewriteMark.CALIBRATED: 2}` | P docs/domini/glossario.md |

### spine/rig_card.py

| simbolo | valore | fonte |
|---|---|---|
| FRAME_MARGIN | `1.15` | T |
| FRAME_MIN_DEG | `0.9` | T |
| FRAME_ASPECT | `1.5` | T |

### spine/rig_numbers.py

| simbolo | valore | fonte |
|---|---|---|
| GUIDE_SCALE_RANGE | `(0.5, 4.0)` | U Waddington, PHD2: "preferred range is roughly between 0.5 and 4 arc-sec/px", 2022 |
| DAWES_ARCSEC_MM | `116.0` | C Dawes limit, astronomy.tools/calculators/telescope_capabilities: 116 / aperture mm |
| FULL_LOAD_PERCENT | `100.0` | P ADR 0021 |

### spine/search.py

| simbolo | valore | fonte |
|---|---|---|
| _ANY_YEAR | `2000` | T |
| _WHOLE_ARGS | `4` | T |

### spine/site_horizon.py

| simbolo | valore | fonte |
|---|---|---|
| MAX_BYTES | `256 * 1024` | T |
| MARGIN_MAX_DEG | `45` | T |

### spine/sky_objects.py

| simbolo | valore | fonte |
|---|---|---|
| _WIDEST | `f"SELECT COALESCE(MAX(size_major_arcmin), 0) / {2 * ARCMIN_PER_DEG}...` | T |

### spine/solar_projects.py

| simbolo | valore | fonte |
|---|---|---|
| _ON_DISC | `1 - 1e-9` | T |
| _TURN | `360` | T |

### spine/stats_facts.py

| simbolo | valore | fonte |
|---|---|---|
| MIN_QUARTILES | `4` | P ADR 0024 |
| _LEAP_DAYS | `dt.date(2024, 12, 31).timetuple().tm_yday` | T |
| _STEPS | `(1.0, 2.0, 2.5, 5.0, 10.0)` | D tavola v139, Statistiche:281 |
| AMOUNT_PARTS | `4` | D tavola v139, Statistiche:343 |
| SKY_PARTS | `3` | D tavola v139, Statistiche:428 |

### spine/stats_quality.py

| simbolo | valore | fonte |
|---|---|---|
| _SIDE_NIGHTS | `3` | D tavola v139, Statistiche:396 |
| _HOLE_DAYS | `26` | D tavola v139, Statistiche:395 |

### spine/stats_seasons.py

| simbolo | valore | fonte |
|---|---|---|
| STEPS | `5` | D tavola v139, Statistiche:480 |
| SEASONS | `((12, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11))` | C NOAA NCEI, meteorological versus astronomical seasons |

### spine/stats_year.py

| simbolo | valore | fonte |
|---|---|---|
| CALENDAR_STEPS_H | `(2, 4, 6)` | P ADR 0024 |

### spine/step_times.py

| simbolo | valore | fonte |
|---|---|---|
| _COVERED | `0.9` | P docs/domini/notte-col-plugin.md par. 8: replayed on 10 real nights |
| _ACCIDENT | `3` | M docs/domini/notte-col-plugin.md par. 8: 10 nights, 95 s at most and one 869 |
| _REAL_ENOUGH | `3` | T |
| (_FAR_SHARE, _FAR_S) | `0.25, 2` | T |

### spine/tower.py

| simbolo | valore | fonte |
|---|---|---|
| _MISSED | `3` | D tavola Torre di controllo v92: offline after three missed sends |
| _QUIET_S | `15 * 60` | T |
| _SEVERAL | `2` | D tavola Torre di controllo v93 |

### spine/tower_charts.py

| simbolo | valore | fonte |
|---|---|---|
| _ZENITH_DEG | `90.0` | C the zenith's altitude |
| _ROOM | `0.15` | D tavola Torre di controllo v92: `Math.max(...vs) * 1.15` |
| _LINE | `2` | C a line has two ends |
| _HOURS | `2` | D tavola Torre di controllo v92: `asse`, 19 21 23 ... |
| _LONGEST_H | `27` | T |

### spine/tower_live.py

| simbolo | valore | fonte |
|---|---|---|
| _PIXEL_BYTES | `2` | C FITS standard 4.0, par. 4.4.1.1: BITPIX 16, two bytes |
| _GIB | `2**30` | C IEC 80000-13: gibi |

### spine/trial_plan.py

| simbolo | valore | fonte |
|---|---|---|
| DITHERS | `5` | T |
| _LEAD | `dt.timedelta(minutes=5)` | T |
| _AT_LEAST_S | `"open_s": 120, "unpark_s": 30, "slew_s": 180, "focus_s": 300, "filt...` | T |
| _AT_LEAST_S | `"flip_s": 300, "park_s": 60, "close_s": 120,` | T |
| _GUIDE_S | `240` | T |
| (_SPARE_S, _FLIP_SPARE_S) | `60, 120` | T |
| _HOURS_DEG | `(-30, -45, -60, -75, 30, 45, 60, 75)` | T |
| _DECS_DEG | `tuple(range(-75, 76, 15))` | T |
| _FLIP_DECS_DEG | `tuple(range(-75, 76, 5))` | T |
| _HIGHEST_DEG | `80.0` | T |
| (_SHORT_DEG, _LONG_DEG, _LEAST_DEG) | `30.0, 60.0, 15.0` | T |
| _PASSES | `3` | T |

### spine/year.py

| simbolo | valore | fonte |
|---|---|---|
| _NAMED_ROWS | `5` | D tavola v81, Dashboard:558 |

### startup.py

| simbolo | valore | fonte |
|---|---|---|
| DEFAULT_PORT | `8765` | D ADR 0055: http://127.0.0.1:8765 is the plugin's own default |
| OWNER_ONLY | `0o600` | C POSIX sys/stat.h: S_IRUSR \| S_IWUSR |

### sun_pictures.py

| simbolo | valore | fonte |
|---|---|---|
| (SIDE_PX, _SCALE) | `1024, 2` | T |
| DISC_FRACTION | `2 * SUN_ARCSEC / (SIDE_PX * _SCALE)` | T |
| _KEPT | `2` | T |
| SOURCES | `18, "Courtesy of NASA/SDO and the AIA, EVE, and HMI science teams \...` | C Helioviewer API v2, data sources: 18 HMI continuum, 94 GONG H-alpha |
| SOURCES | `SunLight.HA: _Source(94, "GONG \u00b7 NISP/NSO/AURA/NSF, NOAA \u00b...` | C Helioviewer API v2, data sources: 18 HMI continuum, 94 GONG H-alpha |

### true_time.py

| simbolo | valore | fonte |
|---|---|---|
| _PORT | `123` | C RFC 5905 7.2 |
| _WAIT_S | `3.0` | T |
| _HOLDS_S | `60.0` | T |
| _SET_S | `0.1` | T |
| _LENGTH | `48` | C RFC 5905 7.3 |
| _ASK | `0x23` | C RFC 5905 7.3 |
| _SERVER | `4` | C RFC 5905 7.3 |
| _UNSET | `3` | C RFC 5905 7.3 |
| _LAST_STRATUM | `15` | C RFC 5905 7.3 |
| _TO_UNIX_S | `2_208_988_800` | C RFC 5905 6 |
| _WRAP_S | `1 << 32` | C RFC 5905 6 |
| _FRACTION | `1 << 32` | C RFC 5905 6 |

### twilight.py

| simbolo | valore | fonte |
|---|---|---|
| RISESET_DEG | `-0.833` | C USNO RST_defs: Sun's centre at zenith distance 90.8333 |
| CIVIL_DEG | `-6.0` | C USNO https://aa.usno.navy.mil/faq/RST_defs: 6, 12, 18 degrees below the horizon |
| NAUTICAL_DEG | `-12.0` | C USNO |
| ASTRO_DEG | `-18.0` | C USNO |

### units.py

| simbolo | valore | fonte |
|---|---|---|
| ARCSEC_PER_RAD_PER_1000 | `206.265` | C 648000/pi |
| SECONDS_PER_HOUR | `3600` | U |
| ARCSEC_PER_DEG | `3600` | U |
| ARCMIN_PER_DEG | `60` | U |
| MS_PER_S | `1000` | U |
| UNIX_JD | `2440587.5` | C Julian day of 1970-01-01T00:00 UTC |
| MAD_TO_SIGMA | `1.4826` | C Rousseeuw & Croux, JASA 88:1273, 1993 |
| FOCAL_TOLERANCE | `0.05` | P ADR 0016 |
| MOON_DIAMETER_DEG | `1896 / ARCSEC_PER_DEG` | C NASA NSSDC Moon Fact Sheet: apparent diameter 1896 seconds of arc, mean at opposition |
| NATURAL_SKY_CD_M2 | `174e-6` | C Falchi 2016: "22.0 mag/arcsec2, corresponding to 174 ucd/m2" |
| GARSTANG_OFFSET_MAG | `12.603` | C Garstang 1986 via Cinzano 2005: "V = 12.603 - 2.5 log10 L" |
| BORTLE_FLOORS | `BORTLE_FLOORS = ((1, 21.99), (2, 21.89), (3, 21.69), (4, 21.25), (5...` | C ASTAP unit_sqm.pas bortle(): 21.99 21.89 21.69 21.25 19.50 18.94 18.38 17.80; software-ok |
| BORTLE_FLOORS | `(7, 18.38), (8, 17.80))` | C ASTAP unit_sqm.pas bortle(): 21.99 21.89 21.69 21.25 19.50 18.94 18.38 17.80; software-ok |
| (BORTLE_TOP, BORTLE_BOTTOM) | `22.00, 16.00` | C Falchi 2016: "22.0 mag/arcsec2" |
| (SQM_MIN, SQM_MAX) | `7.0, 23.0` | C Unihedron SQM-LU FAQ: "about 7 (brightest) to 23 (darkest)" |

### vocab/sensors.py

| simbolo | valore | fonte |
|---|---|---|
| _SAME | `0.01` | D planner.md, "Il setup": a real frame falls on a row within 1 % |

### vocab/variables.py

| simbolo | valore | fonte |
|---|---|---|
| FAST_DAYS | `dict.fromkeys(FAST, 730)` | C AAVSO, Short Period Pulsator section: so for those that do not change their own curve; T |
| MIRAS_DAYS | `((300, 7), (400, 10))` | C AAVSO, Suggested Observing Cadences: 5-7 under 300 days, 7-10 to 400, 14 over |
| MIRAS_LONGEST | `14` | C the same table |
| SEMIREGULAR_DAYS | `(5, 40)` | C the same table: 5-40 |
| VISITS_A_CYCLE | `30` | D a Mira of 300 days every 10: the table's own pace |
| RVT_DAYS | `(2, 5)` | C the same table: 2-5 |
| CEPHEID_DAYS | `(1, 5)` | T |

### weather/climate.py

| simbolo | valore | fonte |
|---|---|---|
| YEAR_DAYS | `365` | T |
| MIN_NIGHTS | `250` | D docs/adr/0039: Conover distribution-free quantiles, nights autocorrelated |

### weather/dew.py

| simbolo | valore | fonte |
|---|---|---|
| RADIATIVE_MM_DAY | `0.37` | C Beysens 2016, Atmos. Res. 167:146, Eq. 25 |
| REFERENCE_K | `285.0` | C Beysens 2016, Eq. 25: ((Td + 273.15) / 285)^4 |
| ELEVATION_LINEAR | `0.204323` | C Beysens 2016, Eq. 25 |
| ELEVATION_SQUARE | `0.0238893` | C Beysens 2016, Eq. 25 |
| DEW_POINT_BASE | `18.0132` | C Beysens 2016, Eq. 25 |
| DEW_POINT_LINEAR | `1.04963` | C Beysens 2016, Eq. 25, author copy p. 12: H, not H^2 |
| DEW_POINT_SQUARE | `0.21891` | C Beysens 2016, Eq. 25 |
| CONVECTIVE_MM_DAY_K | `0.06` | C Beysens 2016, Eq. 25: alpha' on (Td - Ta), mm/d/K |
| CUTOFF_MS | `4.4` | C Beysens 2016, Eq. 23: V0, wind at 10 m |
| CUTOFF_POWER | `20` | C Beysens 2016, Eq. 23 |
| CUTOFF_GAIN | `100` | C Beysens 2016, Eq. 23: 101 beyond V0 |
| KELVIN | `273.15` | C SI: 0 degC |
| OKTAS | `8` | C WMO: sky in eighths |
| KMH_PER_MS | `3.6` | C SI: 1 m/s = 3.6 km/h |

### weather/events.py

| simbolo | valore | fonte |
|---|---|---|
| _RANK | `{Verdict.GO: 0, Verdict.MARGINAL: 1, Verdict.NOGO: 2}` | T |

### weather/forecast.py

| simbolo | valore | fonte |
|---|---|---|
| REFRESH_EVERY_S | `3 * SECONDS_PER_HOUR` | T |
| RETRY_S | `15 * 60` | T |

### weather/history.py

| simbolo | valore | fonte |
|---|---|---|
| DELAY_DAYS | `5` | C Open-Meteo: ERA5 joins five days later, final only then |
| MAX_DAYS | `366` | T |

### weather/judge.py

| simbolo | valore | fonte |
|---|---|---|
| SCALES | `Scale(Measure.CLOUD, _field("cloud_total_pct"), _EIGHTHS, axis_top=...` | T |
| SCALES | `Scale(Measure.CLOUD_LOW, _field("cloud_low_pct"), _EIGHTHS, axis_to...` | T |
| SCALES | `axis_top=1.5,` | T |
| SCALES | `[Step(NOGO, 25.0, strict=True)],` | U iTelescope: closes "with gusts over 25 km/h" |
| SCALES | `axis_top=45.0,` | T |
| SCALES | `[Step(NOGO, 29.0, strict=False), Step(MARGINAL, 20.0, strict=False)],` | C RMetS Beaufort: force 5 "29-38", force 4 "20-28" km/h, 10 min mean at 10 m |
| SCALES | `axis_top=45.0,` | T |
| SCALES | `axis_top=10.0,` | T |
| SCALES | `[Step(NOGO, 126.0, strict=False)],` | C meteoblue, 35 m/s |
| SCALES | `axis_top=160.0,` | T |
| SCALES | `[Step(NOGO, 4.0, strict=True), Step(MARGINAL, 2.0, strict=True)],` | C CMC class I: >4"; U Astronomy Tools: OK 2-4" |
| SCALES | `axis_top=5.0,` | T |
| SCALES | `[Step(NOGO, 1.0, strict=False), Step(None, 0.1, strict=False)],` | C NASA |
| SCALES | `digits=2,` | T |
| SCALES | `axis_top=0.2,` | T |
| SCALES | `axis_top=100.0,` | T |
| SCALES | `axis_top=20.0,` | T |
| NEUTRAL | `Scale(Measure.CLOUD_MID, _field("cloud_mid_pct"), [], axis_top=100.0),` | T |
| NEUTRAL | `Scale(Measure.CLOUD_HIGH, _field("cloud_high_pct"), [], axis_top=10...` | T |
| _RANK | `{NOGO: 0, MARGINAL: 1, None: 2, GO: 3}` | T |

### weather/meteoblue.py

| simbolo | valore | fonte |
|---|---|---|
| FREE_YEAR_CREDITS | `10_000_000` | C meteoblue free API: "10 million credits", "for one year" |
| CREDITS_PER_CALL | `8_000` | M cost of one call, as the account's usage page reports it |
| MIN_GAP_H | `max(12, math.ceil(24 * 365 / CALLS_PER_YEAR))` | T |

### weather/nights.py

| simbolo | valore | fonte |
|---|---|---|
| _STEP_MIN | `5` | T |
| _EDGES | `[timedelta(minutes=-30 + _STEP_MIN * k) for k in range(60 // _STEP_...` | T |

### weather/openmeteo.py

| simbolo | valore | fonte |
|---|---|---|
| FORECAST_DAYS | `9` | T |

### weather/score.py

| simbolo | valore | fonte |
|---|---|---|
| GOOD_FROM | `70.0` | P ADR 0034 |
| UNCERTAIN_FROM | `40.0` | P ADR 0034 |
| AOD_FACTOR | `2.0` | P ADR 0034 |

### weather/setups.py

| simbolo | valore | fonte |
|---|---|---|
| NOGO_PER_FLOOR | `math.sqrt(3)` | P ADR 0039 |

### weather/verdict.py

| simbolo | valore | fonte |
|---|---|---|
| CLOUD_GO_MAX_PCT | `25.0` | C WMO/ICAO code D-8: FEW 1-2 oktas, SCT 3-4 |
| CLOUD_MARGINAL_MAX_PCT | `50.0` | C WMO/ICAO code D-8: SCT up to 4 oktas |

## Decisioni (ADR)

| ADR | titolo | stato | supera in |
|---|---|---|---|
| 0001 | Il metodo passa a strumenti standard | in vigore in parte; accettata, 30/9/2026. Superata da ADR 0015 (giro di revisione) e da |  |
| 0002 | Nessun login: la rete di casa e' fidata, e ogni avvio ha la sua chiave | in vigore; accettata, 13/9/2026; corretta da ADR 0058 (nome e password da un altro dispositivo, anche da Internet) e, sul desktop, da ADR 0055 (il plugin da qualunque rete, con la sua chiave); costruito (host ammessi, chiave di avvio, pagina con la |  |
| 0003 | ASTAP e' impacchettato per tutti, e il suo database si scarica al primo avvio | in vigore; accettata, 9/9/2026; rete e licenze precisate da Marco il 24/10/2026. Il |  |
| 0004 | Su Windows e Mac l'app e' un'app vera: Tauri 2 col backend come sidecar | in vigore, non costruito; accettata, 4/9/2026. La scelta fra Tauri ed Electron la |  |
| 0005 | Il motore della carta del cielo e' Aladin Lite v3 | superato da [0057](0057-la-carta-del-cielo-nel-planner.md) (27/12/2026). |  |
| 0006 | Il cielo fotografico (DSS2) non sta mai nel pacchetto | in vigore; costruito al passo 45.0.1 (ADR 0057); esteso da ADR 0023 alle altre mappe. |  |
| 0007 | Le metriche dei frame con `sep` e numpy/scipy, non `photutils` | in vigore in parte; accettata; superata da ADR 0033 (D1: HFD e stelle da `measure`, non da ASTAP). Codice dal passo 25 (`pipeline/stars.py`). |  |
| 0008 | Una pagina Diagnostica, nessuna telemetria | in vigore; accettata; log costruito (`astrolog/log.py`), pagina Diagnostica no. Il |  |
| 0009 | Tutto automatico, manuale per eccezione; v1 e' un'app completa | in vigore in parte; accettata. Superato da ADR 0033: lo scarto dei frame lo sceglie |  |
| 0010 | Un utente per istanza, con piu' siti e piu' setup | in vigore; accettata. |  |
| 0011 | L'API e' versionata, e pagina ogni elenco che cresce con l'archivio | in vigore; accettata; `/search` e `/api/health` aggiunti come eccezioni dichiarate |  |
| 0012 | Il disegno delle pagine viene da Claude Design e si porta alla lettera | in vigore; accettata, 29/9/2026. |  |
| 0013 | Progetti e piano della notte: il Planner fa i progetti, la serata si compone a parte | in vigore in parte; accettata, 4/10/2026. Ricerca (esopianeti, variabili, AAVSO, TNS) non costruita: passo 44.6. Superata da ADR 0033: lo scarto dei frame lo sceglie l'utente (ADR 0032). ADR 0034 supera la Luna da -5° e i gradini 25/50%: di fabbrica ING 25/65% dall'orizzonte, modificabile in Impostazioni (Marco, 24/10/2026). La spec sta in `docs/domini/piano-della-notte.md` e `docs/domini/planner.md` (24/10/2026). |  |
| 0014 | Da confermare semplificata: meno famiglie di domande, chiavi che non si spostano | in vigore; accettata, 5/10/2026. S1-S4 costruiti (S2: `docs/domini/spina-scan.md`; |  |
| 0015 | Una ricetta per tipo di lavoro, una revisione sola | in vigore in parte; accettata, 5/10/2026. Sostituisce il giro di revisione di ADR |  |
| 0016 | La focale di un frame si misura dal cielo, l'header e' il ripiego | in vigore; accettata, 6/10/2026 (Marco). Dal passo 40.5 la focale misurata col pixel |  |
| 0017 | Il backup delle risposte: un file accanto al database, riscritto a ogni risposta | in vigore; accettata, 7/10/2026 (Marco). Costruita (`spine/backup.py`; prove in |  |
| 0018 | Si passa tutto al telaio e al foglio v26, senza convivenza | in vigore in parte; accettata, 7/10/2026. "Un foglio solo" sospeso da Marco il 7/11/2026 |  |
| 0019 | Sole e Sistema solare entrano in Archivio a mano, il deep sky resta automatico | in vigore in parte; accettata, 17/10/2026 (Marco). Annullati da Marco il 29/12/2026: linguette Sole e Sistema solare in Archivio, "Aggiungi oggetto", SER e log video; restano comete e asteroidi dai FITS (passo 41.4). Superato da ADR 0029 (Marco, 7/12/2026: nessun programma video; niente lettore SER ne' log dei programmi planetari) e da ADR 0026 (i NEO non si cercano dal cielo). Ordine dei pezzi: disegno della linguetta e di "Aggiungi oggetto"; comete, |  |
| 0020 | La qualita' della notte e' un punteggio da 0 a 100, coi pesi decisi con Marco | in vigore in parte; accettata, 17/10/2026 (Marco); superata in gran parte da ADR 0034 (somma a punti, pesi, seeing nel voto, ora utile da 60, Luna 25/50 e -5°, fattore mancante ripartito, nebbia dall'Atlante WMO). | domini/meteo.md |
| 0021 | L'attrezzatura porta i dati delle schede tecniche, e il setup ci calcola | in vigore; accettata, 18/10/2026 (Marco). ADR 0033: i programmi verificati sono due (ADR 0029). |  |
| 0022 | Le misure dei frame: tutte, attestate, nel database, senza voto | in vigore in parte; accettata, 18/10/2026 (Marco); superata da ADR 0033 (stelle da `measure`), 0037 (SNR, zone, tilt), 0039 (Qn, eccentricita', oggetto basso, Bortle del sito), 0041 (tetto al fondo scala), 0042 (FWHM, eccentricita' e gradiente come Image Analysis, 30/10/2026), 0044 (il tilt di ASTAP accanto) e 0050 (limite del setup in quadratura, fuoco, niente fasce 2/3/4/5″). Ridotta il 26/10/2026: il metodo costruito, le misure sul vero e i testi stanno in `docs/domini/misure.md`. |  |
| 0023 | Planner e Progetti: inquadratura, mosaico, setup di prova, filtri, modifiche | in vigore in parte; accettata, 18/10/2026 (Marco). Costruiti mosaico e orizzonte; carta del cielo (Aladin Lite), Sistema solare ed Eventi ai passi 45-45.2; il Sistema solare a video si decide di nuovo (ADR 0029). ADR 0033: nel piano della notte il meteo e' una striscia (ADR 0013). Superata la riga "Planetario e solare: nessun progetto" (Marco, 19/10/2026: si salvano in Progetti senza ore). I progetti nascono solo nel Planner (Marco, 24/10/2026). La spec sta in `docs/domini/planner.md` (24/10/2026). |  |
| 0024 | Statistiche: i confronti nel tempo | in vigore in parte, costruita al passo 46 (28/12/2026): casa delle regole `docs/domini/statistiche.md`, dove il meteo si chiede solo negli anni con notti e il buio conta una volta per setup; accettata, 20/10/2026 (Marco); superata da ADR 0034 (qualita' della notte -> Trasparenza, seeing fuori, niente punti ripartiti). Sotto, `frame_wcs` e' oggi `pipeline_solutions`. |  |
| 0025 | Uno studio per ruoli: la pagina si collauda contro la tavola prima di Marco | in vigore in parte; accettata, 20/10/2026 (Marco, dal check di salute). Ruoli e |  |
| 0026 | La pipeline usa cio' che ha gia': nome del file, posizione nell'header, effemeridi, notte | in vigore; accettata, 20/10/2026 (Marco, dal check di salute). Sotto, `spine/solve.py` e' |  |
| 0027 | Ogni cosa una casa e un tetto: piano, idee, Issue; niente coda | in vigore in parte; accettata, 20/10/2026 (Marco). Proposta completa e fonti: |  |
| 0028 | Le ricette, gli audit e GitHub | in vigore in parte; accettata, 20/10/2026 (Marco). Proposta completa e fonti: |  |
| 0029 | Due programmi verificati e una convenzione: N.I.N.A., ASIAIR, SBIG | in vigore; accettata, 22/10/2026 (Marco). Supera "Software supportati: quattro" di |  |
| 0030 | Il metodo della pipeline: un passo alla volta, provato sul vero | in vigore in parte; accettata, 22/10/2026 (Marco). Vale per la pipeline rifatta da zero (`docs/piano.json`). |  |
| 0031 | Generale prima: una lista standard, l'attrezzatura dell'utente, un abbinamento | in vigore; accettata, 22/10/2026 (Marco). Vale per la pipeline nuova (ADR 0030). |  |
| 0032 | La zona di selezione dei frame | in vigore in parte; accettata, 23/10/2026 (Marco); soglie e file rivisti lo stesso |  |
| 0033 | Riconciliazione delle regole: ogni regola una casa | in vigore in parte; accettata, 23/10/2026 (Marco: R1-R4). Nessun valore cambia. Superata | domini/spina.md, domini/notti.md, domini/glossario.md, domini/ereditato.md, domini/meteo.md, domini/archivio.md, domini/attrezzatura.md, domini/mosaico.md, piano.md, CLAUDE.md |
| 0034 | Le regole del meteo con le fonti verificate, e il punteggio della notte v4 | in vigore in parte; accettata, 24/10/2026 (Marco); costruite le soglie (`weather/judge.py`, commit 07077958) e le ore col Sole sotto -12° dove il buio non arriva (19/11/2026, ADR 0035; nel codice `nautical`); punteggio v4 e Ore di posa (`weather/score.py`, 7/11 e 11/11/2026), calendario a tre gradini (`levels.moon_level`); 70/40 e 25/65 in una casa sola, prova `test_the_night_score_and_moon_numbers_live_in_one_home` (23/11/2026); seeing dal jet, solo "scarso" da 126 km/h (`judge._seeing_from_jet`, 23/11/2026). | domini/meteo.md |
| 0035 | Le regole del cielo con le fonti verificate | in vigore; accettata, 24/10/2026; costruiti classe 1 a 22,00, Garstang, SQM 7-23, Luna a -0,833 topocentrica, nomi delle fasi (commit 26656192, 9046559a, 1f464d3d), la tabella Bortle di ASTAP (`units.bortle_of`); dove il buio non arriva, le ore col Sole sotto -12° (19/11/2026, a tre gradini: senza nemmeno quelle, le ore col Sole sotto, scelta di Marco). Il nautico e' -6..-12: la finestra si chiama `nautical` nel codice, a schermo "Sole sotto -12°". | domini/sito.md |
| 0036 | Le regole di ASTAP con le fonti verificate, e il catalogo stellare D50 | in vigore in parte; accettata, 24/10/2026. Il catalogo: D05 nell'immagine Docker, D50 |  |
| 0037 | Le regole delle misure dei frame con le fonti verificate | in vigore in parte; accettata, 24/10/2026; superata da ADR 0039 (2,5 MAD -> Qn, eccentricita' 0,45/0,71/0,6, oggetto basso 30°, Bortle su 6 mesi) e da ADR 0042 (tilt e curvatura come Image Analysis, 30/10/2026); il tilt di ASTAP torna accanto con ADR 0044 (7/11/2026). Costruite con `measure` (`pipeline/`). |  |
| 0038 | Le regole di file, oggetti e API con le fonti, e l'oggetto annidato che si chiede | in vigore; accettata, 24/10/2026 (Marco: l'oggetto annidato si chiede). Ultimi tre gruppi della |  |
| 0039 | Le soglie deboli ricavate da fisica e statistica, o tarate su ogni utente | in vigore; accettata, 24/10/2026; supera in parte ADR 0022, 0034, 0036, 0037. Costruiti: Qn, oggetto basso, solito del sito, Bortle, condensa, le raffiche a 25 km/h di ADR 0034, il tempo di ASTAP (`pipeline/timeouts.py`); raffiche per setup scritte (`pipeline/setup_gusts.py`), il giudizio non le legge ancora. |  |
| 0040 | Il metodo: sette regole tenute da macchine, congelato fino al 21/11/2026 | in vigore in parte; accettata, 24/10/2026 (Marco). Supera in parte ADR 0001, 0015, 0025, |  |
| 0041 | Il tetto di saturazione e' il fondo scala dichiarato | in vigore; accettata, 29/10/2026 (Marco); supera ADR 0022 punto 7 nella parte "il tetto dall'istogramma". Passo 26.45. | domini/misure.md |
| 0042 | Le misure del frame sono quelle di Image Analysis | in vigore in parte; accettata, 30/10/2026 (Marco). Supera ADR 0022 punto 4 (FWHM ed eccentricita' dalla |  |
| 0043 | I cicli caldi delle misure compilati con numba; i Mac Intel escono dai bersagli | in vigore; accettata, 4/11/2026 (Marco). Passo 26.57. Il tetto di numpy lo mette numba |  |
| 0044 | Il tilt e l'aberrazione fuori asse di ASTAP tornano accanto a Image Analysis <!-- software-ok --> | in vigore; accettata, 7/11/2026 (Marco: scelte del 6/11 al passo 32.1 e del 7/11 al passo 32.2). |  |
| 0045 | Le misure delle notti passano per il file, fino al passo 40 | in vigore in parte; accettata, 8/11/2026 (Marco, passo 33: "ponte per file, ora"). Anticipa una parte del |  |
| 0046 | Sole, Luna e pianeti con Skyfield sulla DE421 | in vigore in parte; accettata, 20/11/2026 (Marco, scelta del 20/11 sul passo 6.9, Issue #87). I FITS restano |  |
| 0047 | La Luna delle notti scritta da chi scrive, con la versione della formula | in vigore; accettata, 20/11/2026 (Marco, passo 6.16: "dati derivati materializzati con la versione |  |
| 0048 | Conteggi sull'intero archivio scritti da chi scrive, con un segno di freschezza | in vigore; accettata, 21/11/2026 (passo 6.19; regola di Marco del 22/9/2026, "una lettura non |  |
| 0049 | Le misure delle notti per id, il ponte per file tolto | in vigore; accettata, 29/11/2026 (passo 40.9). Supera ADR 0045 nel ponte, che lo prevedeva: "il ponte e le |  |
| 0050 | I giudizi di gruppo scritti per frame | in vigore; nessuna pagina legge ancora i giudizi; accettata, 29/11/2026 (passo 40.9; Marco 29/11: "5% sulle migliori"). Costruisce i |  |
| 0051 | L'anteprima del frame, scritta da chi misura | in vigore; accettata, 1/12/2026 (passo 40.1); backend costruito nel C5a, pagina nel C5b. Lato, |  |
| 0052 | I progetti dalla prima lettura | in vigore; accettata, 6/12/2026 (passo 44.1; Marco 27/10 e 6/12). Contratto: `planner.md`, |  |
| 0053 | Il cielo del catalogo, scritto dal giro | in vigore; accettata, 8/12/2026 (passo 44.3, C1-C3). Contratto: `planner.md`, "Trova" e "Stanotte |  |
| 0054 | Il metodo convenzionale: cancelli come negli studi | in vigore; accettata, 12/12/2026 (Marco: "lavorare come uno studio serio di |  |
| 0055 | La strada del plugin: qualunque rete, una chiave per computer | in vigore; il telefono lo corregge ADR 0056; un altro PC e il NAS con la password ADR 0058; accettata, 22/12/2026 (Marco 13/12 e 22/12; passo 44.5); |  |
| 0056 | Il telefono entra dalla porta https, si abbina una volta, apre la Torre e le notifiche | in vigore; 27/12/2026 (decisione di Marco del 26/12 in `notifiche.md` par. 3; i dettagli tecnici |  |
| 0057 | La carta del cielo nel Planner: cupola nostra per orientarsi, Aladin Lite per inquadrare | in vigore; 27/12/2026 (decisione di Marco del 27/10; dettagli tecnici di Claude; passo 45). Sostituisce |  |
| 0058 | Nome e password da un altro dispositivo: tutta l'app anche fuori casa | in vigore; 27/12/2026 (Marco 27/12: login unico, schermate, durata e blocco; i dettagli tecnici sono di |  |
