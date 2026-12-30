# Satellite dish lab

Will an 80 cm dish in Mansoura catch Nilesat? Where should it point? What happens when it rains?

**[Open the live demo](https://ahmeduawad.github.io/satellite-dish-lab/)** · in English or [بالعربي](https://ahmeduawad.github.io/satellite-dish-lab/?lang=ar)

[![tests](https://github.com/AhmedUAwad/satellite-dish-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/AhmedUAwad/satellite-dish-lab/actions/workflows/tests.yml)

<a href="https://ahmeduawad.github.io/satellite-dish-lab/"><img src="preview.png" alt="The demo: a television picture breaking up in the rain, next to controls for the city, the satellite, the dish and the rain" width="100%"></a>

## Try it in Python

Python 3 is enough, no packages needed:

```console
$ python satlink.py --city aswan --dish 60 --rain 3
From 24.09, 32.90 to a satellite at 7.0 W

  azimuth       244.0 deg from true north
  elevation      37.6 deg
  LNB skew       55.1 deg
  distance      37971 km

  satellite EIRP     48.0 dBW
  path loss        -205.5 dB
  rain               -3.0 dB
  other losses       -1.0 dB
  60 cm dish         35.6 dBi
  carrier          -125.9 dBW
  noise            -130.1 dBW
  Es/N0               4.2 dB
  margin             -3.7 dB

  No picture. Smallest dish that works: 93 cm
```

Or use it in your own code:

```python
from satlink import budget, look

v = look(lat=30.04, lon=31.24, sat_lon=-7)
print(v.azimuth, v.elevation)
print(budget(v.distance, dish_cm=60, rain_db=2)["margin"])
```

## Pointing

With $\phi$ the latitude and $\Delta$ the satellite's longitude minus yours, the angle at the centre of the Earth is

$$\cos\gamma = \cos\phi \cos\Delta$$

| Angle | Formula |
| --- | --- |
| Elevation | $\tan E = \dfrac{\cos\gamma - R/r}{\sin\gamma}$ |
| Azimuth | $\tan A = \dfrac{\sin\Delta}{-\sin\phi\cos\Delta}$ |
| LNB skew | $\tan S = \dfrac{-\sin\Delta}{\tan\phi}$ |

$R$ = 6378 km is the Earth's radius and $r$ = 42164 km is the radius of the orbit. Skew is positive clockwise when you stand behind the dish and face the satellite.

## The link

Everything is in decibels, so it is only adding and subtracting:

$$\frac{E_s}{N_0} = \text{EIRP} - L_{path} - L_{rain} - L_{other} + G_{dish} - 10\log_{10}(kTR_s)$$

Rain hurts twice. It absorbs the signal, and it is warm, so it adds noise: 3 dB of rain costs 6.3 dB here.

## Questions to try with students

1. In Mansoura, how much rain does an 80 cm dish survive? And a 120 cm one?
2. Why does a bigger dish need more careful pointing? Try `beamwidth()`.
3. Which city in the list needs the lowest tilt for Nilesat, and why?

## Limits

This is a teaching model. The Earth is a sphere, the receiver is ideal (DVB-S2, 8PSK 3/4, 7.9 dB), and clear-sky noise is a fixed 120 K. The default satellite power of 48 dBW is an example, so read yours from the operator's footprint map. Compasses point to magnetic north, not true north.

The pointing angles are tested against [LyngSat's published values](https://www.lyngsat.com/muxes/Nilesat-301_Middle-East-and-North-Africa-Standard_12054-V.html) for Columbus, Ohio.

## License

[MIT](LICENSE)
