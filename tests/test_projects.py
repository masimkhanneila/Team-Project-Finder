"""Project management and discovery: CRUD, ownership, validation, search, filters, saved projects."""
import pytest
from tests.conftest import create_project


def publish(client, headers, **changes):
    data = {
        "title": "Campus Study Tool", "description": "A planning application for university teams.",
        "skills_required": "Python, HTML, CSS", "category": "Technology", "team_size": 3,
    }
    return client.post("/api/projects", headers=headers, json={**data, **changes})


def titles(client, **params):
    response = client.get("/api/projects", params=params)
    assert response.status_code == 200, response.text
    return [project["title"] for project in response.json()]


def test_owner_can_update_every_field_and_partial_update_keeps_the_rest(client, accounts):
    owner, _, _ = accounts
    url = f"/api/projects/{create_project(client, owner)['id']}"
    changes = {
        "title": "New title", "description": "A completely new description.", "skills_required": "Figma",
        "category": "Design", "team_size": 5, "is_open": False, "roles": "Designer",
    }
    assert client.patch(url, headers=owner, json=changes).status_code == 200
    assert client.patch(url, headers=owner, json={"title": "Final title"}).status_code == 200
    saved = client.get(url).json()
    assert {name: saved[name] for name in changes} == {**changes, "title": "Final title"}


def test_anonymous_cannot_update_or_delete_project(client, accounts):
    owner, _, _ = accounts
    url = f"/api/projects/{create_project(client, owner)['id']}"
    assert client.patch(url, json={"title": "Hacked"}).status_code == 401
    assert client.delete(url).status_code == 401
    assert client.get(url).json()["title"] == "Campus Study Tool"


def test_mine_returns_only_own_projects(client, accounts):
    owner, other, _ = accounts
    project = create_project(client, owner)
    assert [p["id"] for p in client.get("/api/projects/mine", headers=owner).json()] == [project["id"]]
    assert client.get("/api/projects/mine", headers=other).json() == []
    assert client.get("/api/projects/mine").status_code == 401


def test_missing_project_returns_404(client, accounts):
    owner, _, _ = accounts
    assert client.get("/api/projects/999").status_code == 404
    assert client.patch("/api/projects/999", headers=owner, json={"title": "Nothing"}).status_code == 404
    assert client.delete("/api/projects/999", headers=owner).status_code == 404
    assert client.put("/api/saved/999", headers=owner).status_code == 404


INVALID_FIELDS = [
    {"title": "ab"}, {"title": "   a   "}, {"title": "x" * 121},
    {"description": "too short"}, {"description": "x" * 3001},
    {"skills_required": "   "}, {"skills_required": " , , "}, {"skills_required": "x" * 251},
    {"category": "Unknown"}, {"team_size": 1}, {"team_size": 13},
    {"roles": "a, b, c"}, {"roles": "x" * 81},
]


@pytest.mark.parametrize("invalid", INVALID_FIELDS, ids=lambda item: f"{next(iter(item))}-{str(next(iter(item.values())))[:9]}")
def test_invalid_field_rejected_on_create_and_update(client, accounts, invalid):
    owner, _, _ = accounts
    assert publish(client, owner, **invalid).status_code == 422
    url = f"/api/projects/{create_project(client, owner)['id']}"
    before = client.get(url).json()
    assert client.patch(url, headers=owner, json=invalid).status_code == 422
    assert client.get(url).json() == before


def test_update_rejects_null(client, accounts):
    owner, _, _ = accounts
    url = f"/api/projects/{create_project(client, owner)['id']}"
    assert client.patch(url, headers=owner, json={"title": None}).status_code == 422


def test_search_matches_title_description_and_skills_ignoring_case(client, accounts):
    owner, _, _ = accounts
    publish(client, owner, title="Solar Charger", description="Portable energy for hikers.", skills_required="Electronics")
    publish(client, owner, title="Book Club", description="Reading group for everybody.", skills_required="Writing")
    assert titles(client, q="SOLAR") == ["Solar Charger"]
    assert titles(client, q="hikers") == ["Solar Charger"]
    assert titles(client, q="electronics") == ["Solar Charger"]
    assert titles(client, q="nothing like this") == []
    # An empty query returns everything, newest first.
    assert titles(client, q="") == titles(client, q="   ") == ["Book Club", "Solar Charger"]


def test_search_treats_percent_and_underscore_as_ordinary_characters(client, accounts):
    owner, _, _ = accounts
    publish(client, owner, title="100% Green", skills_required="snake_case")
    publish(client, owner, title="1000 Trees", skills_required="snakeXcase")
    assert titles(client, q="%") == ["100% Green"]
    assert titles(client, q="_") == ["100% Green"]
    assert titles(client, q="100%") == ["100% Green"]
    assert titles(client, q="snake_case") == ["100% Green"]


def test_category_and_search_filters_combine(client, accounts):
    owner, _, _ = accounts
    publish(client, owner, title="Python Lab", category="Research")
    publish(client, owner, title="Python App", category="Technology")
    publish(client, owner, title="Poster Kit", category="Research", skills_required="Figma")
    assert titles(client, category="Research") == ["Poster Kit", "Python Lab"]
    assert titles(client, category="Research", q="python") == ["Python Lab"]
    assert titles(client, category="Business") == []


def test_open_only_hides_closed_and_full_projects(client, accounts):
    owner, person, _ = accounts
    publish(client, owner, title="Open project")
    publish(client, owner, title="Closed project", is_open=False)
    full = publish(client, owner, title="Full project", team_size=2).json()
    url = f"/api/projects/{full['id']}"
    application = client.post(f"{url}/apply", headers=person, json={}).json()
    assert client.patch(f"{url}/applications/{application['id']}", headers=owner, json={"status": "accepted"}).status_code == 200
    assert titles(client, open_only=True) == ["Open project"]
    assert titles(client, open_only=True, q="full") == []
    assert len(titles(client)) == 3


def test_removing_bookmark_does_not_affect_other_users(client, accounts):
    owner, first, second = accounts
    project_id = create_project(client, owner)["id"]
    for user in (first, second):
        assert client.put(f"/api/saved/{project_id}", headers=user).status_code == 204
    assert client.delete(f"/api/saved/{project_id}", headers=first).status_code == 204
    assert client.get("/api/saved", headers=first).json() == []
    assert [p["id"] for p in client.get("/api/saved", headers=second).json()] == [project_id]


def test_student_discovery_is_opt_in_and_searchable(client, accounts):
    viewer, jamie, taylor = accounts
    profile = {"skills": "Python, snake_case", "preferred_role": "Backend", "bio": "Second year", "available": True}
    assert client.patch("/api/profile", headers=jamie, json=profile).status_code == 200
    assert client.patch("/api/profile", headers=taylor, json={"skills": "Figma", "available": False}).status_code == 200

    def names(headers, q=""):
        response = client.get("/api/students", headers=headers, params={"q": q})
        assert response.status_code == 200, response.text
        assert all("email" not in student and "password_hash" not in student for student in response.json())
        return [student["full_name"] for student in response.json()]

    # Taylor did not opt in; Jamie is never listed to herself.
    assert names(viewer) == ["Jamie Chen"]
    assert names(jamie) == []
    for q in ("jamie", "PYTHON", "backend"):
        assert names(viewer, q) == ["Jamie Chen"]
    assert names(viewer, "figma") == []
    assert client.get("/api/students").status_code == 401


def test_student_search_treats_percent_and_underscore_as_ordinary_characters(client, accounts):
    viewer, jamie, taylor = accounts
    client.patch("/api/profile", headers=jamie, json={"skills": "snake_case", "available": True})
    client.patch("/api/profile", headers=taylor, json={"skills": "snakeXcase", "available": True})
    found = {q: [s["full_name"] for s in client.get("/api/students", headers=viewer, params={"q": q}).json()]
             for q in ("%", "_", "snake_case")}
    assert found == {"%": [], "_": ["Jamie Chen"], "snake_case": ["Jamie Chen"]}
