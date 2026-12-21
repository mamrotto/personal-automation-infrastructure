# Integration test matrix

| Integration | Automated check | What it proves | What it does not prove |
|---|---|---|---|
| Greenhouse Boards API | Public board JSON adapter + schema/unit tests | Adapter formats a request and normalizes returned jobs | A specific employer board works until its real board token is configured and queried |
| Lever Postings API | Public postings JSON adapter + schema/unit tests | Adapter normalization logic | A specific employer site works until configured and queried |
| Ashby Job Board API | Public job-board JSON adapter + schema/unit tests | Adapter normalization logic | A specific employer board works until configured and queried |
| LinkedIn, Wuzzuf, Glassdoor, NaukriGulf, Google Jobs | Playwright public landing-page smoke check | Browser navigates to configured public landing URL at run time | Search completeness, logged-in pages, every individual job, or ATS tenant |
| Greenhouse, Lever, Workday, Oracle Recruiting product sites | Playwright landing-page smoke check | Public product page responds | A specific employer's hosted ATS job endpoint works |
| Mahmoud ElFar official Linktree/Facebook | Playwright public landing-page smoke check | Public page response/redirect | Catalog PDF availability or complete archive |
| Mahmoud ElFar offers magazine PDF | Download + full page inventory + Arabic/English OCR workflow | A real publicly linked PDF was downloadable and every page processed if workflow succeeds | OCR accuracy for every brand/logo or visual review completion |
| Visual brand verification | Per-page PNG images + review manifest | Provides a complete page-by-page review queue | No visual confirmation until each page is actually reviewed and recorded |

All live checks write per-target evidence. HTTP blocks, CAPTCHA, login walls, 403/429, timeouts, redirects, and missing board IDs must be recorded; never bypass them. A platform homepage is not a substitute for a specific employer ATS tenant. Configure exact employer board IDs/URLs for full coverage.
