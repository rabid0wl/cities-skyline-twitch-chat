# Cities: Skylines 2 — Master City Planning Guide v3

*Source: https://cs2-master-guide.tiiny.site/ (signalforge.ro)*

Topics: Road hierarchy · Lane math · Zoning · Active transport · Transit · Services · Growth phases · Common mistakes

---

## 1. Road Hierarchy

The #1 cause of traffic death in CS2 is flat road networks. Use a strict 4-tier hierarchy to channel traffic efficiently.

| Tier | Role | Lanes |
|---|---|---|
| **Highway** | Cross-city. No zone access. Interchanges only. | 4–6 |
| **Arterial** | Connects districts. Roundabouts. Few intersections. | 4 |
| **Collector** | Feeds local to arterial. The workhorse. | 2 |
| **Local** | Zone access. Dead-ends OK. | 2 |

### Golden Rules

- **Never connect local roads directly to arterials or highways.** Traffic steps: Local → Collector → Arterial → Highway. Every skip = bottleneck.
- **No zoning on arterials.** Vehicles parking and turning left destroy throughput.
- **Minimize 4-way intersections.** Prefer T-intersections on collectors and roundabouts at arterial junctions.

### Intersection Geometry

- **4-way crossroads:** ~16 conflict points, traffic light required.
- **Staggered T-intersections:** ~3 conflict points each, no lights needed.

### One-Way Pair vs Single 4-Lane (Downtown Core)

- **Single 4-lane:** Left turns + parking = gridlock.
- **One-way pair (3 lanes each):** No left turns + zoneable gap between the two one-way streets = smooth flow.

---

## 2. Lane Mathematics

Match lane count to actual demand. Too few = congestion. Too many = wasted space and slow intersections.

### The Funnel Principle

Many small roads → few large. Highway (6L) ← Arterial (4L) ← Collector ← Local.

### The Formula

```
collector_lanes ≥ ceil(connected_locals × 0.3 to 0.5)
```

A 2-lane collector comfortably serves 4–6 local streets. Above 8, split into two collectors or upgrade to 4-lane.

### Road Capacity Reference Table

| Road Type | Lanes | Capacity | One-Way? | Bike? | Best For |
|---|---|---|---|---|---|
| Gravel/Small | 2 | ~100 | No | No | Dead-ends, rural |
| Basic 2-Lane | 2 | ~200 | No | Optional | Local residential |
| 2-Lane + Parking | 2+P | ~180 | No | No | Commercial streets |
| 2-Lane + Bike | 2+🚲 | ~200 | No | ✓ | Collector near transit |
| 3-Lane One-Way | 3→ | ~450 | Yes | Add 1 | Downtown pairs |
| 4-Lane | 4 | ~400 | No | ✓ | Arterials |
| 4-Lane + Median | 4+M | ~420 | No | ✓ | Best arterial |
| Highway 4-Lane | 4 | ~800 | N/A | No | Primary intercity |
| Highway 6-Lane | 6 | ~1200 | N/A | No | Heavy (upgrade only) |

**Don't overbuild.** 6-lane roads everywhere = longer pedestrian crossings, costlier upkeep, slower intersections. Start 2-lane, upgrade only when traffic overlay turns orange.

---

## 3. Zoning Strategy

Where you place zones determines 80% of your traffic patterns.

### District Layout (Self-Contained Cell)

- **Industrial:** Own ramp, cargo terminal, isolated from residential.
- **Office:** No noise, no freight. Buffer along arterial.
- **Commercial:** Between residential and office.
- **Residential:** Interior of cell, fed by locals and collectors.
- **Arterials:** No zoning at all.
- **Pedestrian paths:** Cut through blocks for walkability.

### Demand Ratios (Approximate)

| Type | Share |
|---|---|
| Residential | ~50% |
| Commercial | ~20% |
| Office | ~15% |
| Industrial | ~15% |

Always follow the demand bars in-game. Over-zoning any type creates abandoned buildings.

---

## 4. Paths & Bike Lanes

The most underrated traffic tool in CS2. Pedestrian paths and bike lanes can reduce car trips 25–35% — for essentially free.

### Pedestrian Path Rules

- **Cut through every superblock.** If a block of buildings is wider than 150m, put a path through the middle. Citizens will walk up to 500m on paths, but they won't walk 800m around a block to reach something 200m away as the crow flies.
- **Connect every residential area to its nearest commercial and transit stop via path.** Single highest-impact thing you can do for traffic after road hierarchy.
- **Use elevated pathways to cross arterials.** If a pedestrian has to wait at a traffic light on an arterial, many will drive instead. An elevated path removes the friction.

### Pedestrian Path Placement

- Through every superblock (>150m).
- Residential → Commercial shortcut.
- Residential → Bus/Metro stop ("last mile").
- Elevated over arterials.
- Along rivers and parks (recreation + shortcut).

### Bike Lane Placement

- **Arterials:** always separated bike lanes (high-speed, painted lines won't feel safe).
- **Collectors:** painted bike lanes work fine.
- **Local roads:** shared lane (slow, sparse traffic).
- **Pedestrian paths:** shared bike + ped.
- **Skip:** highways, and roads with no destination.

### Best Corridors

- **Bike:** Arterials (separated) + collectors connecting residential → transit stops.
- **Ped:** Through blocks + over arterials, connecting homes → shops & stops.
- **Avoid bikes on:** highways, and roads where they'd slow fast traffic.

**Impact:** A well-connected ped + bike network can reduce district car trips 25–35%. Often the difference between "needs road upgrade" and "roads are fine for 20 more years." Build paths first, widen roads last.

### Parking Strategy

- **Parking lanes REDUCE throughput** — parked cars entering/leaving traffic cause disruptions. Only use on low-volume commercial streets.
- **Near transit hubs:** NO parking roads. You want people arriving on foot, bike, or bus.
- **Residential local roads:** parking is fine.
- **Build parking garages at the edge of downtown** as "interceptors" — drivers park and walk the last 500m.

---

## 5. Public Transit

Transit prevents roads from getting congested. Plan it from day one — even before you unlock it.

### Hierarchy

| Mode | Range | Role |
|---|---|---|
| Walk | 0–500m | Home → bus stop |
| Bike | 1–3km | Feed into bus/metro |
| Bus | District-level | Foundation, 6–8 stops/loop |
| Metro | 2–8km | Cross-district |
| Train | 8km+ | Intercity |

Each layer feeds the next: Walk → Bike → Bus → Metro → Train.

### Buses — Foundation

Loops within districts, 6–8 stops max. Place stops where collectors meet locals. Use dedicated bus lanes on arterials. **Connect every bus stop to the ped path network** so riders can walk from homes to stops without touching a road.

### Transfer Hubs

Metro + bus + tram converge. Surround with high-density + office zoning (TOD). Add bike parking and ped paths radiating outward — these feeder networks determine how many people actually use the hub.

**Day-one prep:** Build ped paths connecting residential ↔ commercial before you unlock anything. Citizens walk 500m+ on paths, cutting car trips 15–20% for free.

---

## 6. Service Placement

Services have coverage radii. Maximize overlap while keeping vehicle travel short.

### Local Services (inside district, on collectors)

- Clinic
- School
- Fire
- Police

### City-Wide Services (on arterials / near transit hubs)

- **Hospital:** Arterial + highway access. Serves 3–4 districts.
- **University:** Near transit hub. Large footprint.
- **Landfill:** City edge, own road access. Downwind!
- **Water / Sewage:** Pumps UPSTREAM, sewage DOWNSTREAM.
- **Power:** Outside residential. Coal/gas near industry.

**Rule of thumb:** Local services (clinic, school, fire) → collectors inside districts. City-wide (hospital, university, police HQ) → arterials near transit. Polluting (landfill, power, sewage) → city edge with own roads.

---

## 7. Growth Phases

| Phase | Population | Focus |
|---|---|---|
| Village | 0–2k | Ped paths only |
| Town | 2–10k | Bus + bike lanes |
| Small City | 10–30k | Tram/Metro start |
| City | 30–80k | Full metro + TOD |
| Metropolis | 80k+ | Car-free core |

### Phase 1 — Village (0–2k)

- **Roads:** One 2-lane from highway, branch into 3–4 locals.
- **Active:** Ped paths between residential ↔ commercial from day 1.
- **Services:** Water, power, landfill, fire/police.

### Phase 2 — Town (2k–10k)

- **Roads:** First collectors + second highway ramp for industry.
- **Active:** Bike lanes on collectors. Expand ped network.
- **Transit:** First bus loop.
- **Services:** Clinic, school.

### Phase 3 — Small City (10k–30k)

- **Roads:** Full arterials, roundabouts, first one-way pair.
- **Active:** Separated bike lanes on arterials. Elevated ped bridges over arterials.
- **Transit:** 3–4 bus lines, first metro.
- **Services:** Hospital, high school, cargo terminal.

### Phase 4 — City (30k–80k)

- **Roads:** Ring road, grade separations.
- **Active:** Full bike network. Parking garages at downtown edge.
- **Transit:** Full metro + passenger rail + multi-modal hubs.
- **Services:** University, police HQ, incinerator.

### Phase 5 — Metropolis (80k+)

- **Roads:** Highway bypass.
- **Active:** Car-free downtown with ped-only zones. Comprehensive bike share.
- **Transit:** Regional rail, transit faster than driving in core.
- **Services:** Everything distributed.

---

## 8. Common Mistakes — The 6 Deadly Sins

1. **Flat grid — all same roads.** Every road = same capacity → gridlock everywhere.
2. **Zoning on arterials.** Cars park/turn on throughput roads → disaster.
3. **6-lane everything.** Wide crossings, expensive, slower intersections. Start 2-lane, upgrade only when needed.
4. **No pedestrian paths.** A home and shop 200m apart will drive 800m around a block. A single ped path fixes this instantly.
5. **Trucks through housing.** Trucks destroy residential peace + clog roads. Give industry its own road network + ramp.
6. **Transit as afterthought.** Dense district with no space left = demolish to retrofit. Reserve 12-cell corridors from the start.

### Bonus Sin: Water Pump Downstream of Sewage

Polluted water → sick citizens → death spiral.

**Correct:** Pump UPSTREAM, sewage DOWNSTREAM. As far apart as possible.

---

## Closing Principle

Grow one district at a time. Make it work — roads, zones, paths, transit, services — then expand. Each new district is a self-sufficient cell connecting at 1–2 points.
