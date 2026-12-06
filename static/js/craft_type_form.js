// While the user types a craft type name, I show existing names that are
// almost the same (FR-2.5), for example "Kilm" -> "Kilim".
// The server also checks this when the form is saved.

const nameInput = document.getElementById("id_name");
const similarBox = document.getElementById("similar-types");
let typingTimer = null;

nameInput.addEventListener("input", function () {
  clearTimeout(typingTimer);
  typingTimer = setTimeout(function () {
    const name = nameInput.value.trim();
    if (name.length < 3) {
      similarBox.textContent = "";
      return;
    }
    fetch(similarBox.dataset.url + "?name=" + encodeURIComponent(name))
      .then((response) => response.json())
      .then((data) => {
        if (data.similar.length > 0) {
          similarBox.textContent = "Similar types already exist: " + data.similar.join(", ") + ". Maybe use one of them?";
        } else {
          similarBox.textContent = "";
        }
      });
  }, 300);
});

// "Add another field": a craft can need many fields, so the table grows.
// I copy the empty row and give it the next number, like Django formsets want.
const addFieldButton = document.getElementById("add-field");
if (addFieldButton) {
  addFieldButton.addEventListener("click", function () {
    const total = document.getElementById("id_fields-TOTAL_FORMS");
    const index = parseInt(total.value, 10);
    const html = document.getElementById("field-row-template").innerHTML.replace(/__prefix__/g, index);
    document.querySelector(".field-table tbody").insertAdjacentHTML("beforeend", html);
    total.value = index + 1;
  });
}
