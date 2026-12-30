# Engineering requirements (draft proposals, not implemented by anyone)

## ENG-01 Pickup point per entrance
**Problem:** a venue-centre pin leaves the choice of road to nearest-point snapping.
**Requirement:** store 0..n pickup points per venue with vehicle type, source and verification date.
**Acceptance:** returns a verified point for the requested vehicle type; falls back to the current behaviour
when none exists; every point carries source and date.

## ENG-02 Vehicle-aware snapping
**Requirement:** never snap a motorbike pickup to a way closed to motorbikes.
**Acceptance:** unit cases for `motorcycle=no`, `access=private`, `motorcycle=yes` overriding `access=no`.

## ENG-03 Stable issue identity
**Requirement:** issue IDs derive from rule + type + object, so review history survives re-runs.
**Acceptance:** two runs on the same snapshot give identical IDs. (Implemented in this repo.)
