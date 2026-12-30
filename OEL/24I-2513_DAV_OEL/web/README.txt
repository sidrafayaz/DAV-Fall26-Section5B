CityLight Recovery Observatory — local web deliverable

Open index.html directly in a browser. The supplied data.js and self-hosted fonts make
all analysis views work without an internet connection or web server. The root README
explains how to regenerate data.js through the analytics pipeline.

Boardroom: compare the balanced, cash-first and reliability-first portfolios; test
conservative-to-optimistic effectiveness; inspect region allocation, funding reasons,
modeled benefits and conditional simple payback; download the selected scenario JSON.

Public atlas: region, feeder search and funded-only filters change the displayed
scatterplot and table. Selecting a circle or table row updates the same feeder's
monthly record and explanation. The financial plot compares unbilled energy with
payment collection. The reliability plot compares loading with known outage hours.
Circle area is proportional to consumer count; orange outlines denote funded feeders.
Axes stay fixed when current/expected conditions change. Geometry is schematic and
has no geographic meaning.

Evidence: inspect quality counters, permutation-tested feeder-level relationships,
calculated measures, related-table model and explicit assumptions. The row-level
CSV audit is a relative link to the adjacent output folder.

Accessibility: SVG feeder buttons support Enter and Space, with a tabular equivalent.
Search/filters, data tables and all controls support keyboard use. Unknown monthly
values leave genuine gaps in the chart; they do not appear as zero. Reduced-motion
preferences disable transitions. The table remains horizontally scrollable on phones.

All records are supplied synthetic CityLight data for calendar year 2025. Scenario
estimates are uncertain effects from the lab brief, not causal findings. Outage hours
are known-duration lower bounds, not SAIDI. Payback requires the stated recurring
annual gap assumption; a one-time receivable recovery cannot establish recurrence.

Implementation: plain HTML/CSS/JavaScript with native SVG and explicit keyed
enter/update/remove joins. No external runtime packages, web APIs, CDNs or image assets.
Lato font assets include their license.

Reference-led workspace update
The final shell takes its compact persistent navigation, light working desk, calm
borders, 40px control geometry and measured motion from the user's local Aurelane
and BidPilot references. The display uses self-hosted Manrope with the included
SIL Open Font License. CityLight retains its own identity and all audited metrics.
Select a feeder to open its contextual drawer; Escape or the scrim closes it and
returns keyboard focus. The drawer traps focus while modal. Desktop navigation
collapses to a compact rail. A weighted region context remains distinct from
company-wide portfolio figures and visual-only filters.

Emergency board memo
Active budgets and unallocated balances now come from dataset metadata (Rs70m).
The revision panel compares original and corrected weighted figures and names changes
in the balanced portfolio. Its notice explains supplied Rural energy divided by1.14
for September–December2025, with billing, payments, peaks and outages unchanged.
Observed conditions use the corrected evidence. Expected conditions remain uncertain
intervention scenarios. Regional spending-bar lengths use the revised budget ceiling.
