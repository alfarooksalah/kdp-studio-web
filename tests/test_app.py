"""The web routes answer, and the upload cap follows the environment."""
import importlib

import pytest

import app as app_module


@pytest.fixture()
def client():
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


def test_home_page_lists_the_tools(client):
    body = client.get("/").get_data(as_text=True)
    assert "KDP Studio" in body
    for route in ("check-interior", "check-cover", "cover-calc", "royalty",
                  "metadata", "fix-bleed", "cover-template"):
        assert route in body


@pytest.mark.parametrize("route", ["/check-interior", "/check-cover", "/cover-calc",
                                   "/royalty", "/metadata", "/fix-bleed",
                                   "/cover-template"])
def test_every_form_page_renders(client, route):
    assert client.get(route).status_code == 200


def test_royalty_form_reports_the_fixed_numbers(client):
    body = client.post("/royalty", data={"price": "9.99", "pages": "110",
                                         "ink": "black", "trim": "8.5x11"}).get_data(as_text=True)
    assert "$2.84" in body and "$3.15" in body


def test_fix_bleed_route_refuses_a_vector_book_with_a_sentence(client, tmp_path):
    """The refusal has to reach the person who uploaded the file, not just
    the library: the route turns it into a message on the form."""
    import io

    import pdfhelpers

    pdf = pdfhelpers.with_text(str(tmp_path / "vector.pdf"), pages=24,
                               width=432, height=648, text="real text")
    with open(pdf, "rb") as fh:
        data = {"src": (io.BytesIO(fh.read()), "book.pdf"), "trim": "6x9"}
    resp = client.post("/fix-bleed", data=data, content_type="multipart/form-data")
    assert resp.status_code == 400
    assert "stop being" in resp.get_data(as_text=True)


def test_royalty_route_uses_the_regular_trim_colour_rate(client):
    body = client.post("/royalty", data={"price": "14.99", "pages": "100",
                                         "ink": "color", "trim": "6x9"}).get_data(as_text=True)
    assert "$3.55" in body and "$5.44" in body


def test_cover_calc_reports_standard_colour_by_default(client):
    body = client.post("/cover-calc", data={"trim": "8.5x11", "pages": "110",
                                            "ink": "color", "paper": "white"}).get_data(as_text=True)
    assert "0.2477" in body


def test_upload_cap_follows_the_environment(monkeypatch):
    monkeypatch.setenv("KDP_MAX_UPLOAD_MB", "40")
    reloaded = importlib.reload(app_module)
    assert reloaded.app.config["MAX_CONTENT_LENGTH"] == 40 * 1024 * 1024
    monkeypatch.delenv("KDP_MAX_UPLOAD_MB")
    importlib.reload(app_module)


def test_non_pdf_upload_is_refused(client, tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("not a pdf")
    with open(bad, "rb") as handle:
        response = client.post("/check-interior",
                               data={"interior": (handle, "notes.txt"),
                                     "trim": "8.5x11", "pages": "24",
                                     "ink": "black", "paper": "white"},
                               content_type="multipart/form-data")
    assert response.status_code == 400
