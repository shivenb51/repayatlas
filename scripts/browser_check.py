"""Clicks through the running app as a manager and as an agent, and saves the screenshots.

Needs both servers running and:  pip install playwright && playwright install chromium
Run:  python scripts/browser_check.py            (it changes data, so run `python -m seed.run` afterwards)
"""
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = "http://localhost:5173"
SHOTS = Path(__file__).resolve().parents[1] / "docs/screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)


def sign_in(page, role):
    page.goto(f"{BASE}/login")
    page.get_by_role("button", name=role).click()
    page.get_by_role("button", name="Sign in", exact=True).click()


def shot(page, name, full=True):
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(300)
    page.locator("[aria-live=polite]").evaluate("e => e.style.visibility = 'hidden'")      # keep toasts out of the picture
    page.screenshot(path=SHOTS / f"{name}.png", full_page=full)
    page.locator("[aria-live=polite]").evaluate("e => e.style.visibility = ''")


def download(page, button):
    with page.expect_download() as d:
        page.get_by_role("button", name=button).click()
    text = Path(d.value.path()).read_text(encoding="utf-8-sig")
    assert text.count("\n") > 1, f"{button} is empty"
    print(f"  {d.value.suggested_filename}: {text.count(chr(10)) - 1} rows")


def open_first_row(page):
    page.wait_for_load_state("networkidle")              # the old rows stay visible until the new ones arrive
    page.wait_for_timeout(200)
    page.locator("tbody tr").first.click()


def manager_tour(page):
    page.goto(f"{BASE}/login")
    shot(page, "00-login", full=False)
    page.get_by_label("Password").fill("wrong")
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("incorrect")
    sign_in(page, "Collections manager")

    expect(page.get_by_role("heading", name="Delinquency ageing")).to_be_visible()
    # Take these first, while the numbers still match a freshly seeded database.
    for name, path in (("08-agents", "agents"), ("09-analytics", "analytics"), ("01-dashboard", "dashboard")):
        page.goto(f"{BASE}/{path}")
        page.mouse.move(0, 0)
        shot(page, name)
    download(page, "Export KPIs")
    recovered = page.get_by_test_id("kpi-Amount recovered")
    before = recovered.inner_text()
    page.get_by_role("combobox", name="Loan type").select_option("Business loan")
    expect(recovered).not_to_have_text(before)
    page.get_by_role("combobox", name="Repayment status").select_option("NPA")
    page.get_by_role("combobox", name="Period").select_option("Last 90 days")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Reset filters").click()
    expect(recovered).to_contain_text("vs prior")
    page.get_by_role("link", name=re.compile("^90\\+ days past due")).click()
    expect(page).to_have_url(re.compile("bucket=90"))

    page.get_by_role("link", name="Borrowers", exact=True).click()
    shot(page, "02-borrowers")
    page.get_by_role("searchbox").fill("BR-1005")
    expect(page.get_by_text("1 borrower", exact=True)).to_be_visible()
    page.get_by_role("button", name="Reset filters").click()
    page.get_by_role("button", name="Loan amount").click()
    expect(page).to_have_url(re.compile("sort=principal"))
    page.get_by_role("button", name="Next page").click()
    expect(page.get_by_text("Page 2 of 67")).to_be_visible()
    page.get_by_role("combobox", name="Segment").select_option("At risk")
    expect(page.get_by_text("Suggested action")).to_be_visible()
    download(page, "Export this list")
    open_first_row(page)
    expect(page.get_by_role("heading", name="Repayment history")).to_be_visible()
    shot(page, "03-borrower-profile")
    page.get_by_role("button", name=re.compile("Show all")).click()
    expect(page.get_by_role("button", name="Show recent")).to_be_visible()

    page.get_by_role("link", name="Cases", exact=True).click()
    shot(page, "04-cases")
    download(page, "Export all cases")
    page.get_by_role("button", name=re.compile("^Escalated")).click()
    expect(page).to_have_url(re.compile("status=escalated"))
    page.get_by_role("combobox", name="Work queue").select_option("unassigned")
    open_first_row(page)

    # one case, all the way from "nobody owns it" to "resolved"
    expect(page.get_by_text("Nobody owns this case yet")).to_be_visible()
    page.get_by_role("button", name="Assign case").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_role("button", name="Assign case").click()
    expect(dialog.get_by_role("alert")).to_contain_text("Choose an agent")
    dialog.get_by_role("combobox", name="Agent").select_option(index=1)
    dialog.get_by_role("button", name="Assign case").click()
    expect(page.get_by_text("Case assigned")).to_be_visible()

    page.get_by_role("button", name="Schedule follow-up").click()
    dialog.get_by_role("combobox", name="Channel").select_option("WhatsApp")
    expect(dialog.get_by_text("nothing is sent")).to_be_visible()
    dialog.get_by_label("Time").fill("21:30")
    dialog.get_by_role("button", name="Schedule follow-up").click()
    expect(dialog.get_by_role("alert")).to_contain_text("between 08:00 and 19:00")
    page.wait_for_timeout(300)
    page.screenshot(path=SHOTS / "06-contact-window-rule.png")
    dialog.get_by_label("Time").fill("11:00")
    dialog.get_by_role("button", name="Schedule follow-up").click()
    page.get_by_role("button", name="Log result").click()
    dialog.get_by_label("Notes (optional)").fill("Salary is credited on the 2nd")
    dialog.get_by_role("button", name="Save result").click()
    expect(page.get_by_text("spoke with borrower. Salary")).to_be_visible()
    page.get_by_role("button", name="Record promise").click()
    dialog.get_by_role("button", name="Record promise").click()
    expect(page.get_by_text("The borrower promised")).to_be_visible()
    shot(page, "05-case-workflow")
    page.get_by_role("button", name="Escalate").click()
    dialog.get_by_label("Reason").fill("Large balance")
    dialog.get_by_role("button", name="Escalate case").click()
    expect(page.get_by_text("needs senior attention")).to_be_visible()
    page.get_by_role("button", name="Return to follow-up").click()
    dialog.get_by_label("Reason").fill("Promise is still live")
    dialog.get_by_role("button", name="Return case").click()
    page.get_by_role("button", name="Reassign").click()
    dialog.get_by_role("combobox", name="Agent").select_option(index=2)
    dialog.get_by_role("button", name="Reassign case").click()
    expect(dialog).to_be_hidden()
    page.get_by_role("button", name="Record payment").click()
    dialog.get_by_label("Amount (₹)").fill("99999999")
    dialog.get_by_role("button", name="Record payment").click()
    expect(dialog.get_by_role("alert")).to_contain_text("is overdue")
    dialog.get_by_label("Amount (₹)").fill("500")
    dialog.get_by_role("button", name="Record payment").click()
    expect(page.get_by_text("Simulated payment of ₹500")).to_be_visible()
    page.get_by_role("button", name="Record payment").click()
    dialog.get_by_role("button", name="Record payment").click()
    expect(page.get_by_text("Case resolved")).to_be_visible()
    expect(page.get_by_text("No action is needed")).to_be_visible()
    shot(page, "07-case-resolved")

    # a borrower 1 to 4 days late has no automatic case, so a manager can start one
    page.goto(f"{BASE}/borrowers?bucket=1-30&sort=dpd&order=asc")
    open_first_row(page)
    page.get_by_role("button", name="Start a collections case").click()
    expect(page.get_by_text("Nobody owns this case yet")).to_be_visible()

    page.get_by_role("link", name="Agents", exact=True).click()
    expect(page.get_by_role("heading", name="Agent comparison")).to_be_visible()
    download(page, "Export agents")
    page.get_by_role("link", name="Analytics", exact=True).click()
    expect(page.get_by_role("heading", name="Repayment funnel")).to_be_visible()
    for name in ("KPI summary", "Monthly trend", "Agent performance", "All cases", "All borrowers"):
        download(page, name)
    page.goto(f"{BASE}/cases/999999")
    expect(page.get_by_role("alert")).to_contain_text("Case not found")
    page.get_by_role("button", name="Sign out").last.click()
    expect(page).to_have_url(re.compile("/login"))


def agent_tour(page):
    sign_in(page, "Collection agent")
    expect(page.get_by_role("heading", name="My cases")).to_be_visible()
    expect(page.get_by_role("link", name="Dashboard")).to_have_count(0)
    shot(page, "10-agent-view")
    page.goto(f"{BASE}/analytics")                       # managers only: agents are sent back to their queue
    expect(page).to_have_url(re.compile("/cases"))
    open_first_row(page)
    expect(page.get_by_text("Next step:")).to_be_visible()
    expect(page.get_by_role("button", name="Reassign")).to_have_count(0)


def phone_check(page):
    sign_in(page, "Collections manager")
    for path in ("dashboard", "borrowers", "cases", "agents", "analytics"):
        page.goto(f"{BASE}/{path}")
        page.wait_for_load_state("networkidle")
        width = page.evaluate("document.documentElement.scrollWidth")
        assert width <= 390, f"/{path} scrolls sideways on a phone ({width}px)"


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for tour, size in ((manager_tour, (1440, 900)), (agent_tour, (1440, 900)), (phone_check, (390, 844))):
            page = browser.new_page(viewport={"width": size[0], "height": size[1]}, locale="en-IN", accept_downloads=True)
            problems = []
            page.on("pageerror", lambda e: problems.append(str(e)))
            page.on("console", lambda m: problems.append(m.text) if m.type == "error" and "status of 4" not in m.text else None)
            tour(page)
            assert not problems, problems
            print(f"{tour.__name__}: passed")
        browser.close()
