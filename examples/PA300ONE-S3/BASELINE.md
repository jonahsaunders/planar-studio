# PA300ONE S3 · design record

**Engineering hold.** No order, energization, mains connection or chamber use. Preserve open charge and drive paths. This independent research design carries no NASA endorsement or inherited qualification.

## Baseline, 16 December 2026

Both branches pointed to [30d08d5](https://github.com/jonahsaunders/planar-studio/commit/30d08d5f912df707a70588053500a98458e2b82c) at intake. The [S2 PCB](../PA300ONE-S2/PA300ONE_S2.kicad_pcb) in that tree has SHA-256 `657e9846546b07ffdcc5b17545bddcc76294f19b915265596aaf1187d14532c4` with CRLF. Re-encoding the identical text with LF produces `c976c038daa5eb8c2273c5df4e5c7ec34fb54141637f61b0092aeafde5760acb`. Use the committed bytes for the digest.

| Review criterion | S2 | S3 objective |
|---|---|---|
| Bounding rectangle | 484 × 410 mm | 390 × 350 mm first, hard maximum 148,830 mm² |
| Protected inputs | J9, J10, J11 with common J12 | Three distinct onboard converters, 20 W design allocation each |
| Primary returns | 49.94 mm with neither inner fill on SOURCE_OK, EXT_EN and PERMIT | Below 10 mm combined, explain remaining gaps |
| Population | 309 footprints, 847 electrical pin assignments | Keep all non-module connections and seven inhibits |
| Research benchmarks | Simulations only | Track 6 kV, 300 W for 10 s and extended thermal operation independently |

The [S2 test record](../PA300ONE-S2/TESTS.md) includes negative findings. Keep those visible in every assessment. All hardware measurements are untested.
