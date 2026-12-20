# Demo job status

## ADDED Requirements
### Requirement: Search and view only demo job status
The application SHALL accept a UUID and expose status and attempt phase, outcome, and time for consumer demo jobs only, without returning payload or listing jobs.

#### Scenario: HTML lookup
- **WHEN** a user submits a valid UUID
- **THEN** the browser receives a complete status page or a clear not-found/unavailable page

#### Scenario: API lookup
- **WHEN** a client requests a UUID through the JSON API
- **THEN** it receives status metadata only and never payload

### Requirement: Secure full-page navigation
The browser SHALL use full HTML responses, reject state-changing HTTP before application execution, and use a fixed HTTPS origin independent of Host and forwarded headers.

#### Scenario: Pending status
- **WHEN** status remains pending
- **THEN** the page reloads no sooner than three seconds after the preceding request began and never overlaps requests

### Requirement: Preserve readiness
The application SHALL preserve `/health/ready` behavior and allow app construction with an optional port.

#### Scenario: Existing infrastructure probe
- **WHEN** a health client requests /health/ready
- **THEN** it receives the existing JSON readiness response independent of the browser UI

### Requirement: Responsive pages
The interface SHALL keep controls readable and avoid page overflow at 1366×768, 768×1024 and 360×800 (NFR-09). The full AC-30 matrix remains subject to device testing.

#### Scenario: Narrow viewport
- **WHEN** the viewport is 360 CSS pixels wide
- **THEN** the form, status and error controls remain visible without horizontal scrolling
