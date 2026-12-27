# Custom placer adapter (planned)

A future adapter will consume a floorplan/placed-I/O checkpoint with
constraints, invoke a pinned placement engine, and publish a new global
placement checkpoint. Downstream OpenROAD resizing, legalization, CTS
and routing will independently evaluate the candidate.

Prototype algorithms may live under
[`research/placement/custom_placer/`](../../../research/placement/custom_placer/README.md).
This descriptor is deliberately inactive. The reference runner still owns
physical stage execution.
