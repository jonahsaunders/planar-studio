# A11 clamp and snubber review

**Keep the present 39 Ω / 2 W R6, 470 pF C6 and SMAJ12A D4 for first-article measurement.** No measured leakage or clamp waveform is available to support a new RC or TVS choice. D3 and D4 form the clamp. R6 and C6 form a separate series branch from VIN to SW.

At 36 V input the project limits the differential peak to 17.5 V including overshoot and measurement uncertainty. With the 0.5 V RFB pin allowance and a minimum hot R3 of 112.605 kΩ, the resistive estimate is 159.85 µA. That is very close to the 160 µA design budget derived from 80% of the LT8302's 200 µA absolute maximum. A TVS catalog clamp figure alone cannot validate this peak or exclude capacitive injection.

The two-edge estimate C × ΔV² × f uses 493.5 pF (+5%), 53.5 V total swing and the uncapped Lmin worksheet frequency of 451.44 kHz. It gives 0.638 W. At 380 kHz and 420 kHz the figures are 0.537 and 0.593 W. These scenarios do not bound ringing, a fault or a hot-plug transient. Average power cannot establish repetitive-pulse capability.

Measure SW relative to VIN, SW relative to PGND, the RFB pin excursion and voltage across R6 under the [prototype test plan](manufacturing/PROTOTYPE-TEST-PLAN.md). Check local ambient separately from part temperature. Measure leakage and ringing before reconsidering clamp choice. Verify input surge control because the input damping branch is not a series surge limiter.

[Analog Devices LT8302](https://www.analog.com/media/en/technical-documentation/data-sheets/lt8302-8302-3.pdf) · [A11 calculation](evidence/audit/snubber-checks.json) · [Feedback checks](evidence/audit/feedback-checks.json) · [Prior reasoning and part sources](https://github.com/jonahsaunders/planar-studio/blob/552deade704d1364dca35fcd46548e169af528c3/examples/planar-flyback-5w/SNUBBER-REVIEW.md)
