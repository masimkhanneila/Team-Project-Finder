"""Edge cases for applications, invitations and team capacity."""
from tests.conftest import create_project


def make_available(client, headers):
    r = client.patch("/api/profile", headers=headers, json={"available": True})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def apply_to(client, project_id, headers, role=""):
    return client.post(f"/api/projects/{project_id}/apply", headers=headers, json={"role": role})


def invite(client, project_id, owner, student_id):
    return client.post(f"/api/projects/{project_id}/invite", headers=owner, json={"student_id": student_id})


def decide(client, project_id, application_id, headers, status):
    return client.patch(
        f"/api/projects/{project_id}/applications/{application_id}",
        headers=headers, json={"status": status},
    )


def test_cannot_apply_for_occupied_role(client, accounts):
    owner, first, second = accounts
    pid = create_project(client, owner)["id"]
    r = client.patch(f"/api/projects/{pid}", headers=owner, json={"roles": "Backend, Designer"})
    assert r.status_code == 200, r.text
    a = apply_to(client, pid, first, "Backend").json()
    assert decide(client, pid, a["id"], owner, "accepted").status_code == 200

    r = apply_to(client, pid, second, "Backend")
    assert r.status_code == 409
    assert r.json()["detail"] == "Select an available role"
    assert apply_to(client, pid, second, "Designer").status_code == 201


def test_invalid_decision_keeps_application_pending(client, accounts):
    owner, person, _ = accounts
    pid = create_project(client, owner)["id"]
    a = apply_to(client, pid, person).json()

    assert decide(client, pid, a["id"], owner, "maybe").status_code == 422
    mine = client.get("/api/applications/mine", headers=person).json()
    assert mine[0]["status"] == "pending"


def test_student_can_reject_invitation(client, accounts):
    owner, student, _ = accounts
    sid = make_available(client, student)
    pid = create_project(client, owner)["id"]
    inv = invite(client, pid, owner, sid)
    assert inv.status_code == 201, inv.text

    r = decide(client, pid, inv.json()["id"], student, "rejected")
    assert r.status_code == 200
    assert r.json()["status"] == "rejected"
    assert client.get(f"/api/projects/{pid}").json()["members_count"] == 1
    assert decide(client, pid, inv.json()["id"], student, "accepted").status_code == 409


def test_only_invited_student_can_decide(client, accounts):
    owner, student, outsider = accounts
    sid = make_available(client, student)
    pid = create_project(client, owner)["id"]
    inv = invite(client, pid, owner, sid).json()

    assert decide(client, pid, inv["id"], owner, "accepted").status_code == 403
    assert decide(client, pid, inv["id"], outsider, "rejected").status_code == 403


def test_cannot_invite_unavailable_student(client, accounts):
    owner, student, _ = accounts
    sid = client.get("/api/auth/me", headers=student).json()["id"]
    pid = create_project(client, owner)["id"]

    r = invite(client, pid, owner, sid)
    assert r.status_code == 409
    assert r.json()["detail"] == "Student is not available"


def test_cannot_accept_invitation_when_team_is_full(client, accounts):
    owner, student, other = accounts
    sid = make_available(client, student)
    pid = create_project(client, owner, size=2)["id"]
    inv = invite(client, pid, owner, sid).json()
    a = apply_to(client, pid, other).json()
    assert decide(client, pid, a["id"], owner, "accepted").status_code == 200

    r = decide(client, pid, inv["id"], student, "accepted")
    assert r.status_code == 409
    assert r.json()["detail"] == "Cannot accept: team capacity reached"


def test_cannot_accept_when_recruitment_is_closed(client, accounts):
    owner, person, _ = accounts
    pid = create_project(client, owner)["id"]
    a = apply_to(client, pid, person).json()
    r = client.patch(f"/api/projects/{pid}", headers=owner, json={"is_open": False})
    assert r.status_code == 200, r.text

    r = decide(client, pid, a["id"], owner, "accepted")
    assert r.status_code == 409
    assert r.json()["detail"] == "Reopen the project before accepting applicants"


def test_cannot_withdraw_someone_elses_application(client, accounts):
    owner, person, outsider = accounts
    pid = create_project(client, owner)["id"]
    a = apply_to(client, pid, person).json()

    r = client.delete(f"/api/applications/{a['id']}", headers=outsider)
    assert r.status_code == 403
