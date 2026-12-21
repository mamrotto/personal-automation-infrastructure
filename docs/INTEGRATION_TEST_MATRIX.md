# Integration test matrix

| Integration | Automated check | What it proves | What it does not prove |
|---|---|---|---|
| LinkedIn, Wuzzuf, Glassdoor, NaukriGulf, Google Jobs | Playwright public landing-page smoke check | Browser can navigate to configured public landing URL at run time | Search completeness, logged-in pages, every individual job, or ATS tenant |
| Greenhouse, Lever, Workday, Oracle Recruiting | Platform landing-page smoke check | Platform public site responds | A specific employer's hosted ATS job endpoint works |
| Mahmoud ElFar Linktree/Facebook | Public landing-page smoke check | Public page response/redirect | Catalog PDF availability or complete catalog archive |
| PDF inventory/OCR | Unit tests plus optional local OCR run | Page count and OCR pipeline behavior | OCR accuracy on actual retailer catalog |
| Visual brand verification | Human/vision review of generated page images | Logo/product match when reviewed | Not automated by OCR text matching alone |

Every external check writes a result per target. HTTP blocks, CAPTCHA, login walls, 403/429, timeouts, and redirects must be recorded; never bypass them. Add the exact employer ATS tenant URLs and catalog PDF URLs as they are identified. A platform homepage is not a substitute for an employer ATS integration test.
