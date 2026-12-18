[Polish version](../pl/INSTRUKCJA.md)

# DeadArt Simulator

## Authorship and citation
- Author: zosianieprogramuje
- Year: 2026
- Project title: DeadArt Simulator
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/zosianieprogramuje
- Code licence: GPL-3.0
- Preferred citation: zosianieprogramuje (2026). *DeadArt Simulator* [VR experience, version 0.1]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/zosianieprogramuje
- Own contribution and prior work: startup code (Desktop/VR choice), controller handling and the BIOPAC marker footer come from the [XR Living Lab template](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template) (GPL-3.0). The scene, objects, interactions, drying paint and documentation are the author's own work (2026-12-18). Artistic inspiration: still lifes by Paul Cézanne (public domain); no reproductions are used in the scene.

Authors retain copyright in their contributions. See the [contribution and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Concept
The participant stands in a black-and-white sketch of a room in front of its only coloured element: a freshly painted still life in a gold frame. Thirteen objects crowd the table, about 2–2.6 times larger than life, so the painting feels lavish and crowded as in Cézanne: a jug, a jar, a bottle, a fruit bowl with fruit, five apples, a peach, a lemon, a pear and a cup. Every apple is a slightly different size. An object is picked up into the hand: it lifts off the table and comes close, so it can be seen up close. It can then be put down anywhere on the table in the painting, with no grid of fields. Next to the frame stands a sketched side table with props (pear, bottle, goblet, onion, plate). They are white sketches there and gain colour when placed in the painting. An object taken out of the painting onto the side table loses its colour. Objects can also be duplicated. First the participant arranges the composition as they like, symmetrically too. But the paint is drying: minute by minute the objects move more slowly, until the painting sets as it is.

## Psychological aim and mechanism
**Aim:** increasing tolerance of the feeling that "something is not right" (asymmetry, imperfection) and experiencing that the urge to correct fades on its own, without acting on it.

**Target group:** adults without a clinical diagnosis who feel a strong need for order and symmetry. This is not therapy, clinical exposure or diagnosis, and it is not intended for treating obsessive-compulsive disorder.

**Mechanism (inspired by CBT and MBCT):** behavioural experiment (testing the prediction "if I leave it uneven, I won't stand it"); acceptance of limited time (drying paint – the painting ends when the paint is dry, not when it is perfect); mindful noticing of the urge / decentring (MBCT, catalogue exercises 5 and 6); reframing through art (an uneven composition as an artistic choice, as in Cézanne's asymmetric still lifes).

## Scientific sources
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.
- Bennett-Levy, J. et al. (2004). *Oxford Guide to Behavioural Experiments in Cognitive Therapy*. Oxford University Press.
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Coles, M. E., Frost, R. O., Heimberg, R. G., Rhéaume, J. (2003). "Not just right experiences": perfectionism, obsessive–compulsive features and general psychopathology. *Behaviour Research and Therapy*, 41(6), 681–700.

## Artistic element and its function
The still life is the material of the exercise: the participant literally composes a painting. Objects are built from spheres, cylinders and surfaces of revolution in Cézanne's manner, on a crumpled white cloth with warm side light. Only the painting (and, in the next version, the critic Emil) is in colour; the room is a white sketch with graphite outlines, and an object taken out of the frame loses its colour. The gloss of wet paint on the objects, cloth and the paint blob in the frame corner gradually fades as the paint dries.

## Procedure and duration
Current version (sessions 1–2): a working art environment with interactions and paint drying over 5 minutes: wet (0:00–2:00, full freedom), tacky (2:00–3:30, the object sticks and must be held for 0.5 s before it comes off, slower), setting (3:30–4:15, at most about 15 cm, no moving in or out of the frame), dry (4:15, nothing can be picked up), end at 5:00 (END marker). Planned for session 3: introduction → order → letting go → closing stages, pace-dependent rolling and falling of round objects, the mime art critic Emil asking about feelings, tacky-paint effects, craquelure and a closing gallery with Cézanne still lifes.

## Desktop and VR controls

| Keyboard / mouse | Quest controller | Action |
|---|---|---|
| ENTER | A | Start |
| Hold the left mouse button on an object | Hold the right trigger (controller ray) | Pick the object up into the hand and carry it; a shadow on the table shows where it will land |
| Release the left button | Release the trigger | Put the object down at the shadow (off the table it goes back) |
| Mouse wheel | Wrist rotation | Rotate the held object |
| Right mouse button | — | Cancel: the object goes back |
| Q | — | A copy of the pointed or held object appears in the hand (max. 3 copies of one object, at most 24 objects in the scene) |
| X | — | Shortcut: move the pointed or held object from the painting to the side table |
| S | — | Show the symmetry axis (3 s) |
| Arrows / HOME | Head movement | Look around / reset view |
| SPACE | — | Test marker |
| E | B | End |
| R | — | Abort and start again |
| ESC | — | Abort and exit |

### Quest version (`main_quest.py`)
A copy of `main.py` that starts straight in VR (Quest via Link or Air Link on a Windows PC) and runs every function from the controllers; the keyboard still works for the operator. The main entry point remains `main.py` (with the Desktop/VR choice).

| Controller | Button | Action |
|---|---|---|
| Right | Trigger (hold / release) | Pick up and carry / put down |
| Right | Stick left / right | Rotate the held object by 15° (wrist rotation also works) |
| Right | Grip | Cancel: the object goes back |
| Right | A | Start; during the session, a copy into the hand |
| Right | B short / B held 2 s | To the side table / end the session |
| Left | X | Symmetry axis (3 s) |
| Left | Y held 2 s | Abort and restart |
| Left | Menu (≡) or stick click, held 2 s | Abort and exit |

## Installation, Vizard version and dependencies
Windows, WorldViz Vizard 8.3.1. Open `main.py` in the Vizard editor, press F5 and choose Desktop or VR (OpenXR). No external files or extra libraries – the scene is fully procedural.

## Markers
1–5: START / END / TEST / ABORT / RESET; 20 / 21 / 22: put down in a new place (from 2 cm) or brought in from the side table / taken out to the side table / copy put down; 29: object picked up (GRAB); 40–43: paint wet / tacky / setting / dry. `MARKER_MODE = 'OFF'` by default (console only, no hardware). See the [BIOPAC protocol](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/biopac_protocol.md).

## EDA and HRV hypothesis
Working hypothesis: paint-stage transitions (markers 41–43) and the shrinking freedom to correct cause a short SCL increase followed by a decrease in the dry stage; RMSSD in the last minute higher than during the setting stage. To be refined in session 3.

## Tests and hardware
- Desktop: NOT TESTED
- VR: NOT TESTED
- BIOPAC: NOT TESTED
- Abort and restart: NOT TESTED
- Syntax and session logic (without Vizard, simulated): PASSED

## Safety and limitations
Fixed viewpoint, no forced camera motion, no flicker or sudden sounds. An uneven arrangement has no consequences; no score, no losing. Drying paint is a gentle ending, not a penalty. Abort at any time with R or ESC. No personal disclosure required; no participant data stored. Version 0.1 limitations: duplicating and the side-table shortcut only from the keyboard; the hand and ray in VR depend on reading the controller pose from OpenXR and need a headset test; in a crowd the shadow moves the object to the nearest free spot; text rendering and sketch line width depend on the GPU and need checking.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for the source code, subject to checking compatibility with the runtime licence.

Research prototype, not a validated clinical intervention.
