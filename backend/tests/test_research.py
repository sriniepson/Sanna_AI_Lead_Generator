from app.agents.research import analyse_html

HTML = """<html><head><title>Acme Clinic</title></head><body>
<a href="/contact-us">Contact</a><p>Email info@acme.in or sales@acme.in. Call +91 98450 12345</p></body></html>"""


def test_analyse_html():
    a = analyse_html(HTML, "https://acme.in")
    assert a["title"] == "Acme Clinic"
    assert a["email"] == "info@acme.in"
    assert a["contact_url"] == "https://acme.in/contact-us"
    assert not a["has_viewport"] and not a["description"]
    assert a["phone"]
