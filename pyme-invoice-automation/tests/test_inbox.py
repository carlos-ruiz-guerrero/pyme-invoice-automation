from datetime import date

from invoice_automation.inbox import gmail_query


def test_gmail_query_adds_date_filter():
    assert gmail_query("has:attachment filename:pdf", date(2026, 1, 5)) == \
        "has:attachment filename:pdf after:2026/01/05"
