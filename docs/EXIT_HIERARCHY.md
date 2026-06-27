# Exit Hierarchy

Priority is emergency, hard invalidation, broker protective SL hit, data/order unsafe, premium
failure, Market Behaviour reversal, time stop, target, trailing stop, end-of-day, then manual
exit.

Soft warnings can stop target extension or recommend later protection. Hard exits create an
urgent unexecuted Module 3 instruction. Protective SL remains conceptually active until a future
Module 3 exit is safely active; Module 2 performs neither action.
