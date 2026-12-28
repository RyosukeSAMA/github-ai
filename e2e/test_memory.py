from playwright.sync_api import Page, expect


def test_memory_filter_and_correct_scope(page: Page, live_server_url):
    page.goto(live_server_url, wait_until="networkidle")
    page.locator("#toggle-settings").click()
    page.locator('[data-tab="memory"]').click()
    page.locator("#memory-role").select_option("global")
    page.locator("#memory-content").fill("Apollo memscopefixture release")
    page.locator("#memory-save").click()
    record = page.locator("#memory-list .memory-item").filter(has_text="memscopefixture")
    expect(record.locator(".memory-role")).to_have_text("global")
    page.locator("#memory-filter-role").select_option("global")
    page.locator("#memory-filter-source").select_option("manual")
    with page.expect_response("**/api/memory?query=memscopefixture*"):
        page.locator("#memory-search").fill("memscopefixture")
    expect(page.locator("#memory-status-pill")).to_have_text("manual")
    expect(page.locator("#memory-list .memory-item")).to_have_count(1)
    record.locator("[data-memory-target]").select_option("athena")
    record.get_by_role("button", name="Change scope").click()
    expect(page.locator("#memory-feedback")).to_contain_text("moved to Athena")
    expect(record).to_have_count(0)
    page.locator("#memory-filter-role").select_option("athena")
    expect(record.locator(".memory-role")).to_have_text("Athena")
    record.locator("[data-memory-delete]").click()
    expect(record).to_have_count(0)
