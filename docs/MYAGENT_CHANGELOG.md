# MYAGENT — Engineering Changelog

این فایل تاریخچه فشرده milestoneهای مهم است. جزئیات معماری در `MYAGENT_VISION_AND_ARCHITECTURE.md` و جزئیات فنی در Backend/Desktop guides نگهداری می‌شوند.

## Semantic / Action Foundation

- `84393c6c08199a8d955b09c5e600765dfae47aef` — semantic ActionMapper
- `6c036ab3610317d237093421b2396a81a1c3fbd6` — semantic tests
- `d98ae724442bbc43c5f66f60dcbe7ace98132e4a` — IntentConverter fix
- `6d56279475a543d774831e65179ee6d71ee94bf5` — full semantic flow tests
- `024a530db5f5c2ccd3eec5484c61ded6182cadf3` — strict ActionProtocol normalization
- `9a3b5d2c074b1203935489a560378c9f56f3e3a5` — ProviderBridge fail-closed
- `57ee8fe6653e5a139e1f7eb255bc1876baf2e792` — ActionProtocol tests

## Desktop Hardening

- `d192de0d376b979a9ef16b0e2de55329fa1fa7d6` — UI overflow fix
- `9159cc65442bb3f7d16b2c09a44be84fbd3d0416` — Task viewer Material isolation
- `1eb3211d20b8e437b065136fb324ffe5bfb3e658` — History viewer isolation
- `6542359a58532f6798056a3efda41db8e017fe01` — Workspace explorer isolation
- `66b787e9c5c8d27fee25718045a3c62d1a120f65` — Main Task cancellation UI

## Observability / History

- `75d0508328c5a696ef99fa0fd34d8f54a235c405`
- `3d4f6413c9e88a6753dedba32418787cb308495a`
- `721647546e183a20f8ecf7b13702af82b19f337b`
- `ce5a36fadd78fc30d1f68f93fe0d4f4dd6575755`
- `36f9c24d16759693aa2c49a7965c561e60957544`
- `b625199913490dabcbaf82d2bf079444ba16df7c`
- `2f824b2a30bc976a90cf2e1dfe511e0f4d58d12b`
- `80fa4969153824d4d51a4bf29e3d1fce300c2ee3`
- `7ed75387bf3df68d7a9b385452b857844f40c97e`
- `d4a43999038539ab14147117b5f28c2a5b95ba49`
- `852aee025ff4bea7b245241266b3e6951e7d9300`
- `7567dff99f065dbff41cf2813b6573bf58c0ed7c`
- `c314e3359502a96804f058f737c0cd8560789a53`
- `202e6b17ad0ffee81bbecd51d8883165eefe1ea0`
- `7aa06df742399f3279906d14679454e729c35d7f`
- `f8968f61dfc20e5a9b0e5819cff89c65f2f2c9b4`
- `1b317efbb83c4f07c0ddd8b49d55147291d59a3d`
- `fc97fcadfee0007387748ce45e3827b1ed92f0a4`
- `ea712c4d17faecb035f80a8185063b5d68db08ee`

## Provider Contract / Security

- `3cd3387cba2229ad83a5458ae7468b8b8d1b2b25` — provider response contract tests
- `1959f07e8878b01a9597f4e57f162d21f6e2c415` — command normalization
- `e717b9ed28414ca62b1f0f68b2be6c824120916c` — command security hardening
- `941a7de16d87a130062b917c8c103f481d7746e1` — security follow-up
- `4cdc51fcf5ce706eec59567215a8dc3fabea0b05` — security follow-up
- `b0daab38c81c8deaf052c0d56cf491f49e5f61a6` — provider integration
- `f5f119375723fff827a1fb9d48f2192f9641099a` — provider integration validation
- `f5d2e805e138a3101d37f068b1db512a5aba9560` — provider integration validation

## Multi-Provider

- `f60b962306d4d10c07206d6f31d6d20026b6994d` — bounded execution contract
- `77cf9709ad3a876946863dfb648a4ef95212e14a` — bounded execution hardening
- `25e91eb05c8dc10cc20a7ebd5a9932f3f90664aa` — Decision/Aggregator foundation
- `e2f002c2db2e9f451d534819e286fcad74518835` — Decision/Aggregator follow-up
- `6f73c19445011697750a65f9a55cb290b0ac0fb1` — Multi-Provider + ExecutionEngine integration
- `8212659bf8e7093f8f97d2018b38430ce32369ba` — Decision/Aggregation contract hardening
- `1a11feb018f0fbd9934654780425d806e7fc18e4` — Decision/Aggregation regression tests

آخرین Multi-Provider regression:

```text
Ran 14 tests in 0.056s
OK
```

## Documentation Architecture

این مجموعه مستندات برای جلوگیری از بزرگ و شکننده شدن یک فایل واحد ایجاد شد:

- `MYAGENT_VISION_AND_ARCHITECTURE.md` — هدف، اصول و قراردادهای معماری
- `MYAGENT_BACKEND_ARCHITECTURE.md` — Backend و implementation rules
- `MYAGENT_DESKTOP_ARCHITECTURE.md` — Flutter/Desktop و implementation rules
- `MYAGENT_ROADMAP_CHECKLIST.md` — وضعیت مرحله‌ای و checklist
- `MYAGENT_CHANGELOG.md` — تاریخچه فشرده milestoneها
