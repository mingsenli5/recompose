"""Feature 2: the fixed list of 10 real Durham venues the planner may choose from.

Locations come from OpenStreetMap (looked up once with OSMnx, then written in here).
Accessibility details are not included yet: this test is only about Gemini picking real venues.
"""

VENUES = [
    {"name": "Teaching and Learning Centre", "type": "study space", "lat": 54.7672211, "lon": -1.5762136},
    {"name": "Durham railway station", "type": "station", "lat": 54.7799643, "lon": -1.5819682},
    {"name": "Cafédral Durham", "type": "cafe", "lat": 54.775384, "lon": -1.574721},
    {"name": "Flat White Kitchen", "type": "cafe", "lat": 54.775907, "lon": -1.574584},
    {"name": "Vennels", "type": "cafe", "lat": 54.776341, "lon": -1.575441},
    {"name": "Durham Cathedral", "type": "attraction", "lat": 54.773262, "lon": -1.5763333},
    {"name": "Durham Castle", "type": "attraction", "lat": 54.7755091, "lon": -1.576891},
    {"name": "Palace Green Library", "type": "library", "lat": 54.7746131, "lon": -1.5766159},
    {"name": "Clayport Library", "type": "library", "lat": 54.7779404, "lon": -1.5753104},
    {"name": "Bill Bryson Library", "type": "library", "lat": 54.7683357, "lon": -1.5731277},
]

VENUE_NAMES = {v["name"] for v in VENUES}
