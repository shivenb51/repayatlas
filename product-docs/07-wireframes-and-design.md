# 7. Wireframes and product design

The wireframes show the layout and priorities of the four main screens, without colour or real data. The SVG files import straight into Figma: drag one onto the canvas and every box and label becomes an editable layer.

| Screen | Wireframe | Built screen |
|---|---|---|
| Dashboard | [SVG](wireframes/01-dashboard.svg) | [Screenshot](../docs/screenshots/01-dashboard.png) |
| Borrower profile | [SVG](wireframes/02-borrower-profile.svg) | [Screenshot](../docs/screenshots/03-borrower-profile.png) |
| Collection workflow | [SVG](wireframes/03-collection-workflow.svg) | [Screenshot](../docs/screenshots/05-case-workflow.png) |
| Agent dashboard | [SVG](wireframes/04-agent-dashboard.svg) | [Screenshot](../docs/screenshots/08-agents.png) |

The running app is the interactive prototype.

## Why each screen works this way

The numbers match the markers on the wireframes.

### Dashboard
![Dashboard wireframe](wireframes/01-dashboard.svg)

1. Filters sit in one row and are saved in the page address, so a filtered view can be shared.
2. Six KPIs, each with its formula behind an "i" button.
3. The ageing strip shows the whole book on one line. It is the first thing a collections manager needs, so it gets the most space.
4. The overdue balance is shown as a sum that always adds up. This builds trust in the other numbers.

### Borrower profile
![Borrower profile wireframe](wireframes/02-borrower-profile.svg)

1. One button leads to the open case.
2. The segment always comes with its rule and a suggested action.
3. Each EMI is one block, so a pattern of late payment is visible before reading the table.

### Collection workflow
![Collection workflow wireframe](wireframes/03-collection-workflow.svg)

1. The steps show where the case is and what remains.
2. One sentence says what to do now, with one main button. Other actions are quieter.
3. History is always visible, so an agent does not ask the borrower to repeat themselves.

### Agent dashboard
![Agent dashboard wireframe](wireframes/04-agent-dashboard.svg)

1. Bottlenecks come before the table, with the rule that triggered them.
2. The table shows effort and result side by side, so rupees are not the only measure.
3. A line marks full capacity, so overload is obvious.

## Screen specifications for Figma

| Item | Value |
|---|---|
| Frame | 1440 px wide. Sidebar 224, content up to 1360, page padding 28 |
| Phone | 390 px wide. Sidebar becomes a top bar and grids become one or two columns |
| Grid | 4 px base. Gaps of 16 between panels, 20 inside panels |
| Corners | Panels 8, buttons and inputs 6, bars 4 |
| Typeface | Hanken Grotesk (open source) with same-width figures |
| Text sizes | Page title 26 bold, KPI 25 bold, panel title 16 bold, body 14, small 13 |
| Buttons and inputs | 36 px high |
| Table rows | 48 px high, header 40 |

| Colour | Hex | Meaning |
|---|---|---|
| Pine | `#0E3B38` | Sidebar, selected stage |
| Teal | `#00897B` | Money received, on time, done |
| Rust 1 to 4 | `#E89A5B` `#D06F2C` `#A94C17` `#702F0E` | Overdue. Darker means older: 1–30, 31–60, 61–90, 90+ |
| Iris | `#4F63C6` | Work in progress |
| Ink and body | `#16232B` `#43525B` | Text |
| Canvas and line | `#F3F6F6` `#DDE4E6` | Background and borders |

**One colour rule runs through the product:** teal always means money in, and rust always means money late. The chart colours were checked for colour-blind separation, and every status also has a text label.

## States to design

| State | What the user sees |
|---|---|
| Loading | Grey blocks in the shape of the page. Old results stay visible while new ones load |
| Empty | "No cases here. This queue is clear." plus how to see more |
| Error | What failed and a "Try again" button |
| Refused input | The reason, inside the form, with nothing lost |
| Success | A short message that repeats the action: "Promise recorded" |
