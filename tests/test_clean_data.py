"""Unit tests for conservative scheme parsers."""
from app.parsers import (
    normalize_state,
    parse_age_bounds,
    parse_category,
    parse_documents,
    parse_gender,
    parse_income_limit,
    parse_occupation,
    strip_html,
    strip_markdown,
)


def test_strip_html():
    assert strip_html("<p>Hello &amp; <b>world</b></p>") == "Hello & world"
    assert strip_html("null") == ""
    assert strip_html(None) == ""


def test_strip_markdown():
    assert strip_markdown("**Access to Micro-Loan:** Rs 10,000") == "Access to Micro-Loan: Rs 10,000"
    assert strip_markdown("> __Important__ note") == "Important note"


def test_normalize_state():
    assert normalize_state("NCT of Delhi") == "Delhi"
    assert normalize_state("Orissa") == "Odisha"
    assert normalize_state("central") == "Central"
    assert normalize_state("") == "unknown"


def test_parse_age_bounds():
    assert parse_age_bounds("18", "60") == (18, 60)
    assert parse_age_bounds("null", "null", "Age between 21 to 45 years") == (21, 45)
    assert parse_age_bounds("null", "null", "No age mentioned") == ("unknown", "unknown")
    assert parse_age_bounds("70", "20") == ("unknown", "unknown")
    assert parse_age_bounds("inf", "nan") == ("unknown", "unknown")


def test_parse_gender():
    assert parse_gender("female") == "female"
    assert parse_gender("all", "Only for women entrepreneurs") == "female"
    assert parse_gender("all", "Open to all citizens") == "all"
    assert parse_gender("null") == "unknown"


def test_parse_category():
    assert parse_category('["SC","ST"]') == ["SC", "ST"]
    assert parse_category("[]") == "unknown"
    assert parse_category('["SC","ST","OBC","General"]') == "unknown"


def test_parse_income_limit():
    assert parse_income_limit("250000") == 250000
    assert parse_income_limit("null", "Annual family income below Rs. 2.5 lakh") == 250000
    assert parse_income_limit("null", "No income cap") == "unknown"


def test_parse_occupation():
    assert parse_occupation("PM Kisan", "For small and marginal farmers") == "farmer"
    assert parse_occupation("General Pension", "For all senior citizens") == "unknown"


def test_parse_documents():
    docs = parse_documents("1. Aadhaar Card; 2. Ration Card | Bank Passbook")
    assert docs == ["Aadhaar Card", "Ration Card", "Bank Passbook"]
    html_docs = parse_documents("<ul><li>Aadhaar Card</li><li>Income Certificate</li></ul>")
    assert html_docs == ["Aadhaar Card", "Income Certificate"]
