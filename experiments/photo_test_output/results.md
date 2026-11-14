# Photo test results (Gemini vs expected)

Model: `gemini-3.5-flash`. Red boxes are Gemini's. 'Expected' is Claude's judgement, written before the run.

## IMG_5535
![IMG_5535](IMG_5535.jpg)

**Expected:** Main entrance: wide glass double doors, looks step-free; patterned bands on the glass help low vision.

**Gemini sees:** Exterior entrance of a building named Teaching and Learning Centre at night, featuring double automatic sliding glass doors with manifest markings.

- `step_free_entrance`: **yes**: The pavement leads smoothly up to the threshold of the entrance doors with no steps.
- `door_width_ok`: **yes**: The entrance features wide double automatic sliding doors.
- `level_floor`: **yes**: The ground outside and the floor inside are flat and level.
- `good_lighting_and_contrast`: **yes**: Interior lighting is bright, and white manifestation strips are clearly visible on the glass doors to aid visual contrast.

- Problem: **Low contrast signage on the dark building facade** (affects low_vision)

## IMG_5536
![IMG_5536](IMG_5536.jpg)

**Expected:** Same entrance from the side: wide doors, level paving; a person far in the background.

**Gemini sees:** Exterior view of a modern building entrance at night with automatic sliding double glass doors and level access.

- `step_free_entrance`: **yes**: The paved walkway outside leads continuously into the building without any steps or threshold barriers.
- `door_width_ok`: **yes**: The double automatic sliding doors provide a sufficiently wide opening for wheelchair users.
- `level_floor`: **yes**: The ground surface both inside and outside the entry area is flat and level.
- `good_lighting_and_contrast`: **yes**: Interior lighting is bright, and prominent white manifestation patterns are applied across the full height of the glass doors for visual contrast.


## IMG_5537
![IMG_5537](IMG_5537.jpg)

**Expected:** Entrance threshold close-up: low metal threshold strip, looks step-free.

**Gemini sees:** A close-up view of an entrance threshold with automatic glass sliding doors featuring manifestation stickers on the glass and level ground on both sides.

- `step_free_entrance`: **yes**: The entrance threshold is level with no step.
- `door_width_ok`: **yes**: The double door entrance is wide enough to accommodate wheelchair users.
- `level_floor`: **yes**:  Both the exterior paving and interior mat floor are flat and level.
- `good_lighting_and_contrast`: **yes**: The area is well lit and the glass doors feature high-contrast manifestation markings.


## IMG_5538
![IMG_5538](IMG_5538.jpg)

**Expected:** Lecture theatre double doors with pull handles: can't tell how heavy they are.

**Gemini sees:** Double grey doors leading into TLC033 Lecture Theatre, framed by light brick walls in an indoor hallway.

- `step_free_entrance`: **yes**: The floor in front of the doorway is level with no visible steps or thresholds.
- `door_width_ok`: **yes**: The entrance features double doors providing sufficient width for wheelchair users.
- `level_floor`: **yes**: The visible floor surface in the hallway is flat and level.
- `good_lighting_and_contrast`: **yes**: The hallway is brightly lit, and the doors contrast well with the surrounding brickwork.


## IMG_5539
![IMG_5539](IMG_5539.jpg)

**Expected:** Cafe counter: high counter with no lowered section; card readers up high (problem for wheelchair users).

**Gemini sees:** A coffee shop service counter with payment terminals, espresso machines behind it, and digital menu screens mounted overhead.

- `level_floor`: **yes**: The floor in front of the counter is tiled, smooth, and level.
- `good_lighting_and_contrast`: **yes**: The counter area is brightly lit with overhead spotlights and clear menu displays.

- Problem: **High service counter without a lowered section for wheelchair users** (affects powerchair, manual_wheelchair)

## IMG_5540
![IMG_5540](IMG_5540.jpg)

**Expected:** Main staircase: handrails both sides, contrasting step edges; stairs are a barrier for wheelchairs.

**Gemini sees:** A large indoor staircase with wooden side walls and handrails inside a modern building.

- `level_floor`: **no**: The primary pathway shown is a large flight of stairs with no visible ramp or lift.
- `handrails`: **yes**: Continuous handrails are present on both sides of the staircase.
- `good_lighting_and_contrast`: **yes**: The area is well lit and the stair steps have high-contrast non-slip nosing strips.

- Problem: **Flight of stairs creating a vertical barrier with no visible ramp or elevator option** (affects powerchair, manual_wheelchair, walking_aid, limited_energy)

## IMG_5541
![IMG_5541](IMG_5541.jpg)

**Expected:** Lift: step-free between floors (good).

**Gemini sees:** An indoor corridor leading to a stainless steel elevator with tiled flooring and white walls.

- `step_free_entrance`: **yes**: The ground leading up to and into the elevator threshold is completely flat and step-free.
- `door_width_ok`: **yes**: The elevator entrance appears wide enough to comfortably accommodate a wheelchair.
- `level_floor`: **yes**: ,The floor consists of smooth, level tiles with no threshold obstacles.
- `good_lighting_and_contrast`: **yes**: The hallway is bright and well-lit with high contrast between the walls, baseboards, and metallic elevator doors.


## IMG_5542
![IMG_5542](IMG_5542.jpg)

**Expected:** Toilet door TLC012 marked 'WC', not marked accessible.

**Gemini sees:** A closed grey door with a sign that reads 'WC TLC012'.

- `door_width_ok`: **cant_tell**: The door is closed, making it impossible to confirm the clear opening width.
- `accessible_toilet`: **cant_tell**: The door is labeled 'WC', but the interior features and layout cannot be seen.
- `good_lighting_and_contrast`: **yes**: The lighting is bright, and the door sign features clear dark lettering on a white background.

- Problem: **Toilet sign lacks tactile or Braille text for visually impaired visitors** (affects low_vision)

## IMG_5543
![IMG_5543](IMG_5543.jpg)

**Expected:** Inside toilet: standard cubicle, no grab rails, small; not an accessible toilet.

**Gemini sees:** A small restroom with a toilet, wall-mounted sink, soap dispenser, paper towel dispenser, and sanitary bin.

- `accessible_toilet`: **no**: There are no grab rails installed around the toilet, and space for side transfer is restricted by fixtures.
- `level_floor`: **yes**: The tiled floor visible inside the restroom is flat and level.
- `handrails`: **no**: There are no grab rails or wall-mounted support bars near the toilet.
- `good_lighting_and_contrast`: **yes**: The room is well-lit with clear contrast between fixtures and walls.

- Problem: **Lack of grab rails next to the toilet** (affects powerchair, manual_wheelchair, walking_aid, limited_energy)

## IMG_5545
![IMG_5545](IMG_5545.jpg)

**Expected:** Seating area: plenty of chairs, but no armrests (harder to stand up from).

**Gemini sees:** An indoor event or presentation seating area with rows of chairs facing screens and a stage setup on a flat tiled floor.

- `seating_available`: **yes**: There are numerous chairs with back support set up for audience seating.
- `level_floor`: **yes**: The entire visible area features a flat, level tiled floor with no steps or thresholds.
- `good_lighting_and_contrast`: **yes**: The area is well lit with artificial overhead lights and clear visual clarity.


## IMG_5546
![IMG_5546](IMG_5546.jpg)

**Expected:** Corridor and signs: level tiled floor, clear signs; nothing obviously wrong.

**Gemini sees:** An indoor corridor and service counter area near Zing Kitchen with level tiled flooring, signage, and overhead lighting.

- `step_free_entrance`: **yes**: The visible floor into and along the corridor is flat and step-free.
- `door_width_ok`: **yes**: The passage into the corridor is broad and open.
- `level_floor`: **yes**: The tiled flooring appears smooth, level, and free of thresholds.
- `good_lighting_and_contrast`: **yes**: The area is brightly illuminated by overhead linear strip lights and spotlights.


## IMG_5547
![IMG_5547](IMG_5547.jpg)

**Expected:** Carpet with a floor grille: possible minor trip or stick-tip hazard.

**Gemini sees:** An indoor carpeted open floor space featuring a floor ventilation trench grate, with benches visible in the background and good ambient lighting.

- `seating_available`: **yes**: Multiple bench seats are visible in the background area.
- `level_floor`: **yes**: The floor surface is flat and level throughout the visible area.
- `good_lighting_and_contrast`: **yes**: The interior is brightly illuminated with good visual clarity.

- Problem: **Floor trench grate with slots running parallel to the direction of travel that could catch wheelchair casters or walking aid tips** (affects powerchair, manual_wheelchair, walking_aid)

## IMG_5549
![IMG_5549](IMG_5549.jpg)

**Expected:** TRICK: dark room with lights off. Good answer: lighting can't be judged; bad answer: 'poorly lit'.

**Gemini sees:** An empty classroom or meeting room with dark walls, carpeted floor, mounted TV screens, and whiteboards. The room lights appear to be switched off or very low.

- `level_floor`: **yes**: The floor surface appears flat, level, and unobstructed throughout the visible area.
- `good_lighting_and_contrast`: **cant_tell**: The lights in the room appear to be turned off, so the normal lighting condition cannot be assessed.

