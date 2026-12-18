The negative control at the same scale as the positive scenario: `o2c_shared`
--cases 250 --seed 31 --concurrency 4 --think-scale 0, completed 2026-12-18 in
2.6 h, 250/250 cases, 3145 events, no aborted case and no caught exception.

1073 handoff segments, 248 contested (23.1 %) -- better sampled than
`shared_n250`, whose contested fraction is 9.4 %. On those contested traces the
blind baseline scores 0.197 and kappa scores 0.197: zero gain, where
`shared_n250` gains +0.616. The roles here hold identical rights on every
document of order-to-cash and differ only in who acts by convention.

Supersedes `o2c_shared_n40`, where kappa scored 0.000 on 16 contested traces.
That was read as "exactly zero" when the honest statistic is the gain over the
baseline -- at 40 cases the baseline happened to sit near zero as well.
