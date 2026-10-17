{\rtf1\ansi\ansicpg1252\cocoartf2870
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\froman\fcharset0 Times-Bold;\f1\froman\fcharset0 Times-Roman;\f2\fmodern\fcharset0 Courier;
\f3\froman\fcharset0 Times-Italic;}
{\colortbl;\red255\green255\blue255;\red0\green0\blue0;}
{\*\expandedcolortbl;;\cssrgb\c0\c0\c0;}
{\*\listtable{\list\listtemplateid1\listhybrid{\listlevel\levelnfc23\levelnfcn23\leveljc0\leveljcn0\levelfollow0\levelstartat0\levelspace360\levelindent0{\*\levelmarker \{disc\}}{\leveltext\leveltemplateid1\'01\uc0\u8226 ;}{\levelnumbers;}\fi-360\li720\lin720 }{\listname ;}\listid1}
{\list\listtemplateid2\listhybrid{\listlevel\levelnfc23\levelnfcn23\leveljc0\leveljcn0\levelfollow0\levelstartat0\levelspace360\levelindent0{\*\levelmarker \{disc\}}{\leveltext\leveltemplateid101\'01\uc0\u8226 ;}{\levelnumbers;}\fi-360\li720\lin720 }{\listname ;}\listid2}
{\list\listtemplateid3\listhybrid{\listlevel\levelnfc0\levelnfcn0\leveljc0\leveljcn0\levelfollow0\levelstartat1\levelspace360\levelindent0{\*\levelmarker \{decimal\}}{\leveltext\leveltemplateid201\'01\'00;}{\levelnumbers\'01;}\fi-360\li720\lin720 }{\listname ;}\listid3}
{\list\listtemplateid4\listhybrid{\listlevel\levelnfc23\levelnfcn23\leveljc0\leveljcn0\levelfollow0\levelstartat0\levelspace360\levelindent0{\*\levelmarker \{disc\}}{\leveltext\leveltemplateid301\'01\uc0\u8226 ;}{\levelnumbers;}\fi-360\li720\lin720 }{\listname ;}\listid4}}
{\*\listoverridetable{\listoverride\listid1\listoverridecount0\ls1}{\listoverride\listid2\listoverridecount0\ls2}{\listoverride\listid3\listoverridecount0\ls3}{\listoverride\listid4\listoverridecount0\ls4}}
\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\deftab720
\pard\pardeftab720\sa321\partightenfactor0

\f0\b\fs48 \cf0 \expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Venus SAR Change Detection \'97 Handoff to Claude Code (2026-07-27)\
\pard\pardeftab720\sa240\partightenfactor0

\f0\b\fs28 \cf0 *** SUPERSEDED \'97 read notes/session_2026-07-27_claude_code.md first ***\
\pard\pardeftab720\sa240\partightenfactor0

\f1\b0\fs24 \cf0 Later the same day, several claims below were checked against the live archive and found wrong. Do not act on this note without reading the newer one.\
\'95 "Raw .xml/.txt fetches return empty content on this domain; suspect Cowork's fetch tool" \'97 wrong. The URL shape was wrong: labels live in a per-orbit subdirectory (fbidr_NNNN_vN/). Plain curl works. This server serves its "WEBPAGE UNAVAILABLE" page as the body of a 404, which reads as an outage.\
\'95 Gula Mons "C1 side confirmed good" \'97 wrong. A swath is only ~0.37\'b0 wide (\'b10.187\'b0 about the centreline), so 0.81\'b0 off means orbit 480 never covered it. Gula failed on both sides.\
\'95 "Incidence angle lives in linemeta.csv" \'97 it does not. That file has six columns (burst_counter, line_idx, p1, p2, firstpix_offset_lines, firstpix_offset_pixels). Incidence angle comes from the per-cycle desired look-angle profile (DLAP).\
\'95 The coverage-overlap tool under "Next step" should NOT be built as designed. Cycle 3 was flown as the stereo cycle, so the 10\'9620\'b0 incidence-angle difference from Cycle 1 is structural rather than avoidable, and the C1/C3 overlap footprint is already published by USGS as a georeferenced 75 m mosaic.\
\'95 Separately, stage4_geo.py maps its 512 columns across the along-track longitude drift instead of the 0.37\'b0 swath, making its longitude axis ~43x too wide. Treat everything in output/ as invalid.\
\pard\pardeftab720\sa240\partightenfactor0

\f1\b0\fs24 \cf0 Project directory: 
\f2\fs26 /Users/kt/venus-volcanism/
\f1\fs24  Pipeline: 
\f2\fs26 stage4_geo.py
\f1\fs24  (geographic resampling, C1-vs-C3 change detection)\
\pard\pardeftab720\sa298\partightenfactor0

\f0\b\fs36 \cf0 Where this stands\
\pard\pardeftab720\sa240\partightenfactor0

\f1\b0\fs24 \cf0 Original target (Maat Mons) was ruled out last session: Magellan's superior conjunction gap means Cycle 3 never imaged 177\'96215\'b0E, which contains all of Atla Regio. Full detail in 
\f2\fs26 notes/c3_coverage_findings.md
\f1\fs24 .\
This session checked all three alternative targets from the reading list \'97 
\f0\b all four candidates so far (including Maat) fail
\f1\b0 , each for a different reason. This is the key finding: single-target guessing isn't working, and a systematic coverage-overlap approach is needed before picking anything else.\
\pard\pardeftab720\sa298\partightenfactor0

\f0\b\fs36 \cf0 Candidate results (verified against live PDS4 XML labels)\
\pard\pardeftab720\sa280\partightenfactor0

\fs28 \cf0 1. Maat Mons (0.9\'b0N, 194.5\'b0E) \'97 FAILS, no C3\
\pard\pardeftab720\sa240\partightenfactor0

\f1\b0\fs24 \cf0 Superior conjunction, mid-June 1992: orbits 4985\'965163 never acquired. See 
\f2\fs26 notes/c3_coverage_findings.md
\f1\fs24  for full detail.\
\pard\pardeftab720\sa280\partightenfactor0

\f0\b\fs28 \cf0 2. Dione Regio \'97 Ushas Mons (24.3\'b0S, 324.6\'b0E) + Innini Mons (34.6\'b0S, 328.5\'b0E) \'97 FAILS, no usable C1\
\pard\pardeftab720\sa240\partightenfactor0

\fs24 \cf0 C3 side confirmed good:
\f1\b0 \
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls1\ilvl0\cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Ushas: orbit 
\f0\b 5687
\f1\b0 , left-look, 1992-09-05T22:41\'9622:55Z. Label lat/lon: 14.48\'b0N to -44.33\'b0S, 318.72\'b0E to 327.85\'b0E. Interpolated longitude at target latitude (-24.3\'b0): 
\f0\b 324.74\'b0E
\f1\b0  vs. target 324.6\'b0E (0.14\'b0 off).\
\ls1\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Innini: orbit 
\f0\b 5697
\f1\b0 , left-look, 1992-09-05. Label: 14.49\'b0N to -44.38\'b0S, 320.74\'b0E to 329.86\'b0E. Interpolated at -34.6\'b0: 
\f0\b 328.34\'b0E
\f1\b0  vs. target 328.5\'b0E (0.16\'b0 off).\
\ls1\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Both confirmed 
\f2\fs26 mission_phase_name = Mapping Cycle 3
\f1\fs24 .\
\pard\pardeftab720\sa240\partightenfactor0

\f0\b \cf0 C1 side fails.
\f1\b0  Swept every C1 orbit 2000\'962199 (both 
\f2\fs26 orbits_2000_to_2099
\f1\fs24  and 
\f2\fs26 orbits_2100_to_2199
\f1\fs24  PDS4 directories). Finding: the swath's 
\f3\i southern
\f1\i0  extent shrinks in discrete steps as the orbit number (and therefore longitude) increases toward Cycle 1's end:\

\itap1\trowd \taflags0 \trgaph108\trleft-108 \trbrdrt\brdrnil \trbrdrl\brdrnil \trbrdrr\brdrnil 
\clvertalc \clshdrawnil \clwWidth1220\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx2880
\clvertalc \clshdrawnil \clwWidth1700\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx5760
\clvertalc \clshdrawnil \clwWidth2554\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx8640
\pard\intbl\itap1\pardeftab720\qc\partightenfactor0

\f0\b \cf0 Orbit range\cell 
\pard\intbl\itap1\pardeftab720\qc\partightenfactor0
\cf0 Longitude (elon)\cell 
\pard\intbl\itap1\pardeftab720\qc\partightenfactor0
\cf0 Southern reach (elat)\cell \row

\itap1\trowd \taflags0 \trgaph108\trleft-108 \trbrdrl\brdrnil \trbrdrr\brdrnil 
\clvertalc \clshdrawnil \clwWidth1220\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx2880
\clvertalc \clshdrawnil \clwWidth1700\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx5760
\clvertalc \clshdrawnil \clwWidth2554\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx8640
\pard\intbl\itap1\pardeftab720\partightenfactor0

\f1\b0 \cf0 2000\'962054\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~305\'96315\'b0E\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~ -34\'b0S\cell \row

\itap1\trowd \taflags0 \trgaph108\trleft-108 \trbrdrl\brdrnil \trbrdrr\brdrnil 
\clvertalc \clshdrawnil \clwWidth1220\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx2880
\clvertalc \clshdrawnil \clwWidth1700\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx5760
\clvertalc \clshdrawnil \clwWidth2554\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx8640
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 2057\'962105\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~312\'96322\'b0E\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~ -14\'b0S\cell \row

\itap1\trowd \taflags0 \trgaph108\trleft-108 \trbrdrl\brdrnil \trbrdrr\brdrnil 
\clvertalc \clshdrawnil \clwWidth1220\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx2880
\clvertalc \clshdrawnil \clwWidth1700\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx5760
\clvertalc \clshdrawnil \clwWidth2554\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx8640
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 2108\'962147\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~319\'96328\'b0E\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~ +7\'b0N\cell \row

\itap1\trowd \taflags0 \trgaph108\trleft-108 \trbrdrl\brdrnil \trbrdrt\brdrnil \trbrdrr\brdrnil 
\clvertalc \clshdrawnil \clwWidth1220\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx2880
\clvertalc \clshdrawnil \clwWidth1700\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx5760
\clvertalc \clshdrawnil \clwWidth2554\clftsWidth3 \clmart10 \clmarl10 \clmarb10 \clmarr10 \clbrdrt\brdrnil \clbrdrl\brdrnil \clbrdrb\brdrnil \clbrdrr\brdrnil \clpadt20 \clpadl20 \clpadb20 \clpadr20 \gaph\cellx8640
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 2153+\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~328\'96331\'b0E\cell 
\pard\intbl\itap1\pardeftab720\partightenfactor0
\cf0 ~ +8\'969\'b0N (still degrading)\cell \lastrow\row
\pard\pardeftab720\sa240\partightenfactor0
\cf0 By the time the swath reaches 324\'96328\'b0E (the target longitude), it only covers down to about +7\'969\'b0N \'97 nowhere near the -24\'b0 / -34\'b0S needed. This looks like a real, monotonic mission effect (mapping geometry changing approaching the end of Cycle 1, ~mid-May 1991), not a random gap. Cycle 1 ends entirely at 
\f0\b orbit 2160
\f1\b0  (confirmed via 
\f2\fs26 mission_phase_name
\f1\fs24 , elon\uc0\u8776 330\'b0E, 1991-05-15); orbit 2170 is already Cycle 2.\
Confirmed no other C1 pass exists at this longitude \'97 each longitude is imaged once per cycle (~1789 orbits/rotation, Cycle 1 didn't wrap in this range).\
\pard\pardeftab720\sa280\partightenfactor0

\f0\b\fs28 \cf0 3. Tepev Mons, Bell Regio (29.8\'b0N, 45\'b0E) \'97 FAILS, no C1 at all\
\pard\pardeftab720\sa240\partightenfactor0

\fs24 \cf0 C3 side confirmed good:
\f1\b0  orbit 
\f0\b 4337
\f1\b0 , left-look (v3 label), 1992-03-06. Label: 73.04\'b0N to 25.59\'b0N, 39.79\'b0E to 45.37\'b0E. Interpolated at 29.8\'b0N: 
\f0\b 44.88\'b0E
\f1\b0  vs. target 45\'b0E (0.12\'b0 off \'97 best match found all session).\

\f0\b C1 side: no data exists at this longitude, period.
\f1\b0  Cycle 1 started ~orbit 1 (Sept 1990) near lon 259\'b0E, wrapped through 0\'b0/360\'b0, and ended at orbit 2160 (lon ~330\'b0E, May 1991) \'97 confirmed via direct probing (see Dione Regio section). Working backward from that arc, Cycle 1 should have crossed 45\'b0E around orbit ~670\'96676 (~Oct 25 1990). Checked directly:\
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls2\ilvl0\cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Orbit 670/672/674/676 (Cycle 1, left-look, Oct 25 1990): longitude only reaches ~35\'9643\'b0E, not quite 45\'b0E.\
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls2\ilvl0
\f0\b \cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Orbits 677\'96786 are entirely missing from the archive
\f1\b0  (a real ~2-week gap, Oct 26 \'96 Nov 10, 1990) \'97 confirmed via directory listing (
\f2\fs26 orbits_0700_to_0799
\f1\fs24  only contains orbits 787\'96799).\
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls2\ilvl0\cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Orbit 787 (first one after the gap, Nov 10 1990) already starts at lon 
\f0\b 53.1\'b0E
\f1\b0  \'97 the gap jumps straight over 45\'b0E.\
\pard\pardeftab720\sa240\partightenfactor0
\cf0 So Tepev Mons at 45\'b0E was simply never imaged in Cycle 1. This is a different failure mode than Dione Regio (archive hole vs. swath shrinkage).\
\pard\pardeftab720\sa280\partightenfactor0

\f0\b\fs28 \cf0 4. Gula Mons (21.9\'b0N, 357.8\'b0E) \'97 FAILS, no C3 (archive ends too early)\
\pard\pardeftab720\sa240\partightenfactor0

\fs24 \cf0 C1 side confirmed good:
\f1\b0  orbit 
\f0\b 480
\f1\b0 , left-look, Cycle 1, 1990-09-29. Label: 89.35\'b0N to -51.54\'b0S, 354.31\'b0E to 361.29\'b0E (wraps 0\'b0). Interpolated at 21.9\'b0N: 
\f0\b 358.61\'b0E
\f1\b0  vs. target 357.8\'b0E (0.81\'b0 off).\

\f0\b C3 side fails:
\f1\b0  reaching 357.8\'b0E in Cycle 3 requires wrapping back around to orbit ~5874 (per the standard 0.201\'b0/orbit model). But 
\f0\b the entire F-BIDR archive stops at orbit ~5799
\f1\b0  \'97 confirmed directly: the archive's root 
\f2\fs26 data/
\f1\fs24  directory lists 
\f2\fs26 orbits_5700_to_5799
\f1\fs24  as the last orbit-range folder that exists; 
\f2\fs26 orbits_5800_to_5899
\f1\fs24  returns a 404 page. Cycle 3 (and the whole standard mapping mission) ended before wrapping back around to this longitude.\
\pard\pardeftab720\sa298\partightenfactor0

\f0\b\fs36 \cf0 Score: 4 candidates checked, 4 failures, 4 different causes\
\pard\pardeftab720\sa240\partightenfactor0

\f1\b0\fs24 \cf0 Superior conjunction (Maat) / swath shortening near cycle end (Dione Regio) / archive gap early in Cycle 1 (Tepev Mons) / archive ends before Cycle 3 wraps around (Gula Mons). This strongly suggests picking targets one at a time from a literature list is inefficient \'97 need to build the actual coverage map first.\
\pard\pardeftab720\sa298\partightenfactor0

\f0\b\fs36 \cf0 Next step: build a coverage-overlap tool\
\pard\pardeftab720\sa240\partightenfactor0

\fs24 \cf0 Goal:
\f1\b0  stop guessing targets; compute every lat/lon region where BOTH Cycle 1 and Cycle 3 have real, left-look, latitude-matched coverage, then cross-reference against known volcanic centers.\

\f0\b Design:
\f1\b0 \
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls3\ilvl0
\f0\b \cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	1	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Scrape the label geometry for every orbit in both cycles.
\f1\b0  For each orbit directory under 
\f2\fs26 https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data/
\f1\fs24 , fetch 
\f2\fs26 fbidr_NNNN_vN_eq.xml
\f1\fs24  (try v1, v2, v3, v4 \'97 versions vary) and pull: 
\f2\fs26 start_latitude
\f1\fs24 , 
\f2\fs26 stop_latitude
\f1\fs24 , 
\f2\fs26 start_longitude
\f1\fs24 , 
\f2\fs26 stop_longitude
\f1\fs24  (all under 
\f2\fs26 geom:Surface_Geometry_Start_Stop
\f1\fs24 ), 
\f2\fs26 start_date_time
\f1\fs24 , 
\f2\fs26 mgn:radar_look_direction
\f1\fs24 , 
\f2\fs26 mgn:mission_phase_name
\f1\fs24 . Use this to classify orbits into Cycle 1 / Cycle 2 / Cycle 3 automatically rather than assuming from orbit-number ranges (as this session discovered, orbit-number-based cycle boundaries are unreliable \'97 e.g. Cycle 1 ends exactly at orbit 2160, verified only by reading the field). In Claude Code this is a plain 
\f2\fs26 curl
\f1\fs24 /
\f2\fs26 requests
\f1\fs24  loop \'97 much simpler than the Chrome-JS workaround used this session (the standard web-fetch tool returns empty content for this domain's raw XML/text files for reasons never fully diagnosed \'97 plain HTML pages on the same domain fetch fine, but .xml/.txt did not, in Cowork's sandbox. Worth testing in Claude Code directly with curl/requests, since the issue may be specific to Cowork's fetch tool.)\
\ls3\ilvl0
\f0\b \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	2	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Model each orbit as a lat/lon strip
\f1\b0 , not a rectangle \'97 longitude varies with latitude within a single swath (confirmed repeatedly this session; always interpolate label start/stop, don't just average).\
\ls3\ilvl0
\f0\b \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	3	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Rasterize onto a coarse global grid
\f1\b0  (start at 1\'b0\'d71\'b0, refine later): mark cells covered by any Cycle 1 left-look orbit, and separately by any Cycle 3 left-look orbit.\
\ls3\ilvl0
\f0\b \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	4	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Intersect the two coverage grids.
\f1\b0  Every true/true cell is a location where the Sulcanese-style method is even possible.\
\ls3\ilvl0
\f0\b \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	5	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Attach orbit numbers to each covered cell
\f1\b0  so a target can go straight to download once chosen.\
\ls3\ilvl0
\f0\b \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	6	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Cross-reference against known volcanic centers
\f1\b0  (Bell Regio, Atla Regio outside the conjunction gap, Beta Regio, Themis Regio outside the 5300\'965599 transmitter gap, Sif Mons/Niobe Planitia per Sulcanese et al., USGS quadrangle maps) to prioritize which covered cells are worth pursuing.\
\pard\pardeftab720\sa298\partightenfactor0

\f0\b\fs36 \cf0 Known archive gaps/constraints to hard-code into the tool\
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls4\ilvl0
\f1\b0\fs24 \cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Cycle 3 superior conjunction: orbits 4985\'965163 don't exist (~177\'96215\'b0E at low latitude affected).\
\ls4\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Cycle 3 transmitter problem: orbits 5300\'965599 don't exist (~243\'96303\'b0E).\
\ls4\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Cycle 3 archive ends at orbit ~5799 (confirmed no 
\f2\fs26 orbits_5800_to_5899
\f1\fs24  directory) \'97 anything requiring C3 coverage east of ~332\'b0E (where Cycle 3 itself started, per orbit 2170's Cycle-2-start boundary logic \'97 needs re-deriving properly by the tool rather than assumed) is out.\
\ls4\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Cycle 1 archive gap: orbits 677\'96786 don't exist (~Oct 26\'96Nov 10 1990, covers roughly 43\'9653\'b0E at low-to-mid latitude).\
\ls4\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Cycle 1 southern-reach degrades in steps approaching orbit 2160 (Cycle 1's end) \'97 don't assume full pole-to-pole coverage near the end of the cycle; read the actual label extent per orbit.\
\ls4\ilvl0\kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Orbit label files aren't always 
\f2\fs26 _v1
\f1\fs24  \'97 check v1 through v4 (or list the orbit's directory contents first to get the exact version suffix).\
\pard\tx220\tx720\pardeftab720\li720\fi-720\partightenfactor0
\ls4\ilvl0
\f2\fs26 \cf0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 {\listtext	\uc0\u8226 	}\expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 _eq.xml
\f1\fs24  files are equirectangular-projection product labels; some orbit folders also have a 
\f2\fs26 _polar.xml
\f1\fs24  (polar-stereographic, near-pole only) \'97 not relevant to these targets but worth knowing the pattern exists.\
\pard\pardeftab720\sa298\partightenfactor0

\f0\b\fs36 \cf0 Reminder for whoever picks this up\
\pard\pardeftab720\sa240\partightenfactor0

\f1\b0\fs24 \cf0 Per the reading list: a 2026 Nature Astronomy paper argues Sulcanese et al.'s original C1-vs-C3 backscatter changes at Sif Mons may be incidence- angle artifacts rather than real volcanism (reply from Sulcanese defends the method). Whatever target eventually gets chosen, 
\f2\fs26 stage4_geo.py
\f1\fs24  needs to pull incidence angle from the linemeta.csv files (not just look direction) and treat morphological change (new flow outlines) as stronger evidence than brightness change alone.\
}