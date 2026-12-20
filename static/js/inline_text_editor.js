(() => {
  const toolbar = document.getElementById("db-text-editor");
  if (!toolbar) return;

  const editButton = document.getElementById("db-text-edit");
  const adminButton = document.getElementById("admin-page-link");
  const controls = document.getElementById("db-text-controls");
  const saveButton = document.getElementById("db-text-save");
  const cancelButton = document.getElementById("db-text-cancel");
  const status = document.getElementById("db-text-status");
  const csrfInput = document.querySelector(
    "#db-text-csrf input[name=csrfmiddlewaretoken]",
  );
  const targets = Array.from(document.querySelectorAll(".db-editable-text"));
  let editing = false;

  const identity = (element) =>
    [
      element.dataset.dbKind,
      element.dataset.dbPath,
      element.dataset.dbKey,
    ].join(":");

  const setEditing = (enabled) => {
    editing = enabled;
    document.body.classList.toggle("db-text-editing", enabled);
    editButton.hidden = enabled;
    adminButton.hidden = enabled;
    controls.hidden = !enabled;
    status.textContent = "";

    targets.forEach((element) => {
      element.contentEditable = enabled ? "true" : "false";
      if (enabled) {
        element.dataset.originalHtml = element.innerHTML;
        element.setAttribute("aria-label", "Modifier ce texte");
      } else {
        delete element.dataset.originalHtml;
        element.removeAttribute("aria-label");
      }
    });
  };

  editButton.addEventListener("click", () => setEditing(true));

  document.addEventListener(
    "click",
    (event) => {
      if (editing && event.target.closest("a")) {
        event.preventDefault();
      }
    },
    true,
  );

  document.addEventListener("input", (event) => {
    const source = event.target.closest(".db-editable-text");
    if (!editing || !source) return;

    const sourceIdentity = identity(source);
    targets.forEach((target) => {
      if (target !== source && identity(target) === sourceIdentity) {
        target.innerHTML = source.innerHTML;
      }
    });
  });

  cancelButton.addEventListener("click", () => {
    targets.forEach((element) => {
      element.innerHTML = element.dataset.originalHtml;
    });
    setEditing(false);
  });

  saveButton.addEventListener("click", async () => {
    const updates = new Map();
    targets.forEach((element) => {
      if (element.innerHTML === element.dataset.originalHtml) return;
      updates.set(identity(element), {
        kind: element.dataset.dbKind,
        path: element.dataset.dbPath,
        key: element.dataset.dbKey,
        value: element.innerHTML,
      });
    });

    if (updates.size === 0) {
      setEditing(false);
      return;
    }

    saveButton.disabled = true;
    cancelButton.disabled = true;
    status.textContent = "Enregistrement…";
    try {
      const response = await fetch(toolbar.dataset.saveUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfInput.value,
        },
        body: JSON.stringify({ items: Array.from(updates.values()) }),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error || "L’enregistrement a échoué.");
      }
      window.location.reload();
    } catch (error) {
      status.textContent =
        error.message || "Erreur réseau pendant l’enregistrement.";
      saveButton.disabled = false;
      cancelButton.disabled = false;
    }
  });
})();
