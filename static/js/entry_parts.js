// The parts of a multipart object on the entry form (demo feedback).
// "Add a part" copies the empty part form from the <template> and gives it
// the next number, the way Django formsets expect it (TOTAL_FORMS).

(function () {
  const area = document.getElementById("parts-area");
  if (!area) return;

  const list = document.getElementById("part-list");
  const template = document.getElementById("part-template");
  const total = document.getElementById("id_parts-TOTAL_FORMS");
  const addButton = document.getElementById("add-part");

  function addPart() {
    const index = parseInt(total.value, 10);
    const html = template.innerHTML.replace(/__prefix__/g, index);
    list.insertAdjacentHTML("beforeend", html);
    total.value = index + 1;
    const added = list.lastElementChild;
    added.querySelector("input[type=text]").focus();
  }

  addButton.addEventListener("click", addPart);

  // Show the parts only when "By its parts" is chosen. The first time, I
  // add one empty part so the user does not have to click twice.
  document.querySelectorAll("#has-parts-choice input[type=radio]").forEach(function (radio) {
    radio.addEventListener("change", function () {
      const byParts = radio.checked && radio.value === "True";
      if (radio.checked) area.hidden = !byParts;
      if (byParts && list.children.length === 0) addPart();
    });
  });

  // "Remove this part" greys out the part, Django deletes it on save.
  list.addEventListener("change", function (event) {
    if (event.target.name && event.target.name.endsWith("-DELETE")) {
      event.target.closest("[data-part]").classList.toggle("part-removed", event.target.checked);
    }
  });
})();
