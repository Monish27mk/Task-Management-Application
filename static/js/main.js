/**
 * TaskFlow - Client-side enhancements for forms, filters, alerts, and modals.
 */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Auto-dismiss success/info flash messages after 5 seconds.
    document.querySelectorAll(".alert[data-auto-dismiss='true']").forEach((alertEl) => {
        window.setTimeout(() => {
            if (window.bootstrap && bootstrap.Alert) {
                const instance = bootstrap.Alert.getOrCreateInstance(alertEl);
                instance.close();
            } else {
                alertEl.remove();
            }
        }, 5000);
    });

    // 2. Password visibility toggle buttons.
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-toggle-password");
            const input = document.getElementById(targetId);
            if (!input) return;

            const icon = btn.querySelector("i");
            const isHidden = input.type === "password";
            input.type = isHidden ? "text" : "password";
            if (icon) {
                icon.classList.toggle("bi-eye", !isHidden);
                icon.classList.toggle("bi-eye-slash", isHidden);
            }
            btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
        });
    });

    // 3. Live start_date / due_date validation on task create & edit forms.
    const startDateInput = document.getElementById("id_start_date");
    const dueDateInput = document.getElementById("id_due_date");
    const dateFeedback = document.getElementById("client-date-feedback");

    function validateDateRange() {
        if (!startDateInput || !dueDateInput) return true;
        const startVal = startDateInput.value;
        const dueVal = dueDateInput.value;

        dueDateInput.min = startVal || "";
        if (startVal && dueVal && dueVal < startVal) {
            dueDateInput.setCustomValidity("Due date cannot be earlier than the start date.");
            dueDateInput.classList.add("is-invalid");
            if (dateFeedback) {
                dateFeedback.textContent = "Due date cannot be earlier than the start date.";
                dateFeedback.classList.remove("d-none");
            }
            return false;
        }
        dueDateInput.setCustomValidity("");
        dueDateInput.classList.remove("is-invalid");
        if (dateFeedback) {
            dateFeedback.classList.add("d-none");
        }
        return true;
    }

    if (startDateInput && dueDateInput) {
        startDateInput.addEventListener("change", validateDateRange);
        dueDateInput.addEventListener("change", validateDateRange);
        validateDateRange();
    }

    // 4. Bootstrap client-side form validation hook.
    document.querySelectorAll("form.needs-validation").forEach((form) => {
        form.addEventListener("submit", (event) => {
            const datesOk = form.contains(dueDateInput) ? validateDateRange() : true;
            if (!form.checkValidity() || !datesOk) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add("was-validated");
        });
    });

    // 5. Populate delete confirmation modal dynamically.
    const deleteModalEl = document.getElementById("deleteTaskModal");
    if (deleteModalEl) {
        deleteModalEl.addEventListener("show.bs.modal", (event) => {
            const triggerBtn = event.relatedTarget;
            if (!triggerBtn) return;
            const taskTitle = triggerBtn.getAttribute("data-task-title") || "this task";
            const deleteUrl = triggerBtn.getAttribute("data-delete-url") || "#";

            const titleTarget = deleteModalEl.querySelector("#deleteModalTaskTitle");
            const formTarget = deleteModalEl.querySelector("#deleteModalForm");

            if (titleTarget) titleTarget.textContent = taskTitle;
            if (formTarget) formTarget.setAttribute("action", deleteUrl);
        });
    }

    // 6. Auto-submit select controls marked with data-auto-submit.
    document.querySelectorAll("select[data-auto-submit='true']").forEach((selectEl) => {
        selectEl.addEventListener("change", () => {
            if (selectEl.form) {
                selectEl.form.submit();
            }
        });
    });

    // 7. Quick keyboard shortcut ('/') to focus the task search box.
    const searchInput = document.getElementById("task-search-input");
    if (searchInput) {
        document.addEventListener("keydown", (event) => {
            const tag = (document.activeElement && document.activeElement.tagName) || "";
            if (
                event.key === "/" &&
                !["INPUT", "TEXTAREA", "SELECT"].includes(tag) &&
                !event.ctrlKey &&
                !event.metaKey &&
                !event.altKey
            ) {
                event.preventDefault();
                searchInput.focus();
            }
        });
    }

    // 8. Animate completion ring SVG stroke if present on dashboard.
    const ringCircle = document.querySelector("[data-progress-ring]");
    if (ringCircle) {
        const radius = Number(ringCircle.getAttribute("r"));
        const circumference = 2 * Math.PI * radius;
        const pct = Math.max(0, Math.min(100, Number(ringCircle.getAttribute("data-progress-ring")) || 0));
        ringCircle.style.strokeDasharray = `${circumference}`;
        ringCircle.style.strokeDashoffset = `${circumference}`;
        window.requestAnimationFrame(() => {
            ringCircle.style.transition = "stroke-dashoffset 0.7s ease";
            ringCircle.style.strokeDashoffset = `${circumference - (pct / 100) * circumference}`;
        });
    }
});
