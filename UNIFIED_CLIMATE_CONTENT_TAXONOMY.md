# Unified Climate Content & Media Sustainability Taxonomy (UCCMST v1.0)

**Source Corpus:** *Climate Content – RHU Hackathon* NotebookLM (`43 sources` · `4 Studio briefings` · `34+ cited industry & academic institutions`)

---

## 1. Why a Unified Taxonomy Is Needed

Across the 43 sources in the *Climate Content – RHU Hackathon* notebook, classification frameworks have evolved inside **three disconnected silos**:

1. **Screen & Broadcast Taxonomies** (*BAFTA albert CAP & Subtitles, BARB/TRP AdvantEdge 2026, Good Energy Climate Lens™ & Climate Reality Check, USC Norman Lear Center Scripted & Unscripted, Climate Spring, Harmony Labs/SEA/PGA, All3Media*)—strong on narrative depth and TV topics, but split between subjective producer self-reports and dialogue-only keyword scans that miss visual placement and the **88–92% causal attribution gap** (only 10% of extreme weather, 12% of fossil fuel, and 8% of household solution mentions in 37,453 scripts link to climate keywords).
2. **Multi-Platform Publishing, CMS & Commercial Taxonomies** (*Immediate Media's Fabric/Elvis/Iconik Faceted Architecture, Intentional vs. Contributory +15% KPI Tagging, AI Content Checker Directives, ITV/System1 Greenprint, Sport Positive*)—strong on orthogonal metadata governance, hobby co-benefits, and everyday editorial formats (recipes, gardening guides, historical features, TV listings, ads), which screen-only models like the 5-axis UIT-CCS omit.
3. **Audience Psychographics, Behavioural Science & Impact Evaluation** (*More in Common British Seven Segments 2020 & 2026, Yale Six Americas, Potential Energy Four Human Stories, Immediate Comprehension × Sentiment Lexicon, BIT EAST & Carbon Impact Matrix, Stockholm Resilience Centre 9 Planetary Boundaries & Equaliser, Responsible Media Forum, Gates Foundation, Rare Entertainment Lab, Ipsos/CAST, OKRE*)—essential for bridging the **Airtime-vs.-Emissions Mismatch** (where low-impact recycling/waste dominates airtime while high-impact energy, diet, transport, and finance are under-represented) and measuring downstream **Brainprint**.

> **Core Architectural Breakthrough (Resolving the BARB/TRP 2026 Audit Tension):** TRP Research's March 2026 feasibility study for BARB demonstrated that mixing *objective content presence/topics* with *subjective tone/intent* breaks cross-broadcaster comparability. **UCCMST v1.0** resolves this by adopting Immediate Media's **Single-Responsibility Faceted Design** across **Three Structural Planes** and **Eight Orthogonal Facets**:
> - **Plane A (Container, Provenance & Footprint):** What media object this is, how its metadata was verified, and whether off-screen production is decarbonised.
> - **Plane B (Objective Content Core):** Auditable currency-grade coding of *Integration Depth* (`D-1` to `D4` + 5 boolean checks) and *20 Harmonised Topics* (`T01`–`T20`) weighted by real-world carbon/biosphere impact.
> - **Plane C (Strategic Framing, Audience & Brainprint Impact):** Creative narrative mechanics, psychological value frames, Green/Amber/Red lexicon rules, psychographic segment alignment, and 4-level impact measurement.

```mermaid
flowchart TD
    subgraph P1["Plane A: Container, Provenance & Footprint"]
        F1["Facet 1: Media & Editorial Container (Vertical, Format, Editorial Type, Intent, Channel)"]
        F2["Facet 2: Provenance & Off-Screen Footprint (Verification Source, albert/SPARK/ESG Tier)"]
    end

    subgraph P2["Plane B: Objective Content Core (Currency & CMS Audit Layer)"]
        F3["Facet 3: Integration Depth & Boolean Checks (Levels D-1 to D4 + Reality Check & Attribution)"]
        F4["Facet 4: 20 Harmonised Topics across 6 L1 Domains (Weighted by Carbon & Planetary Impact)"]
    end

    subgraph P3["Plane C: Narrative Strategy, Audience & Brainprint Impact"]
        F5["Facet 5: Narrative Mechanics (Temporal Horizon H0-H4, Systemic Mode M0-M4, Media Role)"]
        F6["Facet 6: Framing, Behavioural Levers & Lexicon (5 Value Frames, EAST/SRC, Green/Amber/Red Terms)"]
        F7["Facet 7: Audience Alignment (4 Macro-Tiers x UK 7 Segments x Six Americas x Ipsos Stance)"]
        F8["Facet 8: Multi-Level Brainprint Impact (7 Evaluation Methods x 4 Outcome Levels)"]
    end

    P1 --> P2
    P2 --> P3
```

---

## 2. Plane A — Container, Provenance & Off-Screen Footprint

### Facet 1: Media & Editorial Container (`container`)
Separates *what the media object is* and *where it is distributed* from *what it is about* (Immediate Media Design Principles #1, #4, #5; UIT-CCS Axis V; Rahmani et al. 2025).

| Sub-Facet | Controlled Vocabulary Values | Source Lineage |
| :--- | :--- | :--- |
| **1.1 Media Vertical (`L1`)** | `Scripted_Screen` · `Unscripted_Screen` · `News_Current_Affairs` · `Publishing_Print_Digital` · `Audio_Podcast` · `Commercial_Advertising` · `Sports_Live_Event` | UIT-CCS Axis V, BAFTA albert Genres, Immediate Media, Greenprint (#40), Sport Positive (#7) |
| **1.2 Content / Genre Format (`L2`)** | **Screen Scripted:** `Continuing_Drama_Soap`, `Procedural_Medical_Crime`, `Serialized_Drama`, `Comedy_Sitcom`, `SciFi_Speculative`, `Feature_Film`, `Childrens_Animation_Live`<br>**Screen Unscripted (Lear 17 consolidated):** `Home_Property_Retrofit`, `Food_Cooking_Show`, `Natural_History_Wildlife`, `Docuseries_Observational`, `Reality_Competition_Game`, `Talk_Entertainment_Satire`, `Daytime_Magazine_Lifestyle`<br>**Publishing / Digital Objects (Immediate 19):** `Story_Article`, `Recipe`, `Meal_Plan`, `Plant_Record`, `Product_Review`, `Entertainment_Review`, `Broadcast_Listing`, `Collection_Feature`, `Quiz_Puzzle`, `Glossary_Item`, `UGC`<br>**Commercial / Social:** `TV_Video_Ad`, `Companion_Social_Reel`, `Sponsored_Partnership` | BAFTA albert Annual Review (#4), USC Lear *Climate Unscripted* (#14), Immediate *Existing Taxonomies* (#24), Rare Multiplatform (#1, #35, #37) |
| **1.3 Editorial Approach (`editorial_type`)** | `Narrative_Storytelling` · `Observational_Factual` · `Investigative_Analysis` · `Explainer_QA` · `How_To_Instructional` · `Guide_Recommendation` · `Opinion_Column` · `Interview_Profile` · `Listicle_Roundup` · `Historical_Timeline` · `Satire_Sketch` | Immediate Media 13 Editorial Types (#24), RMF Modes (#26) |
| **1.4 Intervention Intent (`intent_origin`)** | • `Entertainment_First` — Commercial entertainment or passion/lifestyle content whose primary contract with audiences is enjoyment/utility, embedding climate reality or norms organically.<br>• `Education_Campaign_First` — Commissioned edutainment, PSA, issue documentary, or badged campaign (*Planet Friendlier*, *Make a Metre Matter*, *Great Big Green Week*, *Sky Zero*). | Rahmani, Montano, Groves & Green 77-RCT Meta-Analysis (#41), Immediate Tagging (#22) |
| **1.5 Distribution Channel (`channel`)** | **Owned (`L1`):** `Linear_Broadcast`, `BVOD_SVOD_Streaming`, `Owned_Web_App`, `Print_Magazine_Bookazine`, `Newsletter_Email`, `Live_Event`<br>**Third-Party (`L1`):** `Social_Short_Video` (TikTok/Reels/Shorts), `Video_Longform` (YouTube), `News_Aggregators` (Apple News/Discover), `Podcast_Platforms` | Immediate Dist Channels (#24), BARB Linear/VOD (#6) |

---

### Facet 2: Coding Provenance & Off-Screen Production Integrity (`governance_footprint`)
Tracks **how the content tag was verified** alongside **Footprint-to-Brainprint alignment** so high-emission productions or unverified green claims are transparent.

| Sub-Facet | Controlled Vocabulary Values | Operational Rule & Lineage |
| :--- | :--- | :--- |
| **2.1 Metadata Provenance (`data_source`)** | • `SRC_PRE`: Pre-production self-report (CAP / commissioning brief)<br>• `SRC_POST`: Post-production self-report (as-delivered CAP)<br>• `SRC_PRE_POST`: Harmonised pre- + post-production agreement<br>• `SRC_AUTO_NLP`: Automated script/subtitle/CMS AI keyword & classifier scan<br>• `SRC_VERIFIED_HYBRID`: **Gold Standard** — Transcript/AI scan + human visual/broadcast verification | BARB / TRP Research AdvantEdge Field 3 (#6), Immediate Curated + AI Automation Principle #8 (#24) |
| **2.2 Off-Screen Footprint Standard (`production_standard`)** | • `ALBERT_CERTIFIED`: Completed BAFTA albert Carbon Calculator + Carbon Action Plan<br>• `ACCELERATE_DEEP_DECARB`: Zero-offsetting deep decarbonisation across Travel, Energy, Materials, Culture, Data<br>• `SPARK_CLEAN_POWER`: Clean temporary power roadmap compliant (grid/battery/hydrogen/HVO transition)<br>• `STUDIO_STANDARD`: Facility scored on Climate, Circularity, Nature, People, Management, Data<br>• `GREEN_RIDER`: Talent/contractual sustainability clauses adopted<br>• `SEA_PGA_ALIGNED`: US Sustainable Entertainment Alliance Scope 1–3 aligned<br>• `PUBLISHING_ESG_AUDITED`: Audited via GoodIQ ESG Media Index (`Elite`, `Trusted`, `Moderate`, `ESG_Risk`) + recyclable covermounts<br>• `UNVERIFIED_NA`: Retrospective archive item or non-footprinted asset | BAFTA albert (#3, #5), UIT-CCS Container C (#39), Reality of Change Pillar 1 (#39), Immediate Portfolio (#21, #22) |

---

## 3. Plane B — Objective Content Core (Currency & CMS Audit Layer)

### Facet 3: Integration Depth & Structural Boolean Checks (`integration_depth`)
Unifies **UIT-CCS Axis I**, **Good Energy Climate Lens™**, **BAFTA albert CAP Q1–Q3**, **BARB AdvantEdge Field 1**, **Responsible Media Forum (Silencing/Amplifying/Normalising)**, and **Immediate Media's Two-Tier KPI Tagging** into a single **6-level ordinal scale (`D-1` to `D4`)** paired with **5 orthogonal boolean flags**.

| Code | Depth Level | Operational Definition (Screen, Publishing & Commercial) | Direct Equivalence Mapping |
| :--- | :--- | :--- | :--- |
| **`D-1`** | **Harmful High-Carbon Glamorisation** | Uncritically glamorises high-emission excess (e.g., aspirational private jets, throwaway fast-consumption) or amplifies fringe climate denial without context. | RMF *Amplifying* (#26); BIT *Avoid #9* (#42) |
| **`D0`** | **Absent / Climate Silencing** | Contemporary or future world with zero visual, verbal, or contextual acknowledgement of climate, nature, or sustainable living. | UIT-CCS *Level 0*; BARB *No references*; RMF *Silencing* |
| **`D1`** | **Ambient Visual / Planet & Nature Placement** | Silent visual normalisation in props, set dressing, wardrobe, or landscape (rooftop solar, EVs, heat pumps, induction hobs, reusable cups, wildlife-friendly gardens, heatwave haze) with **no explicit dialogue/copy**. | Climate Lens *Tier 1*; UIT-CCS *Level 1*; CAP *Q2 Visual*; Greenprint *Green Backgrounding* (#40); *Nature Placement* (#36) |
| **`D2`** | **Incidental Mention / Contributory Nudge** | Passing line of dialogue, joke, background commentary, or embedded practical nudge inside non-climate content (e.g., recipe air-fryer/lid-on-pan/leftover tip box, peat-free note, rail travel option, WRAP link). | Climate Lens *Tier 2*; UIT-CCS *Level 2*; CAP/BARB *Mentioned in passing*; **Immediate Tag Type 2 (*Sustainable Contributions*)** (#22) |
| **`D3`** | **World Setting / Secondary Subplot** | Story setting is visibly structured by climate impacts/solutions OR sustainability forms a dedicated B-story, recurring strand, or short magazine/unscripted segment (~10–40% duration). | Climate Lens *Tier 3*; UIT-CCS *Level 3*; CAP/BARB *Sub-plot, secondary storyline or short item* |
| **`D4`** | **Character & Plot Engine / Intentional Focus** | Central protagonist motivation, dramatic conflict, or primary editorial proposition/headline/campaign revolves around climate, nature, or transition (>40% duration or primary topic). | Climate Lens *Tier 4*; UIT-CCS *Level 4*; CAP/BARB *Main editorial focus*; **Immediate Tag Type 1 (*Intentional Climate-Focused*)** (#22) |

#### Five Mandatory Orthogonal Boolean Flags (`structural_checks`)
1. `passes_climate_reality_check` (`true`/`false`): **(1)** Climate change exists in the story world **AND (2)** at least one character/voice knows it (*Good Energy & Ziya Tong*).
2. `explicit_causal_attribution` (`true`/`false`): Explicitly connects extreme weather, fossil fuel extraction, or household solutions to climate change/emissions—directly tracking closure of the **USC Lear Center 88–92% Attribution Gap** (#17).
3. `avoids_unsustainable_normalisation` (`true`/`false`): Deliberate editorial/production choice to edit out gratuitous high-carbon defaults ("Take Out the Bad" — *BAFTA CAP Q3*, *Planet Placement* #34, *BIT Principle #1* #42).
4. `critiques_unsustainable_behaviour` (`true`/`false`): Deliberately negative, critical, or satirical portrayal of wasteful/high-carbon lifestyles or corporate obstruction (*BARB Topic 19* #6).
5. `has_companion_cta_or_multiplatform_hook` (`true`/`false`): Includes on-screen/on-page signposting, QR code, resource hub, or companion social creator reel (*BAFTA CAP Audience Legacy*; *Rare Multiplatform Persistence* #1, #35, #37).

---

### Facet 4: Harmonised Thematic & Planetary Topic Hierarchy (`thematic_topics`)
Consolidates **BARB/TRP's 19 Harmonised Topics (#6)**, **BAFTA albert's 14 CAP Topics (#4, #9)**, **albert's 5 IPCC Subtitle Categories (#2)**, **USC Lear Scripted & Unscripted Clusters (#14, #17)**, **Stockholm Resilience Centre's 9 Planetary Boundaries (#33)**, and **Immediate Media's Brand Directives (#20, #22)** into **6 L1 Domains** and **20 Canonical L2 Topics**—each tagged with its **Real-World Mitigation / Biosphere Impact Weight** (*Ivanova et al. / Ipsos #31 / BIT #42*).

| L1 Domain | Code & L2 Canonical Topic | BARB / TRP (19) | BAFTA CAP (14) & 2023 Share | IPCC Subtitles (5) / Planetary Boundary (9) | Exemplar L3 Concepts, Props & Editorial Directives | Impact Tier |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Energy, Built Environment & Mobility** | **`T01` Electricity & Clean Energy Systems** | Electricity / Energy Systems | Electricity / Energy systems (`7.7%`) | *Energy* · Climate Change | Solar panels, wind farms, grid upgrades (*Great Grid Upgrade*), green tariffs, smart meters, battery storage | **High Mitigation** |
| | **`T02` Buildings, Retrofit & Cooking Energy** | Buildings | Buildings (`4.3%`) | *Energy* · Climate Change | Heat pumps, home insulation, induction hobs, green urban design, *Good Food*: air fryer/slow cooker/microwave over oven, lid-on-pan | **High Mitigation** |
| | **`T03` Transport & Sustainable Mobility** | Transport | Transport (`8.2%`) | *Travel* · Climate Change | EVs, hybrids, rail travel (*I Came by Train*), cycling/walking, public transit, flight reduction / UK staycations | **High Mitigation** |
| **2. Food, Land & Living Nature** | **`T04` Food Systems, Diet & Culinary Waste** | Food / Agriculture / Land Use *(Diet/Food)* | Food, agriculture, land use (`15.5%` combined) | *Food* · Climate & Land | Plant-based/vegan/herbivore dishes, meat reduction, seasonal/local produce, accurate portions, no-peel prep, storage/freezing/leftover swaps | **High Mitigation** |
| | **`T05` Regenerative Farming, Soil & Land Use** | Food / Agriculture / Land Use *(Land)* | Food, agriculture, land use (`15.5%` combined) | *Food* · Land-System & N/P Flows | Regenerative agriculture, agroforestry, soil carbon, *Gardeners' World*: **peat-free compost**, organic/wildlife-friendly pest control, monocropping | **High Mitigation & Biosphere** |
| | **`T06` Biodiversity, Wildlife & Ecosystem Loss** | Biodiversity / Nature Loss | Nature / Biodiversity (`13.5%`) | *Environment* · Biosphere & Oceans | UK & global species decline, pollinators, marine/coral conservation, deforestation, rewilding, native plants | **Biosphere Critical** |
| | **`T07` Human Connection & Access to Nature** | Connection to Natural World | *(Added in CAP 2.0)* | *Environment* · Biosphere Integrity | *Make a Metre Matter*, wildlife gardens, urban green space, forest schools, everyday native birdsong & flora (*Nature Placement*) | **Enabling Cultural** |
| **3. Circularity, Consumption & Pollution** | **`T08` Waste, Repair & Circular Resources** | Waste management / Reduced consumption | Waste management / Reduced consumption (`11.6%`) | *Resources* · Novel Entities | Repair, upcycling, second-hand/thrift, home composting, ditching cling-film/single-use plastics, recycling *(Monitor over-indexing!)* | **Low–Mod (Entry Point)** |
| | **`T09` Consumer Behaviour & Ethical Purchases** | Consumer behaviour and purchases | Consumer behaviour & purchases (`8.3%`) | *Resources* · Novel Entities | Durable/repairable tools (*GW Green Awards*), sustainable fashion, handmade/local gifting, verified eco-labels | **Moderate** |
| | **`T10` Air, Water, Soil & Chemical Pollution** | Pollution | *(Added in CAP 2.0)* | *Environment* · Novel Entities, Freshwater, Aerosols | River/sewage & ocean pollution (*River Action*), urban air particulates, pesticide runoff, microplastics, toxic industrial contamination | **Health & Biosphere Critical** |
| **4. Industry, Economy & Tech** | **`T11` Extractive Industries & Fossil Fuels** | Industry | Industry (`3.7%`) | *Energy* · Climate & Ocean Acidification | Oil/gas drilling, coal mining/pollution, fracking, pipelines, cement/steel/petrochemicals, corporate greenwashing | **Systemic High** |
| | **`T12` Finance, Green Jobs & Just Economy** | Finance / Investment / Economy / Jobs | Finance, investment, economy, jobs (`2.7%`) | *Environment* · Systemic Driver | Green pensions & banking, net-zero workforce & reskilling, household energy/insurance cost fairness, community-owned enterprises | **Systemic High** |
| | **`T13` Green Technology & Innovation** | Technology | Technology (`4.5%`) | *Energy / Food* · Systemic Enabler | Clean-tech R&D, grid-scale batteries, green hydrogen, carbon capture, vertical farming, circular materials innovation | **Enabling Systemic** |
| **5. Science, Impacts, Health & Adaptation** | **`T14` Climate Science & Planetary Systems** | Science of Climate Change | *(Added in CAP 2.0)* | *Environment* · All 9 Boundaries | Greenhouse effect, carbon cycle, tipping points, melting glaciers/ice caps, historical climate shifts (*History Extra* Little Ice Age) | **Foundational Literacy** |
| | **`T15` Extreme Weather & Physical Impacts** | Extreme weather and impact | Extreme weather & adaptation (`6.5%` combined) | *Environment* · Climate & Freshwater | Heatwaves, floods, wildfires, droughts, hurricanes, typhoons, storm surges, sea-level rise, crop failure | **Physical Risk** |
| | **`T16` Climate Adaptation & Resilience** | Adaptations to changes | Extreme weather & adaptation (`6.5%` combined) | *Environment* · Climate & Freshwater | Community cooling centres, flood defences, drought-tolerant gardens, early-warning & ER heat preparedness (*Grey's Anatomy*) | **Adaptation Critical** |
| | **`T17` Climate-Linked Health & Wellbeing** | Health and wellbeing | Health and wellbeing (`7.6%`) | *Environment* · Aerosols & Climate | Heatstroke, air-pollution asthma, vector-borne disease, **climate/eco-anxiety**, mental health benefits of nature & active travel | **Human Wellbeing** |
| **6. Governance, Justice & Norms** | **`T18` Policy, Law & Civic Participation** | Policy / Civic participation | Policy / Civic participation (`2.1%`) | *Environment* · Systemic Governance | Climate legislation, net-zero policy debates, environmental litigation, citizen assemblies, local clean-ups, collective advocacy | **Systemic High** |
| | **`T19` Climate Justice, Equity & Stewardship** | Climate Justice and Inequality | *(Added in CAP 2.0)* | *Environment* · Global Justice | Frontline/vulnerable communities, Indigenous land stewardship, climate migration/refugees, colonial resource history, intergenerational care | **Systemic Equity** |
| | **`T20` High-Carbon Excess & Misinformation Critique** | Unsustainable behaviours *(+ Other)* | Other (`3.9%`) | Cross-cutting Norm Deconstruction | Deliberately negative/satirical depictions of private-jet luxury, throwaway excess, greenwashing, or climate disinformation (*Ipsos Role 4*) | **Norm Deconstruction** |

---

## 4. Plane C — Narrative Strategy, Audience Psychographics & Impact

### Facet 5: Narrative Architecture & Theory of Change (`narrative_mechanics`)
- **5.1 Temporal Horizon (`temporal_horizon`)**: `H0_Historical_Ecological_Past` (*History Extra*) · `H1_Present_Justice_Accountability` (*Climate Spring Now*) · `H2_Journey_And_Transition` (*Next Decades*) · `H3_Regenerative_Worldbuilding` (*Near Future*) · `H4_Dystopian_Cautionary_Future` *(Doomism monitor)*.
- **5.2 Systemic Change Mode (`systemic_mode`)**: `M0_Everyday_Practitioner_Host` (*Lifestyle/Unscripted/Soap*) · `M1_Revolutionary_Outsider` · `M2_Evolutionary_Insider` · `M3_Restorative_Steward` · `M4_Reformative_Civic_Adaptor` (*Harmony Labs/SEA/PGA*).
- **5.3 Media Functional Role (`media_role`)**: `Agenda_Setting` · `Carbon_Literacy_Education` · `Everyday_Social_Norming` · `Holding_Power_To_Account` · `Countering_Misinformation` · `Inspiring_Wonder_And_Efficacy` · `Multiplatform_Campaigning`.

### Facet 6: Psychological Framing, Behavioural Levers & Lexicon (`framing_and_lexicon`)
- **6.1 Core Human Value Frame (`value_frame`)**: `F1_Love_Protection_Place` · `F2_Health_Wellbeing` · `F3_Money_Thrift_Fairness` · `F4_Power_Autonomy_Security` · `F5_Joy_Craft_Passion`.
- **6.2 Emotional Tone (`tone_balance`)**: `Solutions_And_Pride_Led` · `Balanced_70_30_Issue_To_Action` · `Matter_Of_Fact_Normalised` · `Unresolved_Alarm_Or_Guilt`.
- **6.3 Behavioural Levers (`behavioural_levers`)**: `Dynamic_Social_Norms` · `In_Group_Character_Identification` · `Procedural_How_To_Efficacy` · `Timely_Habit_Discontinuity` · `Narrative_Transportation_And_Humour` · `SRC_9_Slider_Equaliser` (`Reliable`, `Relatable`, `Relevant`).
- **6.4 Controlled Editorial Lexicon Tier (`lexicon_tier`)**:
  - **GREEN (Use Freely — High Comprehension + Positive Sentiment):** `locally sourced`, `protecting nature`, `nature-friendly`, `seasonal`, `reducing food waste`, `recyclable`, `renewable energy`, `energy-saving`, `peat-free`, `reduce CO2`, `reusable`.
  - **AMBER (Ground with Proof — 83% Suspect Corporate Greenwash):** `sustainable` / `sustainability`, `eco-friendly`, `green`, `plant-based`, `biodiversity`, `regenerative`, `carbon footprint`.
  - **RED (Avoid Unexplained — Low Comprehension or Politicized):** `circular economy` (19%), `carbon offsetting`, `net zero` (polarizing slogan), `carbon calories` (57%), `eco-conscious`, `greenhouse gas mitigation`.

### Facet 7: Cross-Walked Audience Segmentation (`audience_alignment`)

| Unified Audience Macro-Tier | UK Seven Segments 2025/26 *(Share)* | UK 2020 Equivalent | US Six Americas | Harmony Labs Quadrant | Ipsos Screen Stance | Media Diet & Optimal Taxonomy Profile |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`A1` High-Conviction Vanguard** | **Progressive Activists** (`12%`) | Progressive Activists (`13%`) | Alarmed (`33%`) | *People Power* | Actively Supportive (`72%` pool) | *History Extra*, C4/BBC factual, docs, satire. Responds to `D4`, `T11/T18/T19`, `H1` Justice, `M1` Revolutionary. |
| **`A2` Mainstream Pragmatic Majority** | **Incrementalist Left** (`21%`) & **Established Liberals** (`9%`) | Civic Pragmatists (`13%`) & Established Liberals (`12%`) | Concerned (`25%`) | *People Power* / *If You Say So* | Actively Supportive (`72%` pool) | *Radio Times* (`31%` Inc. Left), *olive* (`33%` Est. Lib), *Good Food*, *Gardeners' World*, BBC/ITV drama. Responds to `D2–D4`, `H2` Transition, `F1/F2/F5`, dynamic norms. |
| **`A3` Persuadable Local & Cost-Conscious Middle** | **Rooted Patriots** (`20%`) & **Traditional Conservatives** (`8%`) | Loyal Nationals (`17%`) & Backbone Conservatives (`15%`) | Cautious (`17%`) | *Tough Cookies* | Conditional / Neutral (`22%`) | ITV/BBC soaps, daytime, wildlife/countryside, *Good Food* (`17%` Rooted Patriots). Lead with `F3` Money/Thrift, `F1` British Nature/Local Pride, `F4` Energy Security; `GREEN` lexicon. |
| **`A4` Sceptical, Anti-Establishment & Disengaged** | **Sceptical Scrollers** (`10%`) & **Dissenting Disruptors** (`20%`) | Disengaged Battlers (`12%`) & Disengaged Traditionalists (`18%`) | Disengaged (`5%`), Doubtful (`10%`), Dismissive (`9%`) | *Don't Tread On Me* | Conditional (`22%`) to Unsupportive (`6%`) | Social video, sport, *Top Gear* (`17%` Scrollers, `21%` Disruptors). Avoid `RED` jargon ("Net Zero" mandates); use `D1–D2` ambient placement, EV tech (`T03/T13`), savings (`F3`), humour. |

### Facet 8: Multi-Level Brainprint Impact (`impact_measurement`)
- **Evaluation Methods:** `Content_Supply_Metadata_Audit` · `BARB_AdvantEdge_Currency_Reach` · `System1_Emotional_Creative_Test` · `Pre_Post_Audience_Survey` · `Causal_RCT_With_Propensity_Transportation` · `Implicit_Reaction_Time_Test` · `Digital_Search_And_Action_Trail`.
- **Outcome Levels:** `L1_Individual_Minds` → `L2_Individual_Behaviours` *(15–20d+ persistence with multiplatform hooks)* → `L3_Community_Norms` → `L4_Systemic_Structures`.
