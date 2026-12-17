# Phase 04.1 assumptions

The [analytical reference](../mathematical_models/phase_04_conduction.md)
uses steady one-dimensional heat flow, equal cross sections, constant
positive conductivity per layer, perfect contact and prescribed positive
end temperatures in K. A sheet deposits heat exactly once at an internal
interface. Values in the tests are manufactured for arithmetic checks.
They do not represent the greenhouse envelope.

For a [radiation handoff](../architecture/radiation_thermal_handoff.md)
use a material-specific flux or the lumped total once. The roof-only
check excludes the net, structural strip and other channels. Canopy
absorption belongs to a separate crop budget. Thermal storage, exterior
films, sky cooling, air, buoyancy and lateral conduction are outside
this reference. Only face temperatures are evaluated.
