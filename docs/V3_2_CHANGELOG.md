# SCI Connect V3.2 implementation changelog

**Preserved:** V3.1 `app/db.py` legacy ORM and tables, login/session/CSRF/role checks, existing activity and 3ZERO APIs, original export contracts, original SCI geometry, existing mascot PNG/WebP assets, Windows local launcher behavior.

**Added:** `app/proposal_models.py`, `app/proposal_api.py`, `static/proposal-ui.js`, `static/v3_2.css`, tests in `tests/test_v32.py`, V3.2 visual smoke and screenshots, `scripts/import_v31_data.py`, `MIGRATE_V3_1_DATA.bat`, V3.2 docs.

**Updated:** `app/main.py` for additive proposal API router and lecturer role provisioning; `static/app.js` for proposal-first navigation and route rendering, role-aware labels, removed logo replay control; `static/hero3d.js` for page refresh animation behavior; `static/scibot.js` for proposal FAQ and six-emotion mascot interactions; `static/index.html` for bundled assets; Windows launcher title/version and README.

**No data reset:** all V3.1 tables/records remain; additive schema tables created on boot. The optional importer performs a dry run, explicit backup and replacement only after confirmation.

**Limitations:** Not a full enterprise production security audit. No university SSO, role delegation/endorsement engine, email, venue reservations, formal e-signatures or remote AI provider. Workbook import is protected *staging*, not automatic normalization into reportable activities. Real GPU and multi-browser production QA need local Windows verification.
