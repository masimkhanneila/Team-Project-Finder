const CATEGORIES = [
    "Technology",
    "Research",
    "Design",
    "Business",
    "Social Impact",
    "Other"
];

const $ = selector => document.querySelector(selector);

const state = {
    token: sessionStorage.getItem("tpf_token") || "",
    user: null,
    view: "explore",
    projects: [],
    myApplications: [],
    search: "",
    category: "",
    openOnly: false
};

let toastTimer;
let searchTimer;

function escapeHtml(input) {
    const characters = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    };

    return String(input ?? "").replace(
        /[&<>"']/g,
        character => characters[character]
    );
}

function plainText(input) {
    return escapeHtml(input);
}

function abbreviate(text, maxLength) {
    const value = String(text ?? "");

    if (value.length > maxLength) {
        return value.slice(0, maxLength - 1) + "…";
    }

    return value;
}

function formatDate(date) {
    return new Intl.DateTimeFormat(undefined, {
        day: "numeric",
        month: "short",
        year: "numeric"
    }).format(new Date(date));
}

function labelStatus(project) {
    if (!project.is_open) {
        return "Closed";
    }

    if (project.spots_left === 0) {
        return "Full";
    }

    return "Open";
}

function skillsHtml(text) {
    return String(text || "")
        .split(",")
        .map(skill => skill.trim())
        .filter(Boolean)
        .slice(0, 6)
        .map(skill => `
            <span class="skill">${escapeHtml(skill)}</span>
        `)
        .join("");
}

function parseSkills(text) {
    const skills = String(text || "")
        .split(",")
        .map(skill => skill.trim().toLowerCase())
        .filter(Boolean);

    return new Set(skills);
}

function matchScore(project) {
    const requiredSkills = parseSkills(project.skills_required);
    const userSkills = parseSkills(state.user?.skills);

    if (requiredSkills.size === 0) {
        return 0;
    }

    let matchedSkills = 0;

    for (const skill of requiredSkills) {
        if (userSkills.has(skill)) {
            matchedSkills++;
        }
    }

    return Math.round(
        matchedSkills / requiredSkills.size * 100
    );
}

function showToast(message, error = false) {
    const toast = $("#toast");

    toast.textContent = message;
    toast.className = "toast";

    if (error) {
        toast.classList.add("error");
    }

    toast.hidden = false;

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        toast.hidden = true;
    }, 4200);
}

function errorMessage(error) {
    if (error instanceof Error) {
        return error.message;
    }

    return "Something went wrong";
}

async function api(path, options = {}) {
    const method = options.method || "GET";
    const data = options.data;

    const headers = {
        "Accept": "application/json"
    };

    if (data !== undefined) {
        headers["Content-Type"] = "application/json";
    }

    if (state.token) {
        headers["Authorization"] = `Bearer ${state.token}`;
    }

    const requestOptions = {
        method,
        headers
    };

    if (data !== undefined) {
        requestOptions.body = JSON.stringify(data);
    }

    let response;

    try {
        response = await fetch(path, requestOptions);
    } catch {
        throw new Error(
            "Cannot reach the server. Please check your connection."
        );
    }

    if (response.status === 204) {
        return null;
    }

    const body = await response.json().catch(() => ({}));

    if (!response.ok) {
        let detail = body.detail || `Request failed (${response.status})`;

        if (Array.isArray(detail)) {
            detail = detail.map(error => {
                const field = error.loc?.slice(-1)[0] || "Field";
                return `${field}: ${error.msg}`;
            }).join("; ");
        }

        throw new Error(String(detail));
    }

    return body;
}

function updateNav() {
    document.querySelectorAll(".auth-only").forEach(element => {
        element.hidden = !state.user;
    });

    $("#loginBtn").hidden = Boolean(state.user);
    $("#registerBtn").hidden = Boolean(state.user);
    $("#logoutBtn").hidden = !state.user;
    $("#welcome").hidden = !state.user;

    $("#welcome").textContent = state.user
        ? `Hi, ${state.user.full_name.split(" ")[0]}`
        : "";

    document.querySelectorAll("[data-action='nav']").forEach(element => {
        element.classList.toggle(
            "active",
            element.dataset.view === state.view
        );
    });

    $("#filters").hidden = !["explore", "students"].includes(state.view);
    $("#categoryFilter").closest("label").hidden = state.view === "students";
    $("#openFilter").closest("label").hidden = state.view === "students";

    $("#searchInput").placeholder = state.view === "students"
        ? "Search students by name, skill or role…"
        : "Search project names, skills or keywords…";

    const titles = {
        explore: [
            "Find the project that needs your skills.",
            "Browse open teams, see which roles are missing, and request to join."
        ],
        saved: [
            "Saved projects",
            "Return to ideas you like."
        ],
        students: [
            "Discover students",
            "Find available teammates by name or skill."
        ],
        mine: [
            "My teams",
            "Manage projects you lead and teams you joined."
        ],
        applications: [
            "Your applications",
            "Track applications and see which teams have welcomed you."
        ]
    };

    $("#sectionTitle").textContent = titles[state.view][0];
    $("#sectionSubtitle").textContent = titles[state.view][1];
    $("#resultsSummary").textContent = "";
}

function getProjectButtonLabel(project) {
    const isOwner = state.user?.id === project.owner_id;

    const application = state.myApplications.find(
        application => application.project_id === project.id
    );

    const status = labelStatus(project);

    if (isOwner) {
        return "Manage project";
    }

    if (application?.status === "accepted" || state.view === "mine") {
        return "View team";
    }

    if (application?.status === "pending") {
        if (application.invited) {
            return "View invitation";
        }

        return "Application pending";
    }

    if (application?.status === "rejected") {
        return "View application";
    }

    if (status === "Full") {
        return "Team full";
    }

    if (status === "Open") {
        return "Request to join";
    }

    return "View details";
}

function projectCard(project) {
    const status = labelStatus(project);
    const isOwner = state.user?.id === project.owner_id;
    const buttonLabel = getProjectButtonLabel(project);

    const percentage = Math.min(
        100,
        Math.round(project.members_count / project.team_size * 100)
    );

    const categoryClass = escapeHtml(project.category.split(" ")[0]);
    const statusClass = status !== "Open" ? "full" : "";

    let matchHtml = "";
    let rolesHtml = "";

    if (!isOwner && state.user?.skills) {
        matchHtml = `
            <span class="match">
                ${matchScore(project)}% skill match
            </span>
        `;
    }

    if (project.open_roles.length > 0) {
        rolesHtml = `
            Open roles: ${escapeHtml(project.open_roles.join(", "))}
        `;
    }

    return `
        <article class="project-card">
            <div class="card-top">
                <span class="category-pill ${categoryClass}">
                    ${escapeHtml(project.category)}
                </span>
                <span class="status-pill ${statusClass}">
                    ${status}
                </span>
            </div>

            <div>
                <h3 class="card-title">
                    ${escapeHtml(project.title)}
                </h3>
                <p class="card-description">
                    ${escapeHtml(project.description)}
                </p>
            </div>

            <div class="skills">
                ${skillsHtml(project.skills_required)}
            </div>

            ${matchHtml}

            <p class="muted">${rolesHtml}</p>

            <div class="card-bottom">
                <div class="members-line">
                    <span>Team members</span>
                    <b>
                        ${Number(project.members_count)} /
                        ${Number(project.team_size)}
                    </b>
                </div>

                <div class="progress"
                     aria-label="Team is ${percentage} percent full">
                    <span style="width:${percentage}%"></span>
                </div>

                <div class="card-footer">
                    <span class="owner">
                        by <strong>${escapeHtml(project.owner_name)}</strong>
                    </span>

                    <button class="btn btn-outline btn-small"
                            data-action="detail"
                            data-id="${Number(project.id)}">
                        ${buttonLabel}
                    </button>
                </div>
            </div>
        </article>
    `;
}

function emptyHtml(title, description, action = "") {
    return `
        <div class="empty">
            <div class="empty-icon">✧</div>
            <h3>${escapeHtml(title)}</h3>
            <p>${escapeHtml(description)}</p>
            ${action}
        </div>
    `;
}

function setLoading() {
    $("#view").setAttribute("aria-busy", "true");

    $("#view").innerHTML = `
        <div class="loader">
            Loading <span class="spinner"></span>
        </div>
    `;
}

function renderCards(projects) {
    $("#view").setAttribute("aria-busy", "false");

    const count = projects.length;
    const suffix = count === 1 ? "" : "s";

    $("#resultsSummary").textContent = `${count} project${suffix} found`;

    if (count > 0) {
        $("#view").innerHTML = `
            <div class="cards">
                ${projects.map(projectCard).join("")}
            </div>
        `;

        return;
    }

    const description = state.view === "mine"
        ? "Create your first project to start building a team."
        : "Try another search or explore a different category.";

    $("#view").innerHTML = emptyHtml(
        "No projects found",
        description,
        `<button class="btn btn-primary" data-action="create">
            + Create a project
        </button>`
    );
}

function studentCard(student) {
    return `
        <article class="project-card">
            <span class="initial-avatar">
                ${escapeHtml(student.full_name[0])}
            </span>

            <h3>${escapeHtml(student.full_name)}</h3>

            <p>${escapeHtml(student.preferred_role || "Student")}</p>
            <p>${escapeHtml(student.bio)}</p>

            <div class="skills">
                ${skillsHtml(student.skills)}
            </div>

            <button class="btn btn-outline"
                    data-action="invite"
                    data-id="${Number(student.id)}">
                Invite to project
            </button>
        </article>
    `;
}

async function renderStudents() {
    const search = encodeURIComponent(state.search);
    const students = await api(`/api/students?q=${search}`);

    $("#view").setAttribute("aria-busy", "false");

    if (students.length > 0) {
        $("#view").innerHTML = `
            <div class="cards">
                ${students.map(studentCard).join("")}
            </div>
        `;
    } else {
        $("#view").innerHTML = emptyHtml(
            "No available students",
            "Try another search or ask teammates to enable discovery in their profile."
        );
    }
}

function applicationCard(application) {
    const type = application.invited
        ? "Invitation received"
        : "Applied";

    let controls = "";

    if (application.status === "pending") {
        if (application.invited) {
            controls = `
                <button class="btn btn-primary btn-small"
                        data-action="decide"
                        data-decision="accepted"
                        data-project="${Number(application.project_id)}"
                        data-id="${Number(application.id)}">
                    Accept invite
                </button>

                <button class="btn btn-danger btn-small"
                        data-action="decide"
                        data-decision="rejected"
                        data-project="${Number(application.project_id)}"
                        data-id="${Number(application.id)}">
                    Decline
                </button>
            `;
        } else {
            controls = `
                <button class="btn btn-danger btn-small"
                        data-action="withdraw"
                        data-id="${Number(application.id)}">
                    Withdraw
                </button>
            `;
        }
    }

    return `
        <article class="my-application-card">
            <div>
                <h3>${escapeHtml(application.project_title)}</h3>

                <p>
                    ${type} ${formatDate(application.created_at)} ·
                    ${escapeHtml(application.role || "Any role")} ·
                    ${escapeHtml(application.message || "No message added")}
                </p>
            </div>

            <div class="application-controls">
                <span class="status-tag ${escapeHtml(application.status)}">
                    ${escapeHtml(application.status)}
                </span>

                ${controls}

                <button class="btn btn-outline btn-small"
                        data-action="detail"
                        data-id="${Number(application.project_id)}">
                    View project
                </button>
            </div>
        </article>
    `;
}

function renderApplications() {
    $("#view").setAttribute("aria-busy", "false");

    const applications = state.myApplications;
    const suffix = applications.length === 1 ? "" : "s";

    $("#resultsSummary").textContent =
        `${applications.length} application${suffix}`;

    if (applications.length > 0) {
        $("#view").innerHTML = applications
            .map(applicationCard)
            .join("");
    } else {
        $("#view").innerHTML = emptyHtml(
            "No applications yet",
            "Find an exciting project and apply to join a team.",
            `<button class="btn btn-primary"
                     data-action="nav"
                     data-view="explore">
                Explore projects
            </button>`
        );
    }
}

async function renderProjects() {
    const query = new URLSearchParams();

    if (state.view === "explore") {
        if (state.search) {
            query.set("q", state.search);
        }

        if (state.category) {
            query.set("category", state.category);
        }

        if (state.openOnly) {
            query.set("open_only", "true");
        }
    }

    let path;

    if (state.view === "mine") {
        path = "/api/teams";
    } else if (state.view === "saved") {
        path = "/api/saved";
    } else {
        path = `/api/projects?${query}`;
    }

    state.projects = await api(path);

    renderCards(state.projects);
}

async function renderView() {
    updateNav();
    setLoading();

    try {
        if (state.user) {
            state.myApplications = await api("/api/applications/mine");
        }

        if (state.view === "students") {
            await renderStudents();
        } else if (state.view === "applications") {
            renderApplications();
        } else {
            await renderProjects();
        }
    } catch (error) {
        $("#view").setAttribute("aria-busy", "false");
        $("#resultsSummary").textContent = "Could not load data";

        $("#view").innerHTML = emptyHtml(
            "Something went wrong",
            errorMessage(error),
            `<button class="btn btn-outline" data-action="retry">
                Try again
            </button>`
        );
    }
}

function showModal(content) {
    $("#modalBody").innerHTML = content;
    $("#modal").hidden = false;
    document.body.style.overflow = "hidden";

    const focusable = $(
        "#modalBody input, #modalBody textarea, " +
        "#modalBody select, #modalBody button"
    );

    (focusable || $(".modal-close")).focus();
}

function closeModal() {
    $("#modal").hidden = true;
    document.body.style.overflow = "";
    $("#modalBody").innerHTML = "";
}

function authModal(mode) {
    const isRegister = mode === "register";

    const title = isRegister
        ? "Create your account"
        : "Welcome back";

    const description = isRegister
        ? "Meet students who are excited to create with you."
        : "Log in to manage projects and join new teams.";

    const formId = isRegister ? "registerForm" : "loginForm";
    const buttonText = isRegister ? "Sign up" : "Log in";

    const autocomplete = isRegister
        ? "new-password"
        : "current-password";

    const passwordPlaceholder = isRegister
        ? "At least 8 characters"
        : "Your password";

    const passwordRules = isRegister
        ? 'minlength="8" maxlength="128"'
        : "";

    let nameField = "";

    if (isRegister) {
        nameField = `
            <div class="field">
                <label for="authName">Full name</label>

                <input id="authName"
                       name="full_name"
                       autocomplete="name"
                       placeholder="Alex Morgan"
                       required
                       minlength="2"
                       maxlength="80">
            </div>
        `;
    }

    const switchText = isRegister
        ? "Already have an account?"
        : "New here?";

    const switchAction = isRegister ? "login" : "register";

    const switchButton = isRegister
        ? "Log in"
        : "Create an account";

    showModal(`
        <div class="modal-head">
            <span class="section-overline">
                WELCOME TO TEAM PROJECT FINDER
            </span>

            <h2 id="modalTitle">${title}</h2>
            <p>${description}</p>
        </div>

        <form id="${formId}">
            ${nameField}

            <div class="field">
                <label for="authEmail">Email</label>

                <input id="authEmail"
                       name="email"
                       type="email"
                       autocomplete="email"
                       placeholder="you@university.edu"
                       required>
            </div>

            <div class="field">
                <label for="authPass">Password</label>

                <input id="authPass"
                       name="password"
                       type="password"
                       autocomplete="${autocomplete}"
                       placeholder="${passwordPlaceholder}"
                       required
                       ${passwordRules}>
            </div>

            <button class="btn btn-primary btn-large"
                    style="width:100%;margin-top:12px"
                    type="submit">
                ${buttonText} →
            </button>

            <p class="auth-switch">
                ${switchText}

                <button type="button"
                        class="text-button"
                        data-action="${switchAction}">
                    ${switchButton}
                </button>
            </p>
        </form>
    `);
}

async function authenticate(email, password) {
    const result = await api("/api/auth/login", {
        method: "POST",
        data: {
            email,
            password
        }
    });

    state.token = result.access_token;
    state.user = result.user;

    sessionStorage.setItem("tpf_token", state.token);

    state.myApplications = await api("/api/applications/mine");

    closeModal();
    updateNav();

    await renderView();
}

async function logout() {
    sessionStorage.removeItem("tpf_token");

    state.token = "";
    state.user = null;
    state.myApplications = [];
    state.view = "explore";

    closeModal();
    showToast("You've logged out.");

    await renderView();
}

function mustLogin() {
    if (!state.user) {
        authModal("login");
        return false;
    }

    return true;
}

async function navigate(view) {
    if (view !== "explore" && !mustLogin()) {
        return;
    }

    if (state.view !== view) {
        state.search = "";
        $("#searchInput").value = "";
    }

    state.view = view;

    await renderView();

    $("#projects-section").scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}

function projectForm(project = null) {
    const isEdit = Boolean(project);

    const heading = isEdit
        ? "EDIT YOUR IDEA"
        : "SHARE YOUR BIG IDEA";

    const title = isEdit
        ? "Edit project"
        : "Create a project";

    const description = isEdit
        ? "Keep your recruitment post up to date."
        : "Tell potential teammates what you're building and what skills would help.";

    const categories = CATEGORIES.map(category => {
        const selected = isEdit && project.category === category
            ? "selected"
            : "";

        return `
            <option value="${escapeHtml(category)}" ${selected}>
                ${escapeHtml(category)}
            </option>
        `;
    }).join("");

    const buttonText = isEdit ? "Save changes" : "Publish project";

    showModal(`
        <div class="modal-head">
            <span class="section-overline">${heading}</span>
            <h2 id="modalTitle">${title}</h2>
            <p>${description}</p>
        </div>

        <form id="projectForm"
              data-id="${isEdit ? Number(project.id) : ""}">

            <div class="field">
                <label for="projectTitle">Project title</label>

                <input id="projectTitle"
                       name="title"
                       required
                       minlength="3"
                       maxlength="120"
                       value="${escapeHtml(project?.title)}"
                       placeholder="e.g. AI Study Assistant">
            </div>

            <div class="field">
                <label for="projectDescription">Description</label>

                <textarea id="projectDescription"
                          name="description"
                          minlength="15"
                          maxlength="3000"
                          required
                          placeholder="What problem are you solving? What will your team build?">${escapeHtml(project?.description)}</textarea>
            </div>

            <div class="field">
                <label for="projectSkills">Skills needed</label>

                <input id="projectSkills"
                       name="skills_required"
                       minlength="2"
                       maxlength="250"
                       required
                       placeholder="Python, FastAPI, Figma"
                       value="${escapeHtml(project?.skills_required)}">

                <small>Separate skills with commas.</small>
            </div>

            <div class="form-two">
                <div class="field">
                    <label for="projectCategory">Category</label>

                    <select id="projectCategory" name="category">
                        ${categories}
                    </select>
                </div>

                <div class="field">
                    <label for="projectSize">
                        Total team size (including you)
                    </label>

                    <input id="projectSize"
                           name="team_size"
                           type="number"
                           min="2"
                           max="12"
                           value="${isEdit ? Number(project.team_size) : 4}"
                           required>
                </div>
            </div>

            <div class="field">
                <label for="roles">
                    Open positions (comma separated; one seat per role)
                </label>

                <input id="roles"
                       name="roles"
                       maxlength="500"
                       value="${escapeHtml(project?.roles)}"
                       placeholder="Backend developer, Designer">
            </div>

            <div class="field">
                <label for="projectOpen">Recruitment status</label>

                <select id="projectOpen" name="is_open">
                    <option value="true"
                            ${!isEdit || project.is_open ? "selected" : ""}>
                        Open for applications
                    </option>

                    <option value="false"
                            ${isEdit && !project.is_open ? "selected" : ""}>
                        Closed for applications
                    </option>
                </select>
            </div>

            <div class="form-actions">
                <button type="button"
                        class="btn btn-ghost"
                        data-action="close-modal">
                    Cancel
                </button>

                <button class="btn btn-primary" type="submit">
                    ${buttonText} →
                </button>
            </div>
        </form>
    `);
}

function memberRow(member) {
    const role = member.is_creator
        ? "Project creator"
        : member.role || "Team member";

    const leaderTag = member.is_creator
        ? '<span class="status-tag accepted">Leader</span>'
        : "";

    return `
        <div class="member-row">
            <div class="member-left">
                <span class="initial-avatar">
                    ${escapeHtml(member.full_name.charAt(0).toUpperCase())}
                </span>

                <span>
                    <strong>${escapeHtml(member.full_name)}</strong>
                    <br>
                    <span class="muted">${escapeHtml(role)}</span>
                </span>
            </div>

            ${leaderTag}
        </div>
    `;
}

function incomingApplicationRow(application, projectId) {
    let controls;

    if (application.status === "pending" && !application.invited) {
        controls = `
            <button class="btn btn-primary btn-small"
                    data-action="decide"
                    data-decision="accepted"
                    data-project="${Number(projectId)}"
                    data-id="${Number(application.id)}">
                Accept
            </button>

            <button class="btn btn-danger btn-small"
                    data-action="decide"
                    data-decision="rejected"
                    data-project="${Number(projectId)}"
                    data-id="${Number(application.id)}">
                Reject
            </button>
        `;
    } else {
        controls = `
            <span class="status-tag ${escapeHtml(application.status)}">
                ${escapeHtml(application.status)}
            </span>
        `;
    }

    return `
        <div class="application-row">
            <div>
                <strong>
                    ${escapeHtml(application.applicant_name)}
                </strong>

                · ${escapeHtml(application.role || "Any role")}
                ${application.invited ? "(Invited)" : ""}

                <span class="muted">
                    · ${formatDate(application.created_at)}
                </span>

                <p class="small-message">
                    ${escapeHtml(application.message || "No message")}
                </p>
            </div>

            <div class="decision-actions">
                ${controls}
            </div>
        </div>
    `;
}

function getDetailButtons(project, isOwner, application) {
    if (isOwner) {
        return `
            <button class="btn btn-primary"
                    data-action="edit"
                    data-id="${Number(project.id)}">
                Edit project
            </button>

            <button class="btn btn-danger"
                    data-action="delete"
                    data-id="${Number(project.id)}">
                Delete
            </button>
        `;
    }

    if (!state.user) {
        return `
            <button class="btn btn-primary" data-action="login">
                Log in to apply
            </button>
        `;
    }

    if (application) {
        return `
            <span class="status-tag ${escapeHtml(application.status)}">
                Your application: ${escapeHtml(application.status)}
            </span>
        `;
    }

    if (labelStatus(project) === "Open") {
        return `
            <button class="btn btn-primary"
                    data-action="apply"
                    data-id="${Number(project.id)}">
                Apply to join →
            </button>
        `;
    }

    return `
        <button class="btn" disabled>
            No available spots
        </button>
    `;
}

async function projectDetail(id) {
    showModal(`
        <div class="loader">
            Loading project <span class="spinner"></span>
        </div>
    `);

    try {
        const project = await api(`/api/projects/${id}`);

        const isOwner = Boolean(
            state.user && project.owner_id === state.user.id
        );

        let applications = [];

        if (isOwner) {
            applications = await api(`/api/projects/${id}/applications`);
        } else if (state.user) {
            state.myApplications = await api("/api/applications/mine");
        }

        const ownApplication = state.myApplications.find(
            application => application.project_id === project.id
        );

        const status = labelStatus(project);
        const statusClass = status !== "Open" ? "full" : "";

        const buttons = getDetailButtons(
            project,
            isOwner,
            ownApplication
        );

        const members = project.members.map(memberRow).join("");

        const applicationRows = applications.map(application => {
            return incomingApplicationRow(application, project.id);
        }).join("");

        let matchHtml = "";
        let rolesHtml = "";
        let applicationsHtml = "";
        let savedButtons = "";

        if (!isOwner && state.user?.skills) {
            matchHtml = `
                <span class="match">
                    ${matchScore(project)}% skill match
                </span>
            `;
        }

        if (project.open_roles.length > 0) {
            rolesHtml = `
                Open roles: ${escapeHtml(project.open_roles.join(", "))}
            `;
        }

        if (isOwner) {
            applicationsHtml = `
                <h3>Applications (${applications.length})</h3>

                <div class="applications-list">
                    ${applicationRows || "<p>No applications yet. Share your project with classmates!</p>"}
                </div>
            `;
        }

        if (state.user) {
            const savedProjects = await api("/api/saved");
            const isSaved = savedProjects.some(
                savedProject => Number(savedProject.id) === Number(project.id)
            );

            savedButtons = isSaved
                ? `
                    <button class="btn btn-outline"
                            data-action="unsave"
                            data-id="${Number(project.id)}">
                        Remove saved
                    </button>
                `
                : `
                    <button class="btn btn-outline"
                            data-action="save"
                            data-id="${Number(project.id)}">
                        Save project
                    </button>
                `;
        }

        const categoryClass = escapeHtml(project.category.split(" ")[0]);
        const spotsSuffix = project.spots_left === 1 ? "" : "s";

        showModal(`
            <div class="detail-top">
                <span class="category-pill ${categoryClass}">
                    ${escapeHtml(project.category)}
                </span>

                <span class="status-pill ${statusClass}">
                    ${status}
                </span>

                <span class="muted">
                    ${formatDate(project.created_at)}
                </span>
            </div>

            <h2 id="modalTitle">${escapeHtml(project.title)}</h2>

            <p>
                Created by
                <strong>${escapeHtml(project.owner_name)}</strong>
            </p>

            <p>
                ${plainText(project.description).replace(/\n/g, "<br>")}
            </p>

            <div class="detail-info">
                <span class="info-chip">
                    ♧ ${Number(project.members_count)} /
                    ${Number(project.team_size)} teammates
                </span>

                <span class="info-chip">
                    ✦ ${Number(project.spots_left)} open spot${spotsSuffix}
                </span>
            </div>

            <h3>Skills we're looking for</h3>

            <div class="skills">
                ${skillsHtml(project.skills_required)}
            </div>

            ${matchHtml}

            <p class="muted">${rolesHtml}</p>

            <h3>Meet the team</h3>

            <div class="members-list">
                ${members}
            </div>

            ${applicationsHtml}

            <div class="detail-actions">
                ${buttons}
                ${savedButtons}
            </div>
        `);
    } catch (error) {
        showModal(`
            <h2 id="modalTitle">Could not load project</h2>

            <div class="inline-error">
                ${escapeHtml(errorMessage(error))}
            </div>
        `);
    }
}

function roleSelect(project) {
    if (!project.roles) {
        return "";
    }

    const options = project.open_roles.map(role => {
        return `
            <option value="${escapeHtml(role)}">
                ${escapeHtml(role)}
            </option>
        `;
    }).join("");

    return `
        <div class="field">
            <label for="role">Position</label>

            <select id="role" name="role" required>
                <option value="">Choose an open role</option>
                ${options}
            </select>
        </div>
    `;
}

async function applicationForm(id) {
    const project = await api(`/api/projects/${id}`);

    showModal(`
        <div class="modal-head">
            <span class="section-overline">JOIN THE TEAM</span>

            <h2 id="modalTitle">Send an application</h2>

            <p>
                Introduce yourself and tell the creator
                how you'd contribute to this project.
            </p>
        </div>

        <form id="applyForm" data-id="${Number(id)}">
            ${roleSelect(project)}

            <div class="field">
                <label for="applicationMessage">
                    Your message (optional)
                </label>

                <textarea id="applicationMessage"
                          maxlength="500"
                          name="message"
                          placeholder="Hi! I know Python and would love to help with the backend…"></textarea>
            </div>

            <div class="form-actions">
                <button class="btn btn-ghost"
                        data-action="close-modal"
                        type="button">
                    Cancel
                </button>

                <button class="btn btn-primary" type="submit">
                    Send application →
                </button>
            </div>
        </form>
    `);
}

function profileForm() {
    const user = state.user;
    const checked = user.available ? "checked" : "";

    showModal(`
        <h2 id="modalTitle">My developer profile</h2>

        <form id="profileForm">
            <div class="field">
                <label>
                    Skills (comma separated)

                    <input name="skills"
                           maxlength="250"
                           value="${escapeHtml(user.skills)}">
                </label>
            </div>

            <div class="field">
                <label>
                    Preferred role

                    <input name="preferred_role"
                           maxlength="80"
                           value="${escapeHtml(user.preferred_role)}">
                </label>
            </div>

            <div class="field">
                <label>
                    About me

                    <textarea name="bio"
                              maxlength="500">${escapeHtml(user.bio)}</textarea>
                </label>
            </div>

            <label>
                <input type="checkbox"
                       name="available"
                       ${checked}>

                Visible in student discovery and available for invitations
            </label>

            <div class="form-actions">
                <button class="btn btn-primary" type="submit">
                    Save profile
                </button>
            </div>
        </form>
    `);
}

async function inviteForm(studentId) {
    const allProjects = await api("/api/projects/mine");

    const projects = allProjects.filter(project => {
        const hasSpots = project.spots_left > 0;

        const hasRoles =
            !project.roles || project.open_roles.length > 0;

        return project.is_open && hasSpots && hasRoles;
    });

    let content = "Create a project with open positions first.";

    if (projects.length > 0) {
        content = projects.map(project => `
            <p>
                <button class="btn btn-outline"
                        data-action="invite-role"
                        data-id="${Number(project.id)}"
                        data-student="${Number(studentId)}">
                    ${escapeHtml(project.title)}
                </button>
            </p>
        `).join("");
    }

    showModal(`
        <h2 id="modalTitle">Invite to a project</h2>
        ${content}
    `);
}

async function inviteRole(projectId, studentId) {
    const project = await api(`/api/projects/${projectId}`);

    showModal(`
        <h2 id="modalTitle">
            Invite to ${escapeHtml(project.title)}
        </h2>

        <form id="inviteForm"
              data-id="${Number(projectId)}"
              data-student="${Number(studentId)}">

            ${roleSelect(project)}

            <div class="field">
                <label>
                    Invitation message

                    <textarea name="message"
                              maxlength="500"></textarea>
                </label>
            </div>

            <button class="btn btn-primary" type="submit">
                Send invitation
            </button>
        </form>
    `);
}

async function saveProject(id, save) {
    const method = save ? "PUT" : "DELETE";

    await api(`/api/saved/${id}`, {
        method
    });

    showToast(save ? "Project saved" : "Removed from saved");

    await renderView();
    await projectDetail(id);
}

async function deleteProject(id) {
    const confirmed = confirm(
        "Delete this project and all applications? This cannot be undone."
    );

    if (!confirmed) {
        return;
    }

    await api(`/api/projects/${id}`, {
        method: "DELETE"
    });

    closeModal();
    showToast("Project deleted");

    await renderView();
}

async function withdrawApplication(id) {
    if (!confirm("Withdraw this application?")) {
        return;
    }

    await api(`/api/applications/${id}`, {
        method: "DELETE"
    });

    showToast("Application withdrawn");

    await renderView();
}

async function decideApplication(button, id) {
    const projectId = Number(button.dataset.project);
    const decision = button.dataset.decision;

    button.disabled = true;

    try {
        await api(
            `/api/projects/${projectId}/applications/${id}`,
            {
                method: "PATCH",
                data: {
                    status: decision
                }
            }
        );

        showToast(`Application ${decision}`);

        await renderView();

        if (state.view !== "applications") {
            await projectDetail(projectId);
        }
    } finally {
        button.disabled = false;
    }
}

function setFormBusy(form, busy) {
    const button = form.querySelector('[type="submit"]');

    if (!button) {
        return;
    }

    if (busy) {
        button.dataset.original = button.textContent;
        button.disabled = true;
        button.textContent = "Working…";
    } else {
        button.disabled = false;
        button.textContent = button.dataset.original || "Submit";
    }
}

async function submitProfile(data) {
    state.user = await api("/api/profile", {
        method: "PATCH",
        data: {
            skills: data.skills,
            bio: data.bio,
            preferred_role: data.preferred_role,
            available: data.available === "on"
        }
    });

    closeModal();
    showToast("Profile updated");

    await renderView();
}

async function submitInvitation(form, data) {
    const projectId = Number(form.dataset.id);
    const studentId = Number(form.dataset.student);

    await api(`/api/projects/${projectId}/invite`, {
        method: "POST",
        data: {
            student_id: studentId,
            role: data.role || "",
            message: data.message
        }
    });

    closeModal();
    showToast("Invitation sent");
}

async function submitRegistration(data) {
    await api("/api/auth/register", {
        method: "POST",
        data
    });

    await authenticate(data.email, data.password);

    showToast("Welcome to Team Project Finder! Your account is ready.");
}

async function submitLogin(data) {
    await authenticate(data.email, data.password);

    showToast("Welcome back!");
}

async function submitProject(form, values) {
    const id = Number(form.dataset.id);

    const data = {
        title: values.title,
        description: values.description,
        skills_required: values.skills_required,
        category: values.category,
        team_size: Number(values.team_size),
        is_open: values.is_open === "true",
        roles: values.roles
    };

    const path = id ? `/api/projects/${id}` : "/api/projects";
    const method = id ? "PATCH" : "POST";

    await api(path, {
        method,
        data
    });

    closeModal();
    showToast(id ? "Project updated" : "Your project is live!");

    await renderView();
}

async function submitApplication(form, data) {
    const projectId = Number(form.dataset.id);

    await api(`/api/projects/${projectId}/apply`, {
        method: "POST",
        data: {
            message: data.message,
            role: data.role || ""
        }
    });

    closeModal();
    showToast("Application sent! Good luck.");

    await renderView();
}

document.addEventListener("click", async event => {
    const button = event.target.closest("[data-action]");

    if (!button) {
        return;
    }

    const action = button.dataset.action;
    const id = Number(button.dataset.id);

    try {
        switch (action) {
            case "close-modal":
                closeModal();
                break;

            case "login":
            case "register":
                authModal(action);
                break;

            case "logout":
                await logout();
                break;

            case "profile":
                if (mustLogin()) {
                    profileForm();
                }
                break;

            case "invite":
                if (mustLogin()) {
                    await inviteForm(id);
                }
                break;

            case "invite-role":
                await inviteRole(
                    id,
                    Number(button.dataset.student)
                );
                break;

            case "save":
            case "unsave":
                if (mustLogin()) {
                    await saveProject(id, action === "save");
                }
                break;

            case "create":
                if (mustLogin()) {
                    projectForm();
                }
                break;

            case "nav":
                await navigate(button.dataset.view);
                break;

            case "scroll-projects":
                $("#projects-section").scrollIntoView({
                    behavior: "smooth"
                });
                break;

            case "retry":
                await renderView();
                break;

            case "detail":
                await projectDetail(id);
                break;

            case "edit":
                if (mustLogin()) {
                    const project = await api(`/api/projects/${id}`);
                    projectForm(project);
                }
                break;

            case "apply":
                if (mustLogin()) {
                    await applicationForm(id);
                }
                break;

            case "delete":
                await deleteProject(id);
                break;

            case "withdraw":
                await withdrawApplication(id);
                break;

            case "decide":
                await decideApplication(button, id);
                break;
        }
    } catch (error) {
        showToast(errorMessage(error), true);
    }
});

document.addEventListener("submit", async event => {
    const form = event.target;

    const supportedForms = [
        "registerForm",
        "loginForm",
        "projectForm",
        "applyForm",
        "profileForm",
        "inviteForm"
    ];

    if (!supportedForms.includes(form.id)) {
        return;
    }

    event.preventDefault();

    setFormBusy(form, true);

    const data = Object.fromEntries(new FormData(form));

    try {
        switch (form.id) {
            case "profileForm":
                await submitProfile(data);
                break;

            case "inviteForm":
                await submitInvitation(form, data);
                break;

            case "registerForm":
                await submitRegistration(data);
                break;

            case "loginForm":
                await submitLogin(data);
                break;

            case "projectForm":
                await submitProject(form, data);
                break;

            case "applyForm":
                await submitApplication(form, data);
                break;
        }
    } catch (error) {
        showToast(errorMessage(error), true);
    } finally {
        if (form.isConnected) {
            setFormBusy(form, false);
        }
    }
});

$("#searchInput").addEventListener("input", event => {
    state.search = event.target.value.trim();

    clearTimeout(searchTimer);

    searchTimer = setTimeout(renderView, 300);
});

$("#categoryFilter").addEventListener("change", event => {
    state.category = event.target.value;

    renderView();
});

$("#openFilter").addEventListener("change", event => {
    state.openOnly = event.target.checked;

    renderView();
});

$("#modal").addEventListener("click", event => {
    if (event.target === $("#modal")) {
        closeModal();
    }
});

document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !$("#modal").hidden) {
        closeModal();
    }
});

async function init() {
    if (state.token) {
        try {
            state.user = await api("/api/auth/me");

            state.myApplications = await api(
                "/api/applications/mine"
            );
        } catch {
            state.token = "";
            state.user = null;

            sessionStorage.removeItem("tpf_token");
        }
    }

    await renderView();
}

init();