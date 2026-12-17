Full run of `p2p_shared` --cases 250 --seed 31 --concurrency 4 --think-scale 0,
completed 2026-12-17 in 3.8 h: 250/250 cases, 3473 events, no aborted case and
no caught exception. This is the run the paper should cite -- 1392 handoff
segments, 131 contested, which is the first run to clear the PASS bar of
`check_overlap.py` (>= 100 contested).

The two earlier attempts at 250 cases failed for host reasons, not Odoo: the
first lost every browser at once after 75 cases (banked as
`shared_n75_partial`), the second could not even load the login page within
Playwright's 20 s while the host sat at 100 % CPU with 0.3 GB free. Odoo serves
that page in 0.04 s on an idle host.
