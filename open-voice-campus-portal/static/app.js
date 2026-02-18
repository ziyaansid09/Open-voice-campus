// Minimal JS: update Category dropdown based on Department selection.
// Uses window.DEPT_CATEGORIES injected by index.html.

(function () {
  const deptSelect = document.getElementById("department");
  const catSelect = document.getElementById("category");

  if (!deptSelect || !catSelect) return;

  function setOptions(categories) {
    catSelect.innerHTML = "";
    const first = document.createElement("option");
    first.value = "";
    first.textContent = "-- Select --";
    catSelect.appendChild(first);

    categories.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c;
      opt.textContent = c;
      catSelect.appendChild(opt);
    });
  }

  deptSelect.addEventListener("change", () => {
    const dept = deptSelect.value;
    const mapping = window.DEPT_CATEGORIES || {};
    const categories = mapping[dept] || [];
    if (categories.length === 0) {
      setOptions(["Other"]);
    } else {
      setOptions(categories);
    }
  });
})();
