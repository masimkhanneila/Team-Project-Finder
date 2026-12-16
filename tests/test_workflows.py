"""Required tests plus business-rule, ownership and persistence checks."""
from tests.conftest import signup, login, create_project


def test_register_success(client):
    user = signup(client, "Student One", "student@example.com")
    assert user["email"] == "student@example.com"
    assert "password" not in user and "password_hash" not in user


def test_login_and_me(client):
    signup(client, "Student One", "student@example.com")
    headers = login(client, "student@example.com")
    assert client.get("/api/auth/me", headers=headers).json()["full_name"] == "Student One"


def test_missing_or_invalid_token_is_unauthorized(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization":"Bearer invalid-token"}).status_code == 401
    assert client.post("/api/projects", json={}).status_code == 401


def test_project_creation_and_read(client, accounts):
    owner, _, _ = accounts
    created = create_project(client, owner)
    fetched = client.get(f"/api/projects/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["members_count"] == 1  # creator counts
    assert fetched.json()["spots_left"] == 2
    assert len(fetched.json()["members"]) == 1
    assert client.get("/api/projects").json()[0]["title"] == "Campus Study Tool"


def test_other_user_cannot_update_or_delete_project(client, accounts):
    owner, outsider, _ = accounts
    project = create_project(client, owner)
    assert client.patch(f"/api/projects/{project['id']}", headers=outsider, json={"title":"Hacked"}).status_code == 403
    assert client.delete(f"/api/projects/{project['id']}", headers=outsider).status_code == 403
    assert client.get(f"/api/projects/{project['id']}").json()["title"] == "Campus Study Tool"


def test_project_validation(client, accounts):
    owner, _, _ = accounts
    bad = client.post("/api/projects", headers=owner, json={
        "title":"X", "description":"short", "skills_required":" ",
        "category":"Technology", "team_size":0
    })
    assert bad.status_code == 422


def test_self_application_rejected(client, accounts):
    owner, _, _ = accounts
    project = create_project(client, owner)
    r = client.post(f"/api/projects/{project['id']}/apply", headers=owner, json={"message":"Let me in"})
    assert r.status_code == 409


def test_duplicate_application_rejected(client, accounts):
    owner, person, _ = accounts
    project = create_project(client, owner)
    route = f"/api/projects/{project['id']}/apply"
    assert client.post(route, headers=person, json={}).status_code == 201
    assert client.post(route, headers=person, json={}).status_code == 409


def test_accept_application_and_team_member_list(client, accounts):
    owner, person, _ = accounts
    project = create_project(client, owner, size=2)
    application = client.post(f"/api/projects/{project['id']}/apply", headers=person, json={"message":"I know HTML"}).json()
    url = f"/api/projects/{project['id']}/applications/{application['id']}"
    assert client.patch(url, headers=owner, json={"status":"accepted"}).status_code == 200
    team = client.get(f"/api/projects/{project['id']}/members").json()
    assert len(team) == 2
    assert team[0]["is_creator"] and not team[1]["is_creator"]
    assert client.get(f"/api/projects/{project['id']}").json()["spots_left"] == 0


def test_team_full_cannot_accept_second_applicant(client, accounts):
    owner, first, second = accounts
    project = create_project(client, owner, size=2)
    url = f"/api/projects/{project['id']}/apply"
    a = client.post(url, headers=first, json={}).json()
    b = client.post(url, headers=second, json={}).json()
    decision = f"/api/projects/{project['id']}/applications/"
    assert client.patch(decision + str(a["id"]), headers=owner, json={"status":"accepted"}).status_code == 200
    assert client.patch(decision + str(b["id"]), headers=owner, json={"status":"accepted"}).status_code == 409
    assert client.get(f"/api/projects/{project['id']}").json()["members_count"] == 2


def test_unauthorized_decision_or_applications_list(client, accounts):
    owner, person, outsider = accounts
    project = create_project(client, owner)
    application = client.post(f"/api/projects/{project['id']}/apply", headers=person, json={}).json()
    assert client.get(f"/api/projects/{project['id']}/applications", headers=outsider).status_code == 403
    assert client.patch(f"/api/projects/{project['id']}/applications/{application['id']}", headers=outsider, json={"status":"accepted"}).status_code == 403


def test_rejected_application_cannot_transition_again(client, accounts):
    owner, person, _ = accounts
    project = create_project(client, owner)
    application = client.post(f"/api/projects/{project['id']}/apply", headers=person, json={}).json()
    url = f"/api/projects/{project['id']}/applications/{application['id']}"
    assert client.patch(url, headers=owner, json={"status":"rejected"}).status_code == 200
    assert client.patch(url, headers=owner, json={"status":"accepted"}).status_code == 409


def test_cannot_reduce_team_size_below_accepted_members(client, accounts):
    owner, person, second = accounts
    project = create_project(client, owner, size=3)
    for user in (person, second):
        app = client.post(f"/api/projects/{project['id']}/apply", headers=user, json={}).json()
        assert client.patch(f"/api/projects/{project['id']}/applications/{app['id']}", headers=owner, json={"status":"accepted"}).status_code == 200
    assert client.patch(f"/api/projects/{project['id']}", headers=owner, json={"team_size":2}).status_code == 409


def test_withdraw_application_and_reapply(client, accounts):
    owner, person, _ = accounts
    project = create_project(client, owner)
    url = f"/api/projects/{project['id']}/apply"
    application = client.post(url, headers=person, json={}).json()
    assert client.delete(f"/api/applications/{application['id']}", headers=person).status_code == 204
    assert client.post(url, headers=person, json={}).status_code == 201


def test_search_filter_and_crud(client, accounts):
    owner, _, _ = accounts
    project = create_project(client, owner)
    assert len(client.get("/api/projects?q=python").json()) == 1
    assert len(client.get("/api/projects?category=Research").json()) == 0
    assert client.patch(f"/api/projects/{project['id']}", headers=owner, json={"title":"Updated title"}).json()["title"] == "Updated title"
    assert client.delete(f"/api/projects/{project['id']}", headers=owner).status_code == 204
    assert client.get(f"/api/projects/{project['id']}").status_code == 404


def test_accepted_applicant_cannot_withdraw_and_reuse_application(client, accounts):
    owner, person, _ = accounts
    project = create_project(client, owner)
    application = client.post(f"/api/projects/{project['id']}/apply", headers=person, json={}).json()
    client.patch(f"/api/projects/{project['id']}/applications/{application['id']}", headers=owner, json={"status":"accepted"})
    assert client.delete(f"/api/applications/{application['id']}", headers=person).status_code == 409
    assert client.post(f"/api/projects/{project['id']}/apply", headers=person, json={}).status_code == 409


def test_community_workflow(client, accounts):
    owner, student, other = accounts
    profile = client.patch('/api/profile', headers=student, json={'skills':'Python, SQL','bio':'Backend student','preferred_role':'Backend','available':True})
    assert profile.status_code == 200
    sid = profile.json()['id']
    directory = client.get('/api/students?q=Python', headers=owner).json()
    assert any(p['id'] == sid and 'email' not in p for p in directory)
    p = client.post('/api/projects', headers=owner, json={'title':'New project','description':'A project for university students','skills_required':'Python, SQL','team_size':3,'roles':'Backend, Designer'}).json()
    pid = p['id']
    assert client.put(f'/api/saved/{pid}', headers=student).status_code == 204
    # Saving twice is idempotent and must not create duplicate bookmarks.
    assert client.put(f'/api/saved/{pid}', headers=student).status_code == 204
    assert [item['id'] for item in client.get('/api/saved', headers=student).json()] == [pid]
    assert client.get('/api/saved',headers=other).json() == []
    assert client.delete(f'/api/saved/{pid}',headers=student).status_code == 204
    # Removing an already-absent bookmark is also safe.
    assert client.delete(f'/api/saved/{pid}',headers=student).status_code == 204
    assert client.get('/api/saved', headers=student).json() == []
    assert client.get('/api/saved').status_code == 401
    assert client.put(f'/api/saved/{pid}').status_code == 401
    assert client.delete(f'/api/saved/{pid}').status_code == 401
    assert client.post(f'/api/projects/{pid}/invite',headers=other,json={'student_id':sid,'role':'backend'}).status_code == 403
    invite = client.post(f'/api/projects/{pid}/invite',headers=owner,json={'student_id':sid,'role':'Backend'})
    assert invite.status_code == 201, invite.text
    aid = invite.json()['id']
    rival = client.post(f'/api/projects/{pid}/apply',headers=other,json={'role':'Backend'})
    assert rival.status_code == 201
    assert client.patch(f'/api/projects/{pid}/applications/{aid}',headers=owner,json={'status':'accepted'}).status_code == 403
    assert client.patch(f'/api/projects/{pid}/applications/{aid}',headers=student,json={'status':'accepted'}).status_code == 200
    assert client.patch(f'/api/projects/{pid}/applications/{rival.json()["id"]}',headers=owner,json={'status':'accepted'}).status_code == 409
    assert client.get('/api/teams',headers=student).json()[0]['id'] == pid
    assert client.get(f'/api/projects/{pid}').json()['open_roles'] == ['designer']


def test_edit_roles_after_general_member_joins(client, accounts):
    owner, first, second = accounts
    p = create_project(client, owner, size=3)
    url = f"/api/projects/{p['id']}"
    a = client.post(url + "/apply", headers=first, json={}).json()
    assert client.patch(url + f"/applications/{a['id']}", headers=owner, json={"status":"accepted"}).status_code == 200
    assert client.patch(url, headers=owner, json={"roles":"Frontend, Backend"}).status_code == 409
    r = client.patch(url, headers=owner, json={"roles":"Frontend"})
    assert r.status_code == 200, r.text
    assert r.json()["open_roles"] == ["frontend"]
    b = client.post(url + "/apply", headers=second, json={"role":"Frontend"}).json()
    assert client.patch(url, headers=owner, json={"roles":"Designer"}).status_code == 409
    assert client.patch(url + f"/applications/{b['id']}", headers=owner, json={"status":"accepted"}).status_code == 200
    assert client.patch(url, headers=owner, json={"roles":""}).status_code == 409
    assert client.get(url).json()["members_count"] == 3


def test_delete_project_cleans_applications_and_saved_projects(client, accounts):
    owner, person, other = accounts
    p = create_project(client, owner)
    keep = create_project(client, owner)
    for project in (p, keep):
        pid = project["id"]
        assert client.post(f"/api/projects/{pid}/apply", headers=person, json={}).status_code == 201
        assert client.put(f"/api/saved/{pid}", headers=person).status_code == 204
    assert client.delete(f"/api/projects/{p['id']}", headers=owner).status_code == 204
    mine = client.get("/api/applications/mine", headers=person)
    assert mine.status_code == 200, mine.text
    assert [a["project_id"] for a in mine.json()] == [keep["id"]]
    assert [p["id"] for p in client.get("/api/saved", headers=person).json()] == [keep["id"]]
