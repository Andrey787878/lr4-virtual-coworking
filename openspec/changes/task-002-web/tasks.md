## 1. Application and read adapter
- [x] 1.1 Add a status query port and Postgres adapter filtered to consumer demo, including attempt metadata without payload.
- [x] 1.2 Wire the adapter through bootstrap without schema changes.

## 2. Web interface and security
- [x] 2.1 Add separate full-page HTML and JSON routes, clear errors, fixed-origin HTTPS behavior, and optional create_app port while preserving readiness.
- [x] 2.2 Add Mesto responsive Russian templates, original inline vector illustration, and sequential pending refresh.
- [x] 2.3 Package templates and CSS in wheel and document TLS/local launch.

## 3. Verification
- [x] 3.1 Add tests for route separation, demo-only filtering, errors, HTTPS/HTTP mutation rejection, readiness, and refresh markup.
- [x] 3.2 Run requested unit/build/lint checks; record unavailable external integration/browser/load checks honestly.
- [x] 3.3 Complete policy check and update task journal with evidence.

## 4. External acceptance (open)
- [ ] 4.1 Verify the full AC-30 matrix and business flows on all four operating systems (criterion 4).
- [ ] 4.2 Measure AC-27 and the separate POL-13 target with the required load and business scenarios.

## 5. TASK-002 status page performance (POL-13)
- [ ] 5.1 Bound and reuse PostgreSQL connections for web status reads after 1.2, keeping demo isolation.
- [ ] 5.2 Serve Flask over HTTPS and HTTP using a production server after 2.1, preserving all transport checks.
- [ ] 5.3 Run regression, both local load profiles and independent review after 5.1 and 5.2. Report separately from 4.1 and 4.2.
