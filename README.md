# Solar-aware EV depot charging

**12 vehicles · 462 kWh delivered · 79 kW lower peak**

When several vehicles plug in before work, charging them immediately can create a larger peak than the building itself. This Python scheduler moves charging within each vehicle's parking window to minimize the highest hourly grid import.

![Hourly grid imports with immediate and optimized charging](peak.svg)

| Synthetic one-day depot | Immediate | Optimized |
| --- | ---: | ---: |
| Peak hourly import | 170 kW | 91 kW |
| Requested AC energy delivered | 462 kWh | 462 kWh |
| Departures served | 12/12 | 12/12 |

The **46.5% reduction** applies to the included synthetic example. It measures peak power, not energy savings or a reduction in electricity bills.

## Reproduce the result

Use Python 3.10+ with the standard library. From the repository root, run

~~~sh
python depot.py --out dispatch.csv
python -m unittest -v test_depot
~~~

Choose a new output filename each time. Compare the result with [example.csv](example.csv). To use your own data, run `python depot.py --data my_folder --out new.csv` with these two files in that folder.

- [site.csv](site.csv) contains one row per consecutive hour starting at hour 0. Use nonnegative integer kW for building demand excluding EVs and available solar generation.
- [fleet.csv](fleet.csv) specifies a unique session ID, arrival hour (inclusive), departure hour (exclusive), required AC energy in kWh and maximum charger power in kW. Use whole numbers. A session from 6 to 9 can charge during hours 6, 7 and 8.
- Output columns show hourly grid imports for both strategies and the optimized power of each EV. Sum a vehicle column to check its delivered kWh over one-hour slots.

## Why 91 kW is optimal

The sample fleet parks within hours 6 through 19. In that window the building needs 804 kWh after solar. Add 462 kWh for vehicles and divide by 14 hours. Rounding the average up gives a lower bound of 91 kW. The schedule reaches it.

For arbitrary inputs, the solver searches integer peak limits between the non-EV peak and the immediate-charging peak. Each candidate becomes a maximum-flow problem.

1. Each vehicle needs a flow equal to its requested energy.
2. Vehicle-to-hour edges exist only while parked, with capacity equal to the charger limit for one hour.
3. Each hour accepts up to the proposed grid limit plus solar minus building demand. Reverse edges let the solver move earlier assignments.
4. A limit works if all requests are filled. Higher limits remain feasible, so binary search finds the minimum.

The tests check every sample deadline and charger limit, compare 100 seeded small cases with exhaustive search, and cover rerouting, surplus solar and infeasible requests.

## Boundaries

This is an offline planning model with known arrivals, dedicated controllable chargers and hourly averages. Surplus solar can be curtailed. It excludes conversion losses downstream of the AC meter, charging taper, phase imbalance, shorter demand intervals and network limits. It does not control hardware.

## Background

[U.S. Department of Defense EV charging infrastructure guidance](https://www.acq.osd.mil/eie/ero/ier/docs/veh-infra/Considerations-for-DoD-Implementation-of-ZEVs-and-Charging-Infrastructure.pdf) discusses managed charging. [Google's network flow guide](https://developers.google.com/optimization/flow) explains the underlying algorithmic framework. This implementation uses no external solver.
